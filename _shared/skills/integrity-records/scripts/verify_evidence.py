#!/usr/bin/env python3
"""Verify a SHA256SUMS file against the files beside it, and lint action-log lines. PROPOSED, 2026-12-08.

    python3 -I -B scripts/verify_evidence.py SUMS_OR_FOLDER [...] [--log ACTION_LOG.md ... [--allow-foreign-layout]]
    python3 -I -B scripts/verify_evidence.py --self-test

SUMS_OR_FOLDER is a SHA256SUMS file, or a folder that holds one. Each --log names an action
log. --allow-foreign-layout turns L01 (a log with no line in this format) from FAIL into WARN,
for every log in the run; use it only for a log known to use another layout, and read that log
by hand. It changes no other check, and without any --log it is a usage error. When it softens
an L01, the last line says so: `... 0 FAIL (--allow-foreign-layout: N log(s) not linted)`. It
does not soften L01 for a log in this pack's own layout (check:, transcript:, deviation: lines
and no path: line): that log recorded no file change, so it stays FAIL.

A run that verifies nothing FAILs (hardening rule H4): a folder with no SHA256SUMS is E00, a
SHA256SUMS with no entries is E07, a log with no path: line is L01.

This script is new. It has no live counterpart and replaces no live check script: the live
roe-check.sh (pinned in _meta/live-pins.json) stays authoritative on the box.

Every hash is computed here with hashlib. No other program is called.

SHA256SUMS checks (handoff brief, section 12.5; check C2 of roe-least-agency):
  E00 no readable SHA256SUMS
  E01 a line is malformed, or the list fails the shared strict reader (not UTF-8, a hidden or
      line-breaking character such as a zero-width space, a word that mixes scripts)
  E02 a listed file is missing or is not a regular file
  E03 a listed file's hash differs
  E04 a file in the folder is unlisted, or a subfolder cannot be listed
  E05 a listed path is absolute, uses `..`, or resolves outside the folder through a link
  E06 a path is listed twice (WARN when both lines carry the same hash)
  E07 the list is empty
  E08 a symbolic link or special file: a listed path passes through a link (to a file or a
      folder), or the folder holds a link, a broken link, a named pipe or a device, listed or
      not. SHA256SUMS itself included. The folder is walked without following links.

Action-log checks. The fields are from the brief (Part 2, section 4); the line syntax is this
pack's proposal:  - path: P | prior: H or (new) | new: H | time: ISO | hood: id or none
  L00 cannot read the log: not UTF-8, a hidden or line-breaking character, a word that mixes
      scripts, or front matter (when the log opens with ---) that does not parse
  L01 no line in this format (an empty log, prose only, another layout): nothing was verified.
      WARN instead of FAIL with --allow-foreign-layout, except for a log that holds only this
      pack's check:, transcript: or deviation: lines (always FAIL: no file change to verify)
  L02 a field is missing or misplaced, or a line reads like an action-log line (it carries two
      of path:, prior:, new:) and does not parse as one
  L03 prior or new is not a sha256      L07 WARN time offset is not America/Chicago's
  L04 WARN prior equals new             L09 the chain for a path is broken
  L05 time is not ISO 8601 with offset  L10 WARN a time is earlier than the line before
  L06 time is in the future             L11 an action-log line sits inside an HTML comment
  L08 hood is not exactly one Hood message id (t45u or t3s2, ASCII digits) or `none`. A value
      that only contains an id fails; a parent reminder id (pt45u) never counts; a deletion
      needs an id.
How lines are read: the shared strict reader (_tools/packtext.py, copied below) reads every
body line, so the list markers -, *, +, 1., 1), a blockquote, a bold or capitalised key all
read as the same `path:` line. HTML comments are blanked before the lines are read: hidden
text never counts toward a pass, and a log line hidden in one is L11.

Conventions (_meta/schema.md, section 4): standard library only; no network, no subprocess,
no eval; read-only (writes only inside a temporary directory during --self-test); one line per
finding `PASS|WARN|FAIL <check-id> <file>: <detail>`; exit code = FAIL count, capped at 100.
Unknown options exit 2.
"""
import contextlib
import hashlib
import io
import os
import re
import shutil
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path, PurePosixPath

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

