#!/usr/bin/env python3
"""Read-only manifest and deterministic digest of one evidence file. PROPOSED, 2026-12-10.

    python3 -I -B scripts/output_manifest.py FILE [--root FOLDER] [--field NAME ...] [--ts-field NAME]
    python3 -I -B scripts/output_manifest.py --self-test

Why it exists: a bot should read a few hundred bytes about a big evidence file, not the file
(decision PACK-55, PROPOSED thresholds). The file is already saved verbatim in the engagement
evidence folder and hashed. This script reads it and prints a manifest. It never changes it,
never truncates it, and a digest is never evidence: findings cite the file, its sha256 and a
line range (record-formats.md, section 6).

Checks, one line each `PASS|WARN|FAIL <check-id> <file>: <detail>`:
  OM01 manifest: size in bytes, sha256, line count, class L0 to L3
       L0 up to 2 KB (read whole), L1 up to 32 KB (hash then read), L2 up to 2 MB (digest plus
       cited slices), L3 above 2 MB (digest only). KB and MB are 1024 and 1048576 bytes.
  OM02 FAIL above 64 MiB. Nothing is read, hashed or cut. Stop and ask Hank Hill.
  OM03 digest, only for strict UTF-8 text that is JSON, JSONL or CSV: record count, schema keys
       (sorted), unique count for each --field, first and last value of --ts-field (string
       order, which is time order for ISO 8601 with one offset). Other text gets the line count
       only. Binary or non-UTF-8 content gets a WARN and no digest.
  OM04 FAIL when FILE resolves outside the folder (--root, or the folder that holds FILE), or when
       FILE, or a folder between the folder and FILE, is a symbolic link, wherever it points:
       evidence folders hold regular files only (verify_evidence E08). Nothing is read.
  OM05 FAIL when FILE is not a regular file. WARN for class L3: the text reaches a bot only
       through Boomhauer's untrusted-content route, as a digest and cited slices.
  OM06 FAIL when anything unexpected happens (fail closed).

Output is sorted and has no time or random part: the same file gives the same lines. Values
that come from the file (keys, timestamps) are cut to 40 characters and limited to printable
ASCII, because they are untrusted text.

Conventions (_meta/schema.md, section 4): standard library only; no network, no subprocess, no
eval; read-only (writes only inside a temporary directory during --self-test); exit code = FAIL
count, capped at 100. A missing FILE or an unknown option exits 2. Text is read through the
packtext v1 reader block below, a byte-for-byte copy of _tools/packtext.py.
"""
import csv
import hashlib
import io
import json
import os
import shutil
import stat
import sys
import tempfile
from pathlib import Path


# >>> packtext v1 >>> canonical copy: _tools/packtext.py. Do not edit a copy; see its docstring.
import re as _pt_re
import unicodedata as _pt_ud
from datetime import date as _pt_date

PT_HOOD_ID = _pt_re.compile(r"(?<![A-Za-z0-9_-])t[0-9]+(?:u|s[0-9]+)(?![A-Za-z0-9_])", _pt_re.A)
PT_PENDING = _pt_re.compile(r"^pending (?:hank )?hood(?: countersign)?\.?$", _pt_re.I | _pt_re.A)
PT_HOOD_SIGNED = _pt_re.compile(
    r"^(?:countersigned|signed|approved) by (?:hank )?hood,? (?:in |message )?"
    r"(t[0-9]+(?:u|s[0-9]+))\.?$", _pt_re.I | _pt_re.A)
_PT_KEY = _pt_re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*):(?:[ \t]+(.*?))?[ \t]*$", _pt_re.A)
_PT_SPACED_KEY = _pt_re.compile(r"^[\"']?[A-Za-z_][A-Za-z0-9_-]*[\"']?[ \t]+:", _pt_re.A)
_PT_QUOTED_KEY = _pt_re.compile(r"^[\"'][^\"']*[\"'][ \t]*:", _pt_re.A)
_PT_DATE = _pt_re.compile(r"^([0-9]{4})-([0-9]{2})-([0-9]{2})$", _pt_re.A)
_PT_ITEM = _pt_re.compile(r"^([ \t]*)((?:>[ \t]?)*)[ \t]*([-*+]|[0-9]{1,9}[.)])?(?:[ \t]+|$)"
                          r"(?:\[[ xX]\][ \t]+)?(.*)$", _pt_re.A)
