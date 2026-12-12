#!/usr/bin/env python3
"""Lint an incident timeline, and optionally its evidence index. PROPOSED, form checks only.

    python3 -I -B scripts/timeline_lint.py TIMELINE.md [EVIDENCE-INDEX.md]
    python3 -I -B scripts/timeline_lint.py --self-test

Reads the first pipe table that has the timeline columns (and, in the second file, the first
table that has the index columns). Tables inside code fences are ignored.

Both files are read with the pack's shared strict reader (_tools/packtext.py, copied below):
a file that is not UTF-8, or holds a hidden or line-breaking character (a zero-width space,
U+2028, a form feed) or a word that mixes scripts (a Cyrillic letter in a Latin path), is
unreadable; front matter, when the file opens with ---, must parse (no duplicate key, no
`key : value`, a continuation line folds into the key above); HTML comments are blanked before
any table is read, so a hidden table, row or cell never counts toward a pass.

  I00  the timeline is readable under those rules (in the index file the same failure is I06)
  I01  a timeline table with every required column exists and has at least one row
  I02  time_utc and time_ct are well formed and name the same instant; the Central Time
       offset is -06:00 or -05:00 (and the right one for the date, when the system has
       time zone data); `unknown` is allowed only in both cells together, with confidence low
  I03  evidence_path is filled and sha256 is 64 lowercase hex
  I04  source and event are filled; kind is observed|inferred; confidence is high|medium|low
  I05  WARN when rows with known times are out of time order
  I06  with an index: the index table exists, every sha256 in it is 64 hex, and every
       timeline (evidence_path, sha256) pair is a row of the index

It does not open the evidence files and does not prove a hash matches a file: run
`sha256sum -c SHA256SUMS` for that. Standard library only. Read-only: writes nothing except
inside a temporary directory during --self-test. Exit code = number of FAIL lines, capped at 100.
Unknown options exit 2.
"""
import re
import shutil
import sys
import tempfile
from datetime import datetime, timezone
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

try:
    from zoneinfo import ZoneInfo
    CT = ZoneInfo("America/Chicago")
except Exception:  # no time zone data on this system: the DST part of I02 is skipped
    CT = None

TIMELINE_COLS = ["seq", "time_utc", "time_ct", "source", "event", "kind", "evidence_path", "sha256", "confidence"]
INDEX_COLS = ["ev_id", "path", "sha256"]
HEX64 = re.compile(r"^[0-9a-f]{64}$")
UTC_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$", re.A)
CT_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}-0[56]:00$", re.A)


def cells(line):
    s = line.strip()
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") else s
    return [c.strip().strip("`").strip() for c in s.split("|")]


def tables(text):
    """-> [(header names lower-cased, [row dict])] for each pipe table outside code fences."""
    lines, fence = [], None
    for line in text.split("\n"):
        s = line.lstrip()
        if s.startswith("```") or s.startswith("~~~"):
            fence = None if fence == s[:3] else (fence or s[:3])
            lines.append("")
            continue
        lines.append("" if fence else line)
    out, i = [], 0
    while i < len(lines) - 1:
        if lines[i].lstrip().startswith("|") and re.match(r"^\s*\|?\s*:?-{3,}", lines[i + 1]):
            head = [h.lower() for h in cells(lines[i])]
            rows, j = [], i + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                c = cells(lines[j])
                rows.append(dict(zip(head, c + [""] * (len(head) - len(c)))))
                j += 1
            out.append((head, rows))
            i = j
        else:
            i += 1
    return out


def pick(text, cols):
    for head, rows in tables(text):
        if all(c in head for c in cols):
            return rows
    return None


def read(path):
    """-> (visible body, error message or None). The shared strict reader; front matter, when
    present, must parse; HTML comments are blanked so hidden text never counts."""
    text, err = pt_read(path)
    if err:
        return "", err if err.startswith("cannot read") else f"cannot read: {err}"
    start = 0
    if text.split("\n", 1)[0].rstrip(" \t") == "---":
        _, start, err = pt_front_matter(text)
        if err:
            return "", f"front matter does not parse: {err}"
    return pt_strip_comments("\n".join(text.split("\n")[start:])), None