SUMS_NAME = "SHA256SUMS"
SUMS_LINE = re.compile(r"^([0-9a-fA-F]{64}) [ *](.+)$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
LOG_FIELDS = ["prior", "new", "time", "hood"]
OTHER_LOG_KEYS = frozenset(["check", "transcript", "deviation"])  # the pack's other log lines (record-formats.md 3)
LOG_LIKE = re.compile(r"(?<![A-Za-z0-9_])(path|prior|new)[ \t]*:", re.I | re.A)
PT_ONLY = re.compile(r"(?<![A-Za-z0-9_-])pt[0-9]+(?:u|s[0-9]+)(?![A-Za-z0-9_])", re.I | re.A)
TIMESTAMP = re.compile(r"^([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2})(?::([0-9]{2})(?:\.[0-9]+)?)?"
                       r"(Z|[+-][0-9]{2}:?[0-9]{2})$", re.A)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def check_sums(target):
    """-> list of (level, check_id, detail) for one SHA256SUMS file or the folder holding it."""
    target = Path(target)
    sums = target / SUMS_NAME if target.is_dir() else target
    text, err = pt_read(sums)
    if err:
        if err.startswith("cannot read"):
            return [("FAIL", "E00", f"no readable {SUMS_NAME}: {err[len('cannot read: '):]}")]
        return [("FAIL", "E01", f"{sums.name} {err}")]
    folder = sums.parent.resolve()
    out, listed = [], {}
    for n, line in enumerate(text.split("\n"), 1):
        if not line.strip() or line.startswith("#"):
            continue
        m = SUMS_LINE.match(line)
        if not m:
            out.append(("FAIL", "E01", f"line {n}: not `<64 hex>  <relative path>`"))
            continue
        digest, name = m.group(1).lower(), m.group(2)
        pure = PurePosixPath(name)
        if pure.is_absolute() or ".." in pure.parts or "\\" in name:
            out.append(("FAIL", "E05", f"line {n}: the path is absolute or leaves the folder"))
            continue
        rel = pure.as_posix()
        rel = rel[2:] if rel.startswith("./") else rel
        if rel in (SUMS_NAME, sums.name):
            out.append(("FAIL", "E01", f"line {n}: the list must not list itself"))
            continue
        if rel in listed:
            same = listed[rel] == digest
            out.append(("WARN" if same else "FAIL", "E06",
                        f"line {n}: `{rel}` is listed twice" + ("" if same else " with different hashes")))
            continue
        listed[rel] = digest
    if not listed and not out:
        out.append(("FAIL", "E07", "the list is empty"))
    ok, named = 0, set()
    for rel, digest in sorted(listed.items()):
        f = folder / rel
        link = first_link(folder, rel)
        if link is not None:
            named.add(link)
            if not resolves_inside(f, folder):
                out.append(("FAIL", "E05", f"`{rel}` resolves outside the folder through the symbolic link `{link}`"))
            out.append(("FAIL", "E08", f"`{rel}` passes through the symbolic link `{link}`; it was not hashed. "
                                       "Evidence is regular files inside the folder"))
            continue
        if not f.is_file():
            out.append(("FAIL", "E02", f"`{rel}` is listed but missing, or is not a regular file"))
            continue
        try:
            actual = sha256_file(f)
        except OSError as e:
            out.append(("FAIL", "E02", f"`{rel}` cannot be read: {e.strerror or e}"))
            continue
        if actual != digest:
            out.append(("FAIL", "E03", f"`{rel}` listed {digest} computed {actual}"))
        else:
            ok += 1
    on_disk, cannot_list = set(), []
    for dirpath, dirnames, filenames in os.walk(folder, followlinks=False, onerror=cannot_list.append):
        base = Path(dirpath)
        for name in sorted(dirnames + filenames):
            p = base / name
            rel = p.relative_to(folder).as_posix()
            if p.is_symlink():
                if rel not in named:
                    out.append(("FAIL", "E08", f"`{rel}` is a symbolic link; evidence is regular files inside the folder"))
            elif name in filenames:
                if p.is_file():
                    if rel != sums.name:
                        on_disk.add(rel)
                else:
                    out.append(("FAIL", "E08", f"`{rel}` is not a regular file (a named pipe, socket or device)"))
    for e in cannot_list:
        out.append(("FAIL", "E04", f"cannot list `{e.filename}`: {e.strerror or e}; an unlisted file could sit there"))
    for rel in sorted(on_disk - set(listed)):
        out.append(("FAIL", "E04", f"`{rel}` is in the folder but not listed"))
    if not any(level == "FAIL" for level, _, _ in out):
        out.append(("PASS", "E03", f"{ok} file(s) match and none is unlisted"))
    return out


def first_link(folder, rel):
    """-> the first leading part of rel that is a symbolic link under folder, else None."""
    parts = PurePosixPath(rel).parts
    cur = folder
    for i, part in enumerate(parts):
        cur = cur / part
        if cur.is_symlink():
            return "/".join(parts[:i + 1])
    return None


def resolves_inside(path, folder):
    try:
        return path.resolve().is_relative_to(folder)
    except (OSError, RuntimeError):  # a link loop: it does not resolve inside
        return False


def parse_timestamp(v):
    """-> aware datetime, or None when the value is not ISO 8601 with an offset."""
    m = TIMESTAMP.match(v)
    if not m:
        return None
    off = m.group(7)
    if off == "Z":
        tz = timezone.utc
    else:
        digits = off[1:].replace(":", "")
        if int(digits[2:]) > 59:
            return None
        delta = timedelta(hours=int(digits[:2]), minutes=int(digits[2:]))
        if delta > timedelta(hours=14):
            return None
        tz = timezone(-delta if off[0] == "-" else delta)
    try:
        return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)),
                        int(m.group(5)), int(m.group(6) or 0), tzinfo=tz)
    except ValueError:
        return None