_PT_KV_WRAPPED = _pt_re.compile(r"^(\*\*|__|\*|_|`)([A-Za-z][A-Za-z0-9 _-]{0,40}?)(:?)\1(:?)[ \t]*(.*)$",
                                _pt_re.A)
_PT_KV_PLAIN = _pt_re.compile(r"^([A-Za-z][A-Za-z0-9 _-]{0,40}?):(?:[ \t]+(.*)|$)", _pt_re.A)
_PT_WORD = _pt_re.compile(r"\w+")
_PT_DASHES = {cp: "-" for cp in (0x2010, 0x2011, 0x2012, 0x2013, 0x2014, 0x2015, 0x2212, 0xFE58,
                                 0xFE63, 0xFF0D)}
_PT_EXTRA_HIDDEN = frozenset([0x034F, 0x115F, 0x1160, 0x17B4, 0x17B5, 0x180B, 0x180C, 0x180D,
                              0x180E, 0x180F, 0x2800, 0x3164, 0xFFA0]
                             + list(range(0xFE00, 0xFE10)) + list(range(0xE0100, 0xE01F0)))
_PT_HIDDEN_CATS = ("Cc", "Cf", "Co", "Cs", "Cn", "Zl", "Zp")


def pt_is_hidden(ch):
    """True for a character that hides, reorders or breaks text. Tab and \\n are allowed."""
    if ch in "\t\n":
        return False
    return ord(ch) in _PT_EXTRA_HIDDEN or _pt_ud.category(ch) in _PT_HIDDEN_CATS


def _pt_scripts(word):
    found = set()
    for ch in word:
        if ch.isalpha() or (ch.isdigit() and not ch.isascii()):
            name = _pt_ud.name(ch, "?")
            found.add("ASCII-DIGIT" if ch.isascii() and ch.isdigit() else name.split(" ")[0])
        elif ch.isascii() and ch.isdigit():
            found.add("ASCII-DIGIT")
    return found


def pt_read(path):
    """-> (text, error). error is None or one line naming the first problem and its line."""
    try:
        raw = Path(path).read_bytes()
    except OSError as e:
        return None, f"cannot read: {e.__class__.__name__}"
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as e:
        return None, f"not UTF-8 at byte {e.start}"
    if text.startswith(chr(0xFEFF)):
        text = text[1:]
    text = text.replace("\r\n", "\n")
    for n, line in enumerate(text.split("\n"), 1):
        for ch in line:
            if pt_is_hidden(ch):
                return None, f"line {n}: hidden or line-breaking character U+{ord(ch):04X}"
        for word in _PT_WORD.findall(line):
            s = _pt_scripts(word)
            if "LATIN" in s and len(s - {"LATIN", "ASCII-DIGIT"}) > 0:
                return None, f"line {n}: a word mixes Latin letters with {sorted(s - {'LATIN', 'ASCII-DIGIT'})[0]} characters"
            if "ASCII-DIGIT" in s and len(s - {"LATIN", "ASCII-DIGIT"}) > 0 and any(c.isdigit() for c in word if not c.isascii()):
                return None, f"line {n}: a word mixes ASCII and non-ASCII digits"
    return text, None


def pt_scalar(v):
    v = (v or "").strip()
    if v[:1] in ("\"", "'"):
        q = v[0]
        end = v.find(q, 1)
        while q == "'" and end != -1 and v[end + 1:end + 2] == "'":
            end = v.find(q, end + 2)
        if end != -1:
            rest = v[end + 1:].strip()
            if not rest or rest.startswith("#"):
                inner = v[1:end]
                return (inner.replace("''", "'") if q == "'" else inner).strip()
        return v
    v = _pt_re.split(r"[ \t]+#", v, maxsplit=1)[0].strip()
    return "" if v in (">", "|", ">-", "|-", ">+", "|+") else v