def check_times(row):
    """-> (problem or None, aware datetime or None)."""
    u, c = row["time_utc"], row["time_ct"]
    if u == "unknown" or c == "unknown":
        if u != c:
            return "one time is `unknown` and the other is not", None
        if row["confidence"] != "low":
            return "unknown time must carry confidence low", None
        return None, None
    if not UTC_RE.match(u):
        return f"time_utc `{u}` is not YYYY-MM-DDTHH:MM:SSZ", None
    if not CT_RE.match(c):
        return f"time_ct `{c}` is not YYYY-MM-DDTHH:MM:SS-06:00 or -05:00", None
    try:
        du = datetime.fromisoformat(u[:-1] + "+00:00")
        dc = datetime.fromisoformat(c)
    except ValueError as e:
        return f"not a real date or time: {e}", None
    if du != dc:
        return f"time_utc {u} and time_ct {c} are not the same instant", None
    if CT is not None:
        want = du.astimezone(CT).utcoffset()
        if dc.utcoffset() != want:
            hours = int(want.total_seconds() // 3600)
            return f"time_ct offset is wrong for that date: Central Time was UTC{hours:+03d}:00", None
    return None, du.astimezone(timezone.utc)


def findings(timeline, index=None):
    """-> list of (level, check_id, file, detail)."""
    out = []
    text, err = read(timeline)
    if err:
        return [("FAIL", "I00", timeline, err)]
    rows = pick(text, TIMELINE_COLS)
    if not rows:
        return [("FAIL", "I01", timeline, "no timeline table with columns " + ", ".join(TIMELINE_COLS) + ", or it has no rows")]
    out.append(("PASS", "I01", timeline, f"timeline table found, {len(rows)} row(s)"))
    bad = {"I02": 0, "I03": 0, "I04": 0}
    stamps = []
    for n, row in enumerate(rows, 1):
        who = f"row {row['seq'] or n}"
        problem, when = check_times(row)
        if problem:
            bad["I02"] += 1
            out.append(("FAIL", "I02", timeline, f"{who}: {problem}"))
        elif when is not None:
            stamps.append(when)
        if not row["evidence_path"] or not HEX64.match(row["sha256"]):
            bad["I03"] += 1
            out.append(("FAIL", "I03", timeline, f"{who}: needs an evidence_path and a 64-hex lowercase sha256"))
        probs = []
        if not row["source"]:
            probs.append("source is empty")
        if not row["event"]:
            probs.append("event is empty")
        if row["kind"] not in ("observed", "inferred"):
            probs.append(f"kind `{row['kind']}` is not observed or inferred")
        if row["confidence"] not in ("high", "medium", "low"):
            probs.append(f"confidence `{row['confidence']}` is not high, medium or low")
        if probs:
            bad["I04"] += 1
            out.append(("FAIL", "I04", timeline, f"{who}: " + "; ".join(probs)))
    for cid, label in (("I02", "times"), ("I03", "evidence path and hash"), ("I04", "source, event, kind, confidence")):
        if not bad[cid]:
            out.append(("PASS", cid, timeline, f"{label} well formed in every row"))
    if stamps != sorted(stamps):
        out.append(("WARN", "I05", timeline, "rows with known times are not in time order"))
    if index is not None:
        itext, err = read(index)
        irows = None if err else pick(itext, INDEX_COLS)
        if not irows:
            out.append(("FAIL", "I06", index, err or "no evidence index table with columns " + ", ".join(INDEX_COLS)))
            return out
        ok = True
        for r in irows:
            if not r["path"] or not HEX64.match(r["sha256"]):
                ok = False
                out.append(("FAIL", "I06", index, f"{r['ev_id'] or 'a row'}: needs a path and a 64-hex lowercase sha256"))
        known = {(r["path"], r["sha256"]) for r in irows}
        for n, row in enumerate(rows, 1):
            pair = (row["evidence_path"], row["sha256"])
            if all(pair) and pair not in known:
                ok = False
                out.append(("FAIL", "I06", timeline, f"row {row['seq'] or n}: evidence path and hash are not a row of the index"))
        if ok:
            out.append(("PASS", "I06", index, f"index well formed, {len(irows)} row(s), every timeline citation is in it"))
    return out


def run(args):
    fails = 0
    for level, cid, f, detail in findings(args[0], args[1] if len(args) > 1 else None):
        print(f"{level} {cid} {f}: {detail}")
        fails += level == "FAIL"
    print(f"{len(args)} file(s) checked, {fails} FAIL")
    return fails


def self_test():
    a, b = "a" * 64, "b" * 64
    head = "| seq | time_utc | time_ct | source | event | kind | evidence_path | sha256 | confidence |\n|---|---|---|---|---|---|---|---|---|\n"
    ihead = "| ev_id | path | sha256 | supplied_by |\n|---|---|---|---|\n"
    good_row = f"| 1 | 2026-12-07T14:03:22Z | 2026-12-07T08:03:22-06:00 | EV-01 line 4 | first request | observed | ev/app.log | {a} | high |\n"
    unknown_row = f"| 2 | unknown | unknown | EV-02 page 1 | setting already changed | observed | ev/shot.png | {b} | low |\n"
    index = "# index\n\n" + ihead + f"| EV-01 | ev/app.log | {a} | Hank Hill |\n| EV-02 | ev/shot.png | {b} | Hank Hill |\n"
    cases = [
        ("good", "# t\n\n" + head + good_row + unknown_row, index, set()),
        ("no-table", "# t\n\nNo table here.\n", None, {"I01"}),
        ("fenced-table-only", "# t\n\n```\n" + head + good_row + "```\n", None, {"I01"}),
        ("instants-differ", "# t\n\n" + head + good_row.replace("08:03:22-06:00", "09:03:22-06:00"), None, {"I02"}),
        ("utc-without-z", "# t\n\n" + head + good_row.replace("14:03:22Z", "14:03:22"), None, {"I02"}),
        ("unknown-not-low", "# t\n\n" + head + unknown_row.replace("| low |", "| high |"), None, {"I02"}),
        ("half-unknown", "# t\n\n" + head + good_row.replace("2026-12-07T14:03:22Z", "unknown"), None, {"I02"}),
        ("short-hash", "# t\n\n" + head + good_row.replace(a, "abc123"), None, {"I03"}),
        ("no-path", "# t\n\n" + head + good_row.replace("ev/app.log", ""), None, {"I03"}),
        ("bad-confidence", "# t\n\n" + head + good_row.replace("| high |", "| certain |"), None, {"I04"}),
        ("bad-kind", "# t\n\n" + head + good_row.replace("| observed |", "| seen |"), None, {"I04"}),
        ("not-in-index", "# t\n\n" + head + good_row + unknown_row, "# index\n\n" + ihead + f"| EV-01 | ev/app.log | {a} | Hank Hill |\n", {"I06"}),
        ("index-missing-table", "# t\n\n" + head + good_row, "# index\n\nnothing\n", {"I06"}),
    ]
    if CT is not None:  # July is daylight time: -06:00 is the wrong offset even though the instants match
        july = good_row.replace("2026-12-07T14:03:22Z", "2026-07-07T14:03:22Z").replace("2026-12-07T08:03:22-06:00", "2026-07-07T08:03:22-06:00")
        cases.append(("wrong-dst-offset", "# t\n\n" + head + july, None, {"I02"}))
    # 2026-12-10: the shared strict reader's tricks (hidden text, hidden characters, front matter).
    z, cyr_o = chr(0x200B), chr(0x043E)
    ztext = "# t\n\n" + head + good_row.replace("ev/app.log", "ev/app" + z + ".log")
    cases += [
        ("hidden-table-in-comment", "# t\n\n<!--\n" + head + good_row + "-->\n\n" + head + good_row.replace(a, "abc123"),
         None, {"I03"}),
        ("only-table-in-comment", "# t\n\n<!--\n" + head + good_row + "-->\n", None, {"I01"}),
        ("hidden-evidence-path", "# t\n\n" + head + good_row.replace("ev/app.log", "<!-- ev/app.log -->"), None, {"I03"}),
        ("hidden-index-table", "# t\n\n" + head + good_row,
         "# index\n\n<!--\n" + ihead + f"| EV-01 | ev/app.log | {a} | Hank Hill |\n-->\n", {"I06"}),
        ("zero-width-space-in-cell", ztext, index.replace("ev/app.log", "ev/app" + z + ".log"), {"I00"}),
        ("zero-width-space-in-index", "# t\n\n" + head + good_row, index.replace("Hank Hill", "Hank" + z + " Hill"), {"I06"}),
        ("line-separator-in-row", "# t\n\n" + head + good_row.replace("first request", "first" + chr(0x2028) + "request"),
         None, {"I00"}),
        ("form-feed-in-row", "# t\n\n" + head + good_row.replace("first request", "first" + chr(0x0C) + "request"),
         None, {"I00"}),
        ("homoglyph-in-path", "# t\n\n" + head + good_row.replace("ev/app.log", "ev/app.l" + cyr_o + "g"),
         index.replace("ev/app.log", "ev/app.l" + cyr_o + "g"), {"I00"}),
        ("not-utf8", ("# t\n\n" + head + good_row).encode("utf-8").replace(b"first request", b"first \xe9 request"),
         None, {"I00"}),
        ("front-matter-duplicate-key", "---\nid: a\nid: b\n---\n# t\n\n" + head + good_row, None, {"I00"}),
        ("front-matter-spaced-key", "---\nid : a\n---\n# t\n\n" + head + good_row, None, {"I00"}),
        ("front-matter-continuation-is-one-value", "---\nid: TL-x\ntitle: one\n  two\n---\n# t\n\n" + head + good_row,
         None, set()),
        ("fullwidth-digits-in-time", "# t\n\n" + head + good_row.replace(
            "2026-12-07T14:03:22Z", "".join(chr(0xFF10 + int(c)) for c in "2026") + "-12-07T14:03:22Z"), None, {"I02"}),
        ("mixed-digits-in-time", "# t\n\n" + head + good_row.replace("2026-12-07T14:03:22Z", chr(0xFF12) + "026-12-07T14:03:22Z"),
         None, {"I00"}),
        ("bold-header-is-not-the-column", "# t\n\n" + head.replace("| seq |", "| **seq** |") + good_row, None, {"I01"}),
        ("plus-marked-rows-are-not-a-table", "# t\n\n" + "".join("+ " + ln + "\n" for ln in (head + good_row).splitlines()),
         None, {"I01"}),
    ]
    argv_cases = [
        ("unknown-option", ["--bogus", "t.md"], None),
        ("self-test-takes-nothing-else", ["--self-test", "t.md"], None),
        ("three-files", ["a.md", "b.md", "c.md"], None),
        ("timeline-and-index", ["t.md", "i.md"], ("run", ["t.md", "i.md"])),
    ]
    tmp = Path(tempfile.mkdtemp(prefix="timeline-lint-selftest-"))
    wrong = 0
    try:
        for name, args, want in argv_cases:
            try:
                got = parse_args(args)
            except Exception as e:  # a crash counts as wrong
                got = f"crash: {e.__class__.__name__}: {e}"
            ok = got == want
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test argv {name}: expected {want!r}, got {got!r}")
        for name, ttext, itext, expect in cases:
            t = tmp / f"{name}-timeline.md"
            if isinstance(ttext, bytes):
                t.write_bytes(ttext)
            else:
                t.write_text(ttext, encoding="utf-8")
            i = None
            if itext is not None:
                i = tmp / f"{name}-index.md"
                i.write_text(itext, encoding="utf-8")
            got = {cid for level, cid, _, _ in findings(t, i) if level == "FAIL"}
            ok = got == expect
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected FAIL ids {sorted(expect)}, got {sorted(got)}")
        order = tmp / "order-timeline.md"
        late = good_row.replace("2026-12-07T14:03:22Z", "2026-12-07T15:03:22Z").replace("08:03:22-06:00", "09:03:22-06:00")
        order.write_text("# t\n\n" + head + late + good_row, encoding="utf-8")
        res = findings(order)
        ok = any(l == "WARN" and c == "I05" for l, c, _, _ in res) and not any(l == "FAIL" for l, _, _, _ in res)
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test out-of-order: expected one WARN I05 and no FAIL")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    note = "" if CT is not None else " (no time zone data: the daylight-time case was skipped)"
    print(f"self-test: {len(cases) + len(argv_cases) + 1} cases, {wrong} wrong{note}")
    return wrong


def parse_args(args):
    """-> ("self-test" | "help" | "run", files), or None for a usage error (exit 2)."""
    if args == ["--self-test"]:
        return ("self-test", [])
    if args in (["-h"], ["--help"]):
        return ("help", [])
    if not 1 <= len(args) <= 2 or any(a.startswith("-") for a in args):
        return None
    return ("run", list(args))


def main():
    parsed = parse_args(sys.argv[1:])
    if parsed is None:
        print("usage: timeline_lint.py TIMELINE.md [EVIDENCE-INDEX.md] | --self-test | --help", file=sys.stderr)
        sys.exit(2)
    mode, files = parsed
    if mode == "self-test":
        sys.exit(min(self_test(), 100))
    if mode == "help":
        print(__doc__)
        sys.exit(0)
    sys.exit(min(run(files), 100))


if __name__ == "__main__":
    main()