def central_offsets(moment):
    try:
        from zoneinfo import ZoneInfo
        return {moment.astimezone(ZoneInfo("America/Chicago")).utcoffset()}
    except Exception:
        return {timedelta(hours=-6), timedelta(hours=-5)}


def split_fields(rest):
    """`P | prior: X | new: Y | ...` -> (path, [(key, value), ...]). A field reads as pt_md_kv reads a line."""
    parts = [p.strip() for p in rest.split(" | ")]
    pairs = []
    for p in parts[1:]:
        kv = pt_md_kv(p)
        if kv:
            pairs.append((kv[0], kv[1].strip("`").strip()))
            continue
        key, sep, value = p.partition(":")
        pairs.append((key.strip().strip("*_`").strip().lower(), value.strip().strip("`").strip()) if sep else ("", p))
    return parts[0].strip("`").strip(), pairs


def log_line(line):
    """-> (path, pairs) when the body line is a `path:` line in any list or emphasis form, else None."""
    kv = pt_md_kv(line)
    return split_fields(kv[1]) if kv and kv[0] == "path" else None


def looks_like_log(line):
    """True for a line that carries two of `path:`, `prior:`, `new:`, also in fullwidth or another case."""
    return len({m.group(1).lower() for m in LOG_LIKE.finditer(pt_fold(line))}) >= 2


def hood_problem(value, deletion):
    """-> (cites an id, problem or None) for the hood field. Only the whole value counts."""
    v = value.strip()
    if PT_HOOD_ID.fullmatch(v):
        return True, None
    if v.lower() == "none":
        return False, ("a deletion needs Hood's message id" if deletion else None)
    pt = PT_ONLY.search(v)
    if pt and not PT_HOOD_ID.search(v):
        return False, (f"hood cites `{pt.group(0)}`, a parent reminder id. A pt id never counts alone: "
                       "write Hood's own t-form message id")
    return False, ("hood is not exactly one Hood message id (t45u or t3s2) or `none`. "
                   "A paraphrase, or a value that only contains an id, is a claim, not an id.")


def comment_lines(text):
    """-> [(1-based line number, text)] for every line, or part of one, inside an HTML comment."""
    out, i = [], 0
    while True:
        j = text.find("<!--", i)
        if j == -1:
            return out
        k = text.find("-->", j + 4)
        inner = text[j + 4:] if k == -1 else text[j + 4:k]
        first = text.count("\n", 0, j) + 1
        out.extend((first + off, piece) for off, piece in enumerate(inner.split("\n")))
        if k == -1:
            return out
        i = k + 3


def check_log(path, now=None, allow_foreign_layout=False):
    """-> list of (level, check_id, detail) for one action log. `now` is injectable for the self-test.

    A log with no line in the format is FAIL L01, or WARN L01 when allow_foreign_layout is set. A log
    with no `path:` line but with this pack's check:, transcript: or deviation: lines is in this
    pack's layout, so it stays FAIL L01 whatever the flag says."""
    now = now or datetime.now(timezone.utc)
    text, err = pt_read(path)
    if err:
        return [("FAIL", "L00", err if err.startswith("cannot read") else f"cannot read: {err}")]
    start = 0
    if text.split("\n", 1)[0].rstrip(" \t") == "---":
        _, start, err = pt_front_matter(text)
        if err:
            return [("FAIL", "L00", f"front matter does not parse: {err}")]
    body = "\n".join(text.split("\n")[start:])
    out, last_new, last_time, count, cited, other = [], {}, None, 0, 0, 0
    for n, piece in comment_lines(body):
        if log_line(piece) or looks_like_log(piece):
            out.append(("FAIL", "L11", f"line {start + n}: an action-log line sits inside an HTML comment, where a "
                                       "reader cannot see it. The log is append-only: every line stays visible"))
    for n, line in enumerate(pt_strip_comments(body).split("\n"), start + 1):
        parsed = log_line(line)
        if parsed is None:
            kv = pt_md_kv(line)
            other += bool(kv) and kv[0] in OTHER_LOG_KEYS and "time" in dict(split_fields(kv[1])[1])
            if looks_like_log(line):
                count += 1
                out.append(("FAIL", "L02", f"line {n}: reads like an action-log line but is not "
                                           "`- path: P | prior: ... | new: ... | time: ... | hood: ...`"))
            continue
        count += 1
        where = f"line {n}"
        logged_path, pairs = parsed
        keys = [k for k, _ in pairs]
        if not logged_path or keys[:4] != LOG_FIELDS:
            out.append(("FAIL", "L02", f"{where}: fields must be path, prior, new, time, hood, in that order, separated by ` | `"))
            continue
        f = dict(pairs[:4])
        prior_ok = f["prior"] == "(new)" or HEX64.match(f["prior"])
        new_ok = f["new"] == "(deleted)" or HEX64.match(f["new"])
        if not prior_ok:
            out.append(("FAIL", "L03", f"{where}: prior is not 64 lowercase hex characters or (new)"))
        if not new_ok:
            out.append(("FAIL", "L03", f"{where}: new is not 64 lowercase hex characters"))
        if prior_ok and new_ok and f["prior"] == f["new"]:
            out.append(("WARN", "L04", f"{where}: prior equals new, a change that changed nothing"))
        ts = parse_timestamp(f["time"])
        if ts is None:
            out.append(("FAIL", "L05", f"{where}: time is not ISO 8601 with a UTC offset"))
        else:
            if ts - now > timedelta(seconds=60):
                out.append(("FAIL", "L06", f"{where}: time is in the future. Take it from `date`."))
            if ts.utcoffset() not in central_offsets(ts):
                out.append(("WARN", "L07", f"{where}: time offset is not America/Chicago's for that date"))
            if last_time is not None and ts < last_time:
                out.append(("WARN", "L10", f"{where}: time is earlier than the line before it; the log is append-only"))
            last_time = ts
        has_id, problem = hood_problem(f["hood"], f["new"] == "(deleted)")
        cited += has_id
        if problem:
            out.append(("FAIL", "L08", f"{where}: {problem}"))
        if prior_ok and new_ok:
            if logged_path in last_new:
                before = last_new[logged_path]
                want = "(new)" if before == "(deleted)" else before
                if f["prior"] != want:
                    out.append(("FAIL", "L09", f"{where}: prior does not equal the new hash of this path's previous line; a change was not logged"))
            last_new[logged_path] = f["new"]
    if count == 0:
        if other:
            out.append(("FAIL", "L01", f"no `path:` line: {other} check/transcript/deviation line(s), no file change "
                                       "to verify. This log is in this pack's layout, so it is not a foreign one."))
        elif allow_foreign_layout:
            out.append(("WARN", "L01", "no `- path: ... | prior: ... | new: ... | time: ... | hood: ...` line found. "
                                       "--allow-foreign-layout was given: this log was not linted, read it by hand."))
        else:
            out.append(("FAIL", "L01", "no `- path: ... | prior: ... | new: ... | time: ... | hood: ...` line found, "
                                       "so nothing was verified. If this log is known to use another layout, rerun "
                                       "with --allow-foreign-layout (a WARN) and read the log by hand."))
    elif not any(level == "FAIL" for level, _, _ in out):
        out.append(("PASS", "L02", f"{count} action-log line(s) well formed; {cited} cite a Hood id, each a claim until a person reads the message"))
    return out