def pt_front_matter(text):
    """-> (dict, body_start, error). body_start is the 0-based index of the first body line."""
    lines = text.split("\n")
    if not lines or lines[0].rstrip(" \t") != "---":
        return None, 0, "line 1: the file does not open with a --- front matter line"
    end = next((i for i in range(1, len(lines)) if lines[i].rstrip(" \t") == "---"), None)
    if end is None:
        return None, 0, "front matter opens with --- but never closes"
    out, seen, cur = {}, {}, None
    for n in range(1, end):
        line = lines[n]
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0] in " \t":
            if cur is None:
                return None, 0, f"line {n + 1}: indented text before any key"
            out[cur] = (out[cur] + " " + line.strip()).strip()
            continue
        if _PT_SPACED_KEY.match(line) or _PT_QUOTED_KEY.match(line):
            return None, 0, f"line {n + 1}: a key written with quotes or a space before its colon"
        m = _PT_KEY.match(line)
        if not m:
            return None, 0, f"line {n + 1}: not a `key: value` line"
        low = m.group(1).lower()
        if low in seen:
            return None, 0, f"line {n + 1}: duplicate key `{m.group(1)}` (first on line {seen[low]})"
        seen[low] = n + 1
        cur = m.group(1)
        out[cur] = pt_scalar(m.group(2))
    return out, end + 1, None


def pt_md_item(line):
    """-> (indent width, list marker or None, rest of the line after quote and list markers)."""
    m = _PT_ITEM.match(line)
    if not m:
        return 0, None, line.strip()
    return len(m.group(1).expandtabs(4)), m.group(3), m.group(4).strip()


def pt_md_kv(line):
    """-> (key, value) for a body line that reads as `key: value`, else None."""
    rest = pt_md_item(line)[2]
    m = _PT_KV_WRAPPED.match(rest)
    if m and (m.group(3) or m.group(4)):
        key, value = m.group(2), m.group(5)
    else:
        m = _PT_KV_PLAIN.match(rest)
        if not m:
            return None
        key, value = m.group(1), m.group(2) or ""
    value = value.strip()
    for w in ("**", "__", "*", "_", "`"):
        if len(value) > 2 * len(w) and value.startswith(w) and value.endswith(w):
            value = value[len(w):-len(w)].strip()
            break
    return _pt_re.sub(r"[ \t-]+", "_", key.strip().lower()), value


def pt_strip_comments(text):
    out, i = [], 0
    while True:
        j = text.find("<!--", i)
        if j == -1:
            out.append(text[i:])
            break
        out.append(text[i:j])
        k = text.find("-->", j + 4)
        hidden = text[j:] if k == -1 else text[j:k + 3]
        out.append("\n" * hidden.count("\n"))
        if k == -1:
            break
        i = k + 3
    return "".join(out)


def pt_fold(text):
    t = _pt_ud.normalize("NFKC", text or "").translate(_PT_DASHES).casefold()
    return " ".join(t.split())


def pt_date(text):
    m = _PT_DATE.match((text or "").strip())
    if not m:
        return None
    try:
        return _pt_date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None
# <<< packtext v1 <<<

KIB = 1024
MIB = 1024 * 1024
CLASS_LIMITS = (("L0", 2 * KIB), ("L1", 32 * KIB), ("L2", 2 * MIB))
HARD_CAP = 64 * MIB
MAX_KEYS = 50


def sanitize(v, limit=40):
    s = "".join(c if 32 <= ord(c) < 127 else "?" for c in str(v))
    return s if len(s) <= limit else s[:limit] + "..."


def size_class(n):
    for name, top in CLASS_LIMITS:
        if n <= top:
            return name
    return "L3"


def hash_file(path):
    """-> (sha256 hex, byte count, line count). Reads the whole file in chunks; cuts nothing."""
    h = hashlib.sha256()
    size = newlines = 0
    last = b"\n"
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1 << 20)
            if not chunk:
                break
            h.update(chunk)
            size += len(chunk)
            newlines += chunk.count(b"\n")
            last = chunk[-1:]
    return h.hexdigest(), size, newlines + (0 if size == 0 or last == b"\n" else 1)