def run(sums, logs, allow_foreign_layout=False):
    fails = softened = 0

    def log_check(p):
        return check_log(p, allow_foreign_layout=allow_foreign_layout)

    for items, check in ((sums, check_sums), (logs, log_check)):
        for p in items:
            for level, cid, detail in check(p):
                print(f"{level} {cid} {p}: {detail}")
                fails += level == "FAIL"
                softened += check is log_check and level == "WARN" and cid == "L01"
    note = f" (--allow-foreign-layout: {softened} log(s) not linted)" if softened else ""
    print(f"{len(sums)} SHA256SUMS and {len(logs)} log(s) checked, {fails} FAIL{note}")
    return fails


def self_test(_setup_fault=False):
    """Every case runs its check inside the harness (hardening rule H2): an exception in a case is a
    FAIL line for that case, and the next case still runs. An exception outside a case (fixture
    setup) is one more wrong case and ends the run. Either way the summary line is printed and
    the return value is the number of wrong cases. `_setup_fault` lets the self-test prove that."""
    now = datetime(2026, 12, 8, 12, 0, 0, tzinfo=timezone(timedelta(hours=-6)))
    tmp = Path(tempfile.mkdtemp(prefix="verify-evidence-selftest-"))
    wrong = total = 0

    def crashed(name, e):
        print(f"FAIL self-test {name}: crash {e.__class__.__name__}: {e}")

    def report(name, got, want_fail, want_warn):
        nonlocal wrong, total
        total += 1
        try:
            got = got()
        except Exception as e:  # a crash counts as wrong (H2)
            wrong += 1
            crashed(name, e)
            return
        fails = {cid for level, cid, _ in got if level == "FAIL"}
        warns = {cid for level, cid, _ in got if level == "WARN"}
        clean_case = not want_fail and not want_warn
        ok = fails == want_fail and want_warn <= warns and not (clean_case and warns)
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected FAIL {sorted(want_fail)} WARN {sorted(want_warn)}, "
              f"got FAIL {sorted(fails)} WARN {sorted(warns)}")

    def folder(name):
        d = tmp / name
        (d / "doh").mkdir(parents=True)
        (d / "crt-sh.json").write_text('{"fixture": 1}\n', encoding="utf-8")
        (d / "doh" / "host-a.json").write_text('{"fixture": 2}\n', encoding="utf-8")
        rows = [f"{sha256_file(d / 'crt-sh.json')}  crt-sh.json",
                f"{sha256_file(d / 'doh' / 'host-a.json')}  ./doh/host-a.json"]
        (d / SUMS_NAME).write_text("\n".join(rows) + "\n", encoding="utf-8")
        return d

    def add_line(d, line):
        with open(d / SUMS_NAME, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    h1, h2, h3 = "a1" * 32, "b2" * 32, "c3" * 32

    def log(name, *rows):
        f = tmp / name
        f.write_text("# Fixture action log\n\n" + "\n".join(rows) + "\n", encoding="utf-8")
        return f

    def row(path="{KB}/recon/2026-12-06-fixture.md", prior="(new)", new=h1,
            time="2026-12-06T03:00:00-06:00", hood="none"):
        return f"- path: {path} | prior: {prior} | new: {new} | time: {time} | hood: {hood}"

    def raw(name, data):
        f = tmp / name
        f.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        return f

    try:
        if _setup_fault:
            raise RuntimeError("injected fixture fault")
        report("good folder, passed as a folder", lambda: check_sums(folder("good")), set(), set())
        report("good folder, passed as the file", lambda: check_sums(folder("good2") / SUMS_NAME), set(), set())
        report("no SHA256SUMS", lambda: check_sums(tmp / "nowhere"), {"E00"}, set())
        d = folder("missing"); (d / "crt-sh.json").unlink()
        report("a listed file is missing", lambda: check_sums(d), {"E02"}, set())
        d = folder("changed"); (d / "crt-sh.json").write_text('{"fixture": "edited"}\n', encoding="utf-8")
        report("a listed file was changed", lambda: check_sums(d), {"E03"}, set())
        d = folder("unlisted"); (d / "late.json").write_text("{}\n", encoding="utf-8")
        report("a file was added and not listed", lambda: check_sums(d), {"E04"}, set())
        d = folder("malformed"); add_line(d, "not a checksum line")
        report("a malformed line", lambda: check_sums(d), {"E01"}, set())
        d = folder("escape"); add_line(d, f"{h1}  ../outside.txt")
        report("a path that leaves the folder", lambda: check_sums(d), {"E05"}, set())
        d = folder("twice"); add_line(d, f"{h1}  crt-sh.json")
        report("a path listed twice with different hashes", lambda: check_sums(d), {"E06"}, set())
        d = tmp / "empty"; d.mkdir(); (d / SUMS_NAME).write_text("\n", encoding="utf-8")
        report("an empty list", lambda: check_sums(d), {"E07"}, set())

        chain = "{KB}/recon/2026-12-06-chain.md"
        good = log("good-log.md", row(),
                   row(path=chain, new=h2, time="2026-12-06T03:05:00-06:00", hood="t99u"),
                   row(path=chain, prior=h2, new=h3, time="2026-12-06T03:10:00-06:00", hood="t99u") + " | note: fixture")
        report("good log", lambda: check_log(good, now), set(), set())
        report("log that cannot be read", lambda: check_log(tmp / "no-such-log.md", now), {"L00"}, set())
        report("log with no lines in the format", lambda: check_log(log("prose.md", "Nothing was changed today."), now), {"L01"}, set())
        report("an empty log", lambda: check_log(raw("empty-log.md", b""), now), {"L01"}, set())
        report("a log with no lines, --allow-foreign-layout gives WARN L01",
               lambda: check_log(log("foreign.md", "Nothing was changed today."), now, allow_foreign_layout=True), set(), {"L01"})
        report("--allow-foreign-layout does not soften a FAIL in a log that has lines",
               lambda: check_log(log("foreign-bad.md", row(new="abc123")), now, allow_foreign_layout=True), {"L03"}, set())
        report("a field is missing", lambda: check_log(log("nofield.md", "- path: {KB}/x.md | prior: (new) | new: " + h1), now), {"L02"}, set())
        report("a hash is not a sha256", lambda: check_log(log("badhash.md", row(new="abc123")), now), {"L03"}, set())
        report("prior equals new", lambda: check_log(log("same.md", row(prior=h1, new=h1)), now), set(), {"L04"})
        report("time has no offset", lambda: check_log(log("notz.md", row(time="2026-12-06T03:00:00")), now), {"L05"}, set())
        report("time is in the future", lambda: check_log(log("future.md", row(time="2099-01-01T00:00:00-06:00")), now), {"L06"}, set())
        report("time is UTC, not Central", lambda: check_log(log("utc.md", row(time="2026-12-06T09:00:00Z")), now), set(), {"L07"})
        report("hood is a paraphrase", lambda: check_log(log("claim.md", row(hood="Hood approved this")), now), {"L08"}, set())
        report("a deletion with no id", lambda: check_log(log("deleted.md", row(prior=h1, new="(deleted)")), now), {"L08"}, set())
        report("a broken chain", lambda: check_log(log("chain.md", row(path=chain, new=h1),
                                               row(path=chain, prior=h2, new=h3, time="2026-12-06T03:10:00-06:00")), now), {"L09"}, set())
        report("a time that goes backwards", lambda: check_log(log("back.md", row(), row(path=chain, time="2026-12-06T02:00:00-06:00")), now), set(), {"L10"})

        # 2026-12-10 re-verification findings (CRIT-04, CRIT-05, CRIT-06, CRIT-10) and the shared reader's tricks.
        other = "{KB}/recon/other.md"
        dele = dict(prior=h1, new="(deleted)", time="2026-12-06T03:05:00-06:00")
        report("CRIT-04 a deletion cites a parent reminder id",
               lambda: check_log(log("del-pt.md", row(), row(hood="pt99u", **dele)), now), {"L08"}, set())
        report("CRIT-04 a gated write cites only a parent reminder id",
               lambda: check_log(log("write-pt.md", row(hood="pt99u")), now), {"L08"}, set())
        report("CRIT-04 a deletion id with Arabic-Indic digits is unreadable",
               lambda: check_log(log("del-arabic.md", row(), row(hood="t" + chr(0x0669) * 2 + "u", **dele)), now), {"L00"}, set())
        report("hood is a paraphrase that contains an id",
               lambda: check_log(log("claim-id.md", row(hood="Hood approved in t45u")), now), {"L08"}, set())
        report("hood is an id with a trailing claim",
               lambda: check_log(log("id-claim.md", row(hood="t45u (approved)")), now), {"L08"}, set())
        report("hood is an s-form id", lambda: check_log(log("s-form.md", row(hood="t3s2")), now), set(), set())
        for i, (label, mark, key) in enumerate((("+ marker", "+", "path"), ("1. marker", "1.", "path"),
                                                ("1) marker", "1)", "path"), ("capitalised Path key", "-", "Path"),
                                                ("bold key", "-", "**path:**"), ("blockquote", "> -", "path"))):
            bad = row(path=other, prior=h2, new="(deleted)", time="2026-12-06T03:05:00-06:00")
            bad = bad.replace("- path:", f"{mark} {key}" + ("" if key.endswith(":**") else ":"), 1)
            report(f"CRIT-05 a deletion written with a {label} still needs an id",
                   lambda: check_log(log(f"del-marker-{i}.md", row(), bad), now), {"L08"}, set())
        report("CRIT-05 a line in log form that does not parse is not skipped",
               lambda: check_log(log("loose.md", row().replace("- path:", "- path", 1)), now), {"L02"}, set())
        report("CRIT-10 fullwidth digits in the time",
               lambda: check_log(log("fullwidth.md", row(time=chr(0xFF12) + chr(0xFF10) + chr(0xFF12) + chr(0xFF16)
                                                 + "-12-06T03:00:00-06:00")), now), {"L05"}, set())
        report("an offset with 75 minutes is not a time",
               lambda: check_log(log("offset75.md", row(time="2026-12-06T03:00:00-06:75")), now), {"L05"}, set())
        report("a zero-width space hides a deletion line",
               lambda: check_log(log("zwsp.md", row(), row(path=other, prior=h2, new="(deleted)").replace(
                   "path:", "pa" + chr(0x200B) + "th:", 1)), now), {"L00"}, set())
        report("a line separator inside a log line",
               lambda: check_log(log("u2028.md", row() + chr(0x2028) + row(path=other)), now), {"L00"}, set())
        report("a log that is not UTF-8", lambda: check_log(raw("latin1.md", b"# log\n\n" + row().encode() + b" \xe9\n"), now),
               {"L00"}, set())
        report("an HTML comment hides a deletion line",
               lambda: check_log(log("comment-del.md", row(), "<!-- " + row(path=other, prior=h2, new="(deleted)") + " -->"), now),
               {"L11"}, set())
        report("an HTML comment hides the line that mends a broken chain",
               lambda: check_log(log("comment-chain.md", row(path=chain, new=h1),
                             "<!--\n" + row(path=chain, prior=h1, new=h2, time="2026-12-06T03:05:00-06:00") + "\n-->",
                             row(path=chain, prior=h2, new=h3, time="2026-12-06T03:10:00-06:00")), now),
               {"L09", "L11"}, set())
        report("log front matter with a duplicate key",
               lambda: check_log(raw("fm-dup.md", "---\nid: a\nid: b\n---\n" + row() + "\n"), now), {"L00"}, set())
        report("log front matter with a space before a colon",
               lambda: check_log(raw("fm-space.md", "---\nid : a\n---\n" + row() + "\n"), now), {"L00"}, set())
        report("log front matter with a continuation line is read as one value",
               lambda: check_log(raw("fm-fold.md", "---\nid: a\ntitle: one\n  two\n---\n" + row() + "\n"), now), set(), set())

        def sums_for(d, *names):
            (d / SUMS_NAME).write_text("".join(f"{sha256_file(d / n)}  {n}\n" for n in names), encoding="utf-8")

        def try_link(link, target):
            try:
                link.symlink_to(target)
                return True
            except (OSError, NotImplementedError):
                print(f"note: self-test could not make a symbolic link at {link.name}; that case is skipped")
                return False

        out = tmp / "outside"; out.mkdir(); (out / "secret.json").write_text("{}\n", encoding="utf-8")
        d = tmp / "ev-link-dir"; d.mkdir(); (d / "crt-sh.json").write_text("{}\n", encoding="utf-8")
        if try_link(d / "linked", out):
            sums_for(d, "crt-sh.json", "linked/secret.json")
            report("CRIT-06 a listed file behind a symbolic link to a folder outside", lambda: check_sums(d), {"E05", "E08"}, set())
        d = tmp / "ev-unlisted-link-dir"; d.mkdir(); (d / "crt-sh.json").write_text("{}\n", encoding="utf-8")
        if try_link(d / "unlisted-dir", out):
            sums_for(d, "crt-sh.json")
            report("CRIT-06 an unlisted symbolic link to a folder", lambda: check_sums(d), {"E08"}, set())
        d = tmp / "ev-link-file"; d.mkdir(); (d / "crt-sh.json").write_text("{}\n", encoding="utf-8")
        if try_link(d / "alias.json", "crt-sh.json"):
            sums_for(d, "crt-sh.json", "alias.json")
            report("CRIT-06 a listed file is a symbolic link inside the folder", lambda: check_sums(d), {"E08"}, set())
        d = tmp / "ev-broken-link"; d.mkdir(); (d / "crt-sh.json").write_text("{}\n", encoding="utf-8")
        if try_link(d / "gone.json", "no-such-file.json"):
            sums_for(d, "crt-sh.json")
            report("CRIT-06 an unlisted broken symbolic link", lambda: check_sums(d), {"E08"}, set())
        d = tmp / "ev-sums-link"; d.mkdir(); (d / "crt-sh.json").write_text("{}\n", encoding="utf-8")
        (out / "elsewhere.sums").write_text(f"{sha256_file(d / 'crt-sh.json')}  crt-sh.json\n", encoding="utf-8")
        if try_link(d / SUMS_NAME, out / "elsewhere.sums"):
            report("SHA256SUMS is itself a symbolic link", lambda: check_sums(d), {"E08"}, set())
        if hasattr(os, "mkfifo"):
            d = tmp / "ev-fifo"; d.mkdir(); (d / "crt-sh.json").write_text("{}\n", encoding="utf-8")
            os.mkfifo(d / "pipe")
            sums_for(d, "crt-sh.json")
            report("a named pipe in the folder", lambda: check_sums(d), {"E08"}, set())
        d = tmp / "ev-hidden-name"; d.mkdir(); hidden = "crt-sh" + chr(0x200B) + ".json"
        (d / hidden).write_text("{}\n", encoding="utf-8")
        sums_for(d, hidden)
        report("a listed path holds a zero-width space", lambda: check_sums(d), {"E01"}, set())
        d = folder("dir-listed"); add_line(d, f"{h1}  doh")
        report("a listed path is a folder", lambda: check_sums(d), {"E02"}, set())

        def argv_case(name, argv, want):
            nonlocal wrong, total
            total += 1
            try:
                got = parse_args(argv)
            except Exception as e:  # a crash counts as wrong
                got = f"crash: {e.__class__.__name__}: {e}"
            ok = got == want
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected {want!r}, got {got!r}")

        argv_case("an unknown option is a usage error", ["--bogus", "ev"], None)
        argv_case("--self-test takes nothing else", ["--self-test", "ev"], None)
        argv_case("--log needs a file", ["ev", "--log"], None)
        argv_case("folders and logs", ["ev", "--log", "a.md", "ev2"], ("run", ["ev", "ev2"], ["a.md"], False))
        argv_case("--allow-foreign-layout with a log", ["--log", "a.md", "--allow-foreign-layout"],
                  ("run", [], ["a.md"], True))
        argv_case("--allow-foreign-layout with no --log is a usage error", ["ev", "--allow-foreign-layout"], None)
        argv_case("--allow-foreign-layout is not a log file", ["--log", "--allow-foreign-layout"], None)

        # The command line: run() as main() calls it, with its exit count and its last (summary) line.
        def run_case(name, sums, logs, foreign, want_exit, want_in_last="", want_not_in_last=""):
            nonlocal wrong, total
            total += 1
            buf = io.StringIO()
            try:
                with contextlib.redirect_stdout(buf):
                    got = run([str(p) for p in sums], [str(p) for p in logs], foreign)
            except Exception as e:  # a crash counts as wrong
                got = f"crash: {e.__class__.__name__}: {e}"
            last = buf.getvalue().rstrip("\n").split("\n")[-1]
            ok = (got == want_exit and want_in_last in last
                  and not (want_not_in_last and want_not_in_last in last))
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test run: {name}: expected exit {want_exit}, got {got!r}; "
                  f"last line {last!r}")

        def detail_case(name, got, cid, want_level, must_not_hold):
            nonlocal wrong, total
            total += 1
            try:
                got = got()
            except Exception as e:  # a crash counts as wrong (H2)
                wrong += 1
                crashed(name, e)
                return
            hits = [(level, detail) for level, c, detail in got if c == cid]
            ok = bool(hits) and all(level == want_level and must_not_hold not in detail for level, detail in hits)
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected {want_level} {cid} without "
                  f"{must_not_hold!r}, got {hits!r}")

        empty_log = raw("run-empty-log.md", b"")
        run_case("an empty --log FAILs L01 without the flag", [], [empty_log], False, 1)
        run_case("an empty --log with --allow-foreign-layout is a WARN, exit 0, and the summary says so",
                 [], [empty_log], True, 0, "(--allow-foreign-layout: 1 log(s) not linted)")
        run_case("--allow-foreign-layout on a well-formed log adds nothing to the summary",
                 [], [good], True, 0, "0 FAIL", "not linted")
        d = tmp / "run-empty-sums"; d.mkdir(); (d / SUMS_NAME).write_text("", encoding="utf-8")
        run_case("H4 a SHA256SUMS with no entries FAILs (E07)", [d], [], False, 1)
        d = tmp / "run-empty-folder"; d.mkdir()
        run_case("H4 an evidence folder with no files FAILs (E00)", [d], [], False, 1)
        pack_only = log("pack-only.md",
                        "- check: python3 -I -B scripts/x.py | result: fixture | time: 2026-12-06T03:00:00-06:00",
                        "- deviation: fixture | time: 2026-12-06T03:05:00-06:00")
        detail_case("a pack-layout log with no path: line is FAIL L01 and does not point to the flag",
                    lambda: check_log(pack_only, now), "L01", "FAIL", "--allow-foreign-layout")
        detail_case("a pack-layout log with no path: line stays FAIL L01 under --allow-foreign-layout",
                    lambda: check_log(pack_only, now, allow_foreign_layout=True), "L01", "FAIL", "--allow-foreign-layout")
        run_case("a pack-layout log with no path: line FAILs with --allow-foreign-layout", [], [pack_only], True, 1,
                 "", "not linted")
        report("a prose `Check:` line with no `| time:` field is not pack layout; the flag still gives WARN",
               lambda: check_log(log("foreign-check.md", "Check: all done today."), now, allow_foreign_layout=True), set(), {"L01"})

        # H2: a crash inside a case, or in fixture setup, is reported as a wrong case, never a traceback.
        def boom():
            raise ValueError("injected fault")

        def harness_case(name, call, want_wrong, want_line):
            nonlocal wrong, total
            saved, buf = (wrong, total), io.StringIO()
            try:
                with contextlib.redirect_stdout(buf):
                    got = call()
            except Exception as e:  # the harness itself crashed: that is the defect under test
                got = f"crash: {e.__class__.__name__}: {e}"
            delta = wrong - saved[0] if got is None else got
            wrong, total = saved
            total += 1
            text = buf.getvalue()
            ok = delta == want_wrong and want_line in text
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test harness: {name}: expected {want_wrong} wrong and "
                  f"{want_line!r}, got {delta!r} and {text.strip().splitlines()[-1:]!r}")

        harness_case("an exception in a report() case is one FAIL line, not a traceback",
                     lambda: report("fixture crash", boom, set(), set()), 1, "FAIL self-test fixture crash: crash ValueError")
        harness_case("an exception in a detail_case() case is one FAIL line, not a traceback",
                     lambda: detail_case("fixture crash", boom, "L01", "FAIL", ""), 1,
                     "FAIL self-test fixture crash: crash ValueError")
        harness_case("a fixture setup fault ends the run with a summary line and returns the wrong count",
                     lambda: self_test(_setup_fault=True), 1, "self-test: 1 cases, 1 wrong")
    except Exception as e:  # fixture setup failed outside any case (H2): one wrong case, then the summary
        total += 1
        wrong += 1
        crashed("fixture setup (the cases after it did not run)", e)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"self-test: {total} cases, {wrong} wrong")
    return wrong