def load_records(text, name):
    """-> (kind, records) for JSON, JSONL or CSV text; ("text", None) for anything else.
    Raises csv.Error for a CSV that cannot be read."""
    lower = name.lower()
    if lower.endswith((".csv", ".tsv")):
        rows = list(csv.reader(io.StringIO(text, newline=""), delimiter="\t" if lower.endswith(".tsv") else ","))
        rows = [r for r in rows if any(c.strip() for c in r)]
        if not rows:
            return "csv", []
        head = rows[0]
        return "csv", [dict(zip(head, r)) for r in rows[1:]] if head else []
    try:
        data = json.loads(text)
        return "json", data if isinstance(data, list) else [data]
    except (ValueError, RecursionError):
        pass
    lines = [ln for ln in text.split("\n") if ln.strip()]
    try:
        recs = [json.loads(ln) for ln in lines]
    except (ValueError, RecursionError):
        return "text", None
    return ("jsonl", recs) if recs else ("text", None)


def digest(text, name, fields, ts_field, lines):
    out = []
    kind, recs = load_records(text, name)
    if recs is None:
        out.append(("PASS", "OM03", f"kind=text lines={lines}"))
        if fields or ts_field:
            out.append(("WARN", "OM03", "--field and --ts-field ignored: the text is not JSON, JSONL or CSV"))
        return out
    keys = sorted({str(k) for r in recs if isinstance(r, dict) for k in r if k is not None})
    shown = ",".join(sanitize(k) for k in keys[:MAX_KEYS]) or "(none)"
    if len(keys) > MAX_KEYS:
        shown += f",... ({len(keys)} keys)"
    out.append(("PASS", "OM03", f"kind={kind} records={len(recs)} keys={shown}"))
    for f in fields:
        seen, missing = set(), 0
        for r in recs:
            if isinstance(r, dict) and f in r:
                seen.add(json.dumps(r[f], sort_keys=True, ensure_ascii=True))
            else:
                missing += 1
        out.append(("PASS", "OM03", f"field={sanitize(f)} unique={len(seen)} missing={missing}"))
    if ts_field:
        vals, skipped = [], 0
        for r in recs:
            v = r.get(ts_field) if isinstance(r, dict) else None
            if isinstance(v, str) and v:
                vals.append(v)
            else:
                skipped += 1
        first = sanitize(min(vals)) if vals else "none"
        last = sanitize(max(vals)) if vals else "none"
        out.append(("PASS", "OM03", f"ts_field={sanitize(ts_field)} first={first} last={last} skipped={skipped}"))
    return out


def link_on_path(path, root):
    """-> True when FILE, or any folder between the folder (--root, or the one that holds FILE) and
    FILE, is a symbolic link. Lexical: nothing is resolved or followed to decide it."""
    ap = os.path.abspath(path)
    ar = os.path.abspath(root) if root else os.path.dirname(ap)
    rel = os.path.relpath(ap, ar)
    if rel == os.pardir or rel.startswith(os.pardir + os.sep):
        return os.path.islink(ap)  # not lexically under the folder: the realpath check decides the rest
    cur = ar
    for part in rel.split(os.sep):
        cur = os.path.join(cur, part)
        if os.path.islink(cur):
            return True
    return False


def analyse(path, root=None, fields=(), ts_field=None):
    """-> list of (level, id, detail). Raises FileNotFoundError when path does not exist."""
    p = Path(path)
    if not os.path.lexists(path):
        raise FileNotFoundError(path)
    try:
        folder = os.path.realpath(root if root else (p.parent if str(p.parent) else "."))
        real = os.path.realpath(path)
        if os.path.commonpath([folder, real]) != folder:
            return [("FAIL", "OM04", "resolves outside the folder; refused, nothing was read")]
        if link_on_path(path, root):
            return [("FAIL", "OM04", "is, or is reached through, a symbolic link; evidence folders hold "
                     "regular files only (as verify_evidence E08); refused, nothing was read")]
        out = []
        try:
            st = os.stat(real)
        except OSError:
            return out + [("FAIL", "OM05", "not a readable regular file (broken link?)")]
        if not stat.S_ISREG(st.st_mode):
            return out + [("FAIL", "OM05", "not a regular file")]
        if st.st_size > HARD_CAP:
            return out + [("FAIL", "OM02", f"size {st.st_size} bytes is over the 64 MiB cap; "
                           "stop and ask Hank Hill; nothing was read, hashed or cut")]
        sha, size, lines = hash_file(real)
        cls = size_class(size)
        out.append(("PASS", "OM01", f"size={size} sha256={sha} lines={lines} class={cls}"))
        if cls == "L3":
            out.append(("WARN", "OM05", "class L3: digest only; read the text through Boomhauer, as cited slices"))
        text, err = pt_read(real)
        if err:
            out.append(("WARN", "OM03", f"no digest: {err}"))
            return out
        try:
            return out + digest(text, p.name, list(fields), ts_field, lines)
        except csv.Error as e:
            return out + [("WARN", "OM03", f"no digest: the CSV cannot be read ({e.__class__.__name__})")]
    except FileNotFoundError:
        raise
    except Exception as e:  # fail closed
        return [("FAIL", "OM06", f"internal error {e.__class__.__name__}; no result")]