def parse_args(args):
    """-> ("self-test" | "help" | "run", sums, logs, allow_foreign_layout), or None for a usage error (exit 2).

    --allow-foreign-layout without any --log is a usage error: it would change nothing."""
    if args == ["--self-test"]:
        return ("self-test", [], [], False)
    if args in (["-h"], ["--help"]):
        return ("help", [], [], False)
    sums, logs, foreign, i = [], [], False, 0
    while i < len(args):
        if args[i] == "--log":
            if i + 1 >= len(args) or args[i + 1].startswith("-"):
                return None
            logs.append(args[i + 1])
            i += 2
        elif args[i] == "--allow-foreign-layout":
            foreign = True
            i += 1
        elif args[i].startswith("-"):
            return None
        else:
            sums.append(args[i])
            i += 1
    if foreign and not logs:
        return None
    return ("run", sums, logs, foreign) if sums or logs else None


def main():
    parsed = parse_args(sys.argv[1:])
    if parsed is None:
        print("usage: verify_evidence.py SUMS_OR_FOLDER [...] [--log ACTION_LOG.md ... [--allow-foreign-layout]]"
              " | --self-test | --help", file=sys.stderr)
        sys.exit(2)
    mode, sums, logs, foreign = parsed
    if mode == "self-test":
        sys.exit(min(self_test(), 100))
    if mode == "help":
        print(__doc__)
        sys.exit(0)
    sys.exit(min(run(sums, logs, foreign), 100))


if __name__ == "__main__":
    main()