def run(path, root, fields, ts_field):
    try:
        findings = analyse(path, root, fields, ts_field)
    except FileNotFoundError:
        print(f"output_manifest: no such path: {sanitize(path, 200)}", file=sys.stderr)
        return 2
    fails = 0
    for level, cid, detail in findings:
        print(f"{level} {cid} {sanitize(path, 200)}: {detail}")
        fails += level == "FAIL"
    print(f"1 file manifested, {fails} FAIL")
    return fails


def parse_args(args):
    """-> ("self-test" | "help", None) or ("run", (path, root, fields, ts_field)), or None (exit 2)."""
    if args == ["--self-test"]:
        return ("self-test", None)
    if args in (["-h"], ["--help"]):
        return ("help", None)
    path, root, fields, ts_field, i = None, None, [], None, 0
    while i < len(args):
        a = args[i]
        if a in ("--root", "--field", "--ts-field"):
            if i + 1 >= len(args) or args[i + 1].startswith("-"):
                return None
            if a == "--root":
                if root is not None:
                    return None
                root = args[i + 1]
            elif a == "--field":
                fields.append(args[i + 1])
            else:
                if ts_field is not None:
                    return None
                ts_field = args[i + 1]
            i += 2
        elif a.startswith("-") or path is not None:
            return None
        else:
            path = a
            i += 1
    return ("run", (path, root, fields, ts_field)) if path is not None else None


def self_test():
    tmp = Path(tempfile.mkdtemp(prefix="output-manifest-selftest-"))
    wrong = total = 0

    def put(name, data):
        p = tmp / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        return p

    def flat(found):
        return "\n".join(f"{lv} {cid} {d}" for lv, cid, d in found)

    def case(name, got, want_fail=(), has=(), lacks=(), want_warn=()):
        nonlocal wrong, total
        total += 1
        text = flat(got)
        fails = sorted({cid for lv, cid, _ in got if lv == "FAIL"})
        warns = {cid for lv, cid, _ in got if lv == "WARN"}
        ok = (fails == sorted(want_fail) and set(want_warn) <= warns
              and all(h in text for h in has) and not any(x in text for x in lacks))
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected FAIL {sorted(want_fail)} "
              f"has {list(has)}, got FAIL {fails} text {text[:240]!r}")

    def try_analyse(p, **kw):
        try:
            return analyse(str(p), **kw)
        except Exception as e:  # a crash is a wrong case, never a pass
            return [("CRASH", "OM99", f"{e.__class__.__name__}: {e}")]

    def sha(b):
        return hashlib.sha256(b).hexdigest()

    try:
        # OM01: manifest and classes
        b = b"alpha\nbeta\n"
        case("small file: size, sha256, lines, L0", try_analyse(put("a.txt", b)), (),
             (f"size={len(b)}", f"sha256={sha(b)}", "lines=2", "class=L0"))
        case("no trailing newline still counts the last line", try_analyse(put("b.txt", b"a\nb")), (),
             ("lines=2",))
        case("empty file is L0 with no lines", try_analyse(put("e.txt", b"")), (),
             ("size=0", "lines=0", "class=L0"))
        case("2048 bytes is L0", try_analyse(put("l0.txt", b"x" * 2048)), (), ("class=L0",))
        case("2049 bytes is L1", try_analyse(put("l1.txt", b"x" * 2049)), (), ("class=L1",))
        case("32769 bytes is L2", try_analyse(put("l2.txt", b"x" * 32769)), (), ("class=L2",))
        case("exactly 2 MiB is L2", try_analyse(put("l2b.txt", b"x\n" * MIB)), (), ("class=L2",))
        case("2 MiB + 1 is L3 and warns", try_analyse(put("l3.txt", b"x\n" * MIB + b"y")), (),
             ("class=L3",), (), ("OM05",))
        # OM02: over the hard cap, nothing read
        big = tmp / "big.bin"
        with open(big, "wb") as f:
            f.truncate(HARD_CAP + 1)
        case("over 64 MiB fails and reads nothing", try_analyse(big), ("OM02",),
             ("64 MiB",), ("sha256=",))
        # OM03: digests
        jl = (b'{"id": 1, "status": "open", "ts": "2026-12-01T10:00:00-06:00"}\n'
              b'{"status": "closed", "id": 2, "ts": "2026-12-03T10:00:00-06:00"}\n'
              b'{"id": 3, "status": "open", "ts": "2026-12-02T10:00:00-06:00"}\n')
        got = try_analyse(put("r.jsonl", jl), fields=["status"], ts_field="ts")
        case("jsonl: records, keys, unique, first and last", got, (),
             ("kind=jsonl", "records=3", "keys=id,status,ts", "field=status unique=2 missing=0",
              "first=2026-12-01T10:00:00-06:00", "last=2026-12-03T10:00:00-06:00"))
        arr = b'[{"id":1,"status":"a"},{"id":2,"status":"a"},{"id":3,"status":"b"}]'
        case("json array: records and keys", try_analyse(put("r.json", arr), fields=["status", "nope"]),
             (), ("kind=json", "records=3", "keys=id,status", "field=status unique=2",
                  "field=nope unique=0 missing=3"))
        case("json object counts as one record", try_analyse(put("o.json", b'{"k": 1, "j": 2}')), (),
             ("kind=json", "records=1", "keys=j,k"))
        csvb = b"host,port,seen\nh1,80,2026-12-02\nh2,80,2026-12-01\nh3,443,2026-12-03\n"
        case("csv: records, header keys, unique, first and last",
             try_analyse(put("r.csv", csvb), fields=["port"], ts_field="seen"), (),
             ("kind=csv", "records=3", "keys=host,port,seen", "field=port unique=2",
              "first=2026-12-01", "last=2026-12-03"))
        case("plain text gets the line count and kind text", try_analyse(put("p.txt", b"one\ntwo\n")),
             (), ("kind=text", "lines=2"))
        case("broken json is plain text, not a crash", try_analyse(put("bad.json", b'{"a": [1, 2')), (),
             ("kind=text",))
        case("binary content: manifest, no digest, WARN", try_analyse(put("z.bin", b"\x00\x01\x02abc")),
             (), ("sha256=", "class=L0"), ("kind=",), ("OM03",))
        case("non-UTF-8 content: no digest, WARN", try_analyse(put("n.txt", b"caf\xe9\n")), (),
             ("sha256=",), ("kind=",), ("OM03",))
        case("hidden character: no digest, WARN",
             try_analyse(put("h.json", '{"a": "x\u200by"}'.encode("utf-8"))), (), ("sha256=",),
             ("kind=",), ("OM03",))
        evil = '{"a\\nFAIL OM01 forged": 1, "' + "k" * 80 + '": 2}'
        got = try_analyse(put("evil.json", evil), fields=["a\nFAIL OM01 forged"])
        case("file-supplied keys are cut and printable", got, (), ("kind=json", "..."), ())
        total += 1
        ok = all("\n" not in d for _, _, d in got)
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test no raw line break reaches a detail line")
        # determinism and no writes
        before = sorted(p.name for p in tmp.iterdir())
        a = flat(try_analyse(tmp / "r.jsonl", fields=["status"], ts_field="ts"))
        c = flat(try_analyse(tmp / "r.jsonl", fields=["status"], ts_field="ts"))
        after = sorted(p.name for p in tmp.iterdir())
        total += 1
        ok = a == c and a != "" and before == after
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test same file gives the same lines and nothing is written")
        # OM04 / OM05: links and special files
        outside = tmp / "outside"
        inside = tmp / "folder"
        inside.mkdir()
        (outside).mkdir()
        (outside / "secret.txt").write_text("not in the folder\n", encoding="utf-8")
        (inside / "real.txt").write_text("in the folder\n", encoding="utf-8")
        os.symlink(str(outside / "secret.txt"), str(inside / "out-link.txt"))
        os.symlink(str(inside / "real.txt"), str(inside / "in-link.txt"))
        case("symlink resolving outside the folder is refused",
             try_analyse(inside / "out-link.txt"), ("OM04",), (), ("sha256=",))
        case("symlink resolving outside --root is refused",
             try_analyse(inside / "in-link.txt", root=str(outside)), ("OM04",), (), ("sha256=",))
        # Every link FAILs, as in verify_evidence E08 and index.py: evidence folders hold regular files only.
        case("symlink resolving inside the folder is refused too, nothing read",
             try_analyse(inside / "in-link.txt"), ("OM04",), (), ("sha256=",))
        (inside / "real-dir").mkdir()
        (inside / "real-dir" / "f.txt").write_bytes(b"x\n")
        os.symlink(str(inside / "real-dir"), str(inside / "link-dir"))
        case("a file reached through a linked folder under --root is refused, nothing read",
             try_analyse(inside / "link-dir" / "f.txt", root=str(inside)), ("OM04",), (), ("sha256=",))
        case("the same file by its real path passes",
             try_analyse(inside / "real-dir" / "f.txt", root=str(inside)), (), ("sha256=",))
        case("a folder is not a manifest target", try_analyse(inside), ("OM05",), (), ("sha256=",))
        total += 1
        try:
            analyse(str(tmp / "missing.txt"))
            ok = False
        except FileNotFoundError:
            ok = True
        except Exception:
            ok = False
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test a missing path raises FileNotFoundError (exit 2)")
        # classes by size, without making big files
        total += 1
        ok = [size_class(n) for n in (0, 2048, 2049, 32768, 32769, 2 * MIB, 2 * MIB + 1)] == \
            ["L0", "L0", "L1", "L1", "L2", "L2", "L3"]
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test class boundaries 2 KB, 32 KB, 2 MB")

        def argv_case(name, argv, want):
            nonlocal wrong, total
            total += 1
            try:
                got = parse_args(argv)
            except Exception as e:
                got = f"crash: {e.__class__.__name__}: {e}"
            ok = got == want
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected {want!r}, got {got!r}")

        argv_case("an unknown option is a usage error", ["--bogus", "f"], None)
        argv_case("no path is a usage error", ["--field", "a"], None)
        argv_case("two paths are a usage error", ["a", "b"], None)
        argv_case("--field needs a value", ["f", "--field"], None)
        argv_case("--self-test takes nothing else", ["--self-test", "f"], None)
        argv_case("options and path", ["f", "--field", "a", "--field", "b", "--ts-field", "t", "--root", "d"],
                  ("run", ("f", "d", ["a", "b"], "t")))
        total += 1
        ok = run(str(tmp / "missing.txt"), None, [], None) == 2
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test run() exits 2 for a missing path")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"self-test: {total} cases, {wrong} wrong")
    return wrong


def main():
    try:
        parsed = parse_args(sys.argv[1:])
        if parsed is None:
            print("usage: output_manifest.py FILE [--root FOLDER] [--field NAME ...] [--ts-field NAME]"
                  " | --self-test | --help", file=sys.stderr)
            sys.exit(2)
        mode, payload = parsed
        if mode == "self-test":
            sys.exit(min(self_test(), 100))
        if mode == "help":
            print(__doc__)
            sys.exit(0)
        sys.exit(min(run(*payload), 100))
    except SystemExit:
        raise
    except Exception as e:  # fail closed
        print(f"FAIL OM06 internal error: {e.__class__.__name__}")
        sys.exit(1)


if __name__ == "__main__":
    main()
