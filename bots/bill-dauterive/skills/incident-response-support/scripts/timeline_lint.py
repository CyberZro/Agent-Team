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

Required timeline columns: seq, time_utc, time_ct, source, event, kind, evidence_path, sha256,
confidence. Optional columns gap_end_utc and gap_reason are needed only when a row has kind
`gap` (a hole in the supplied data); a table without gap rows may leave them out.

  I00  the timeline is readable under those rules (in the index file the same failure is I06)
  I01  a timeline table with every required column exists and has at least one row
  I02  time_utc and time_ct are well formed (YYYY-MM-DDTHH:MM:SS, then an optional fraction
       of 1 to 9 digits) and name the same instant to full precision; the Central Time
       offset is -06:00 or -05:00 (and the right one for the date, when the system has
       time zone data); `unknown` is allowed only in both cells together, with confidence low
  I03  a row of kind observed or inferred has an evidence_path (not `none`) and a sha256 of
       64 lowercase hex; a gap row has `none` in both cells, and any hash or path FAILs;
       a timeline whose every row is a gap cites no evidence and FAILs
  I04  source and event are filled; kind is observed|inferred|gap; confidence is high|medium|low
  I05  WARN when rows with known times are out of time order, compared to full precision
       (a gap row counts at its start time)
  I06  with an index: the index table exists, every sha256 in it is 64 hex, and every
       timeline (evidence_path, sha256) pair of a non-gap row is a row of the index
  I07  a gap row has the gap columns, a known start (time_utc and time_ct), a gap_end_utc
       that is a UTC time after the start or the word `open`, and a gap_reason; a row of
       another kind leaves both gap cells empty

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
GAP_COLS = ["gap_end_utc", "gap_reason"]  # optional: needed only when a row has kind `gap`
INDEX_COLS = ["ev_id", "path", "sha256"]
HEX64 = re.compile(r"^[0-9a-f]{64}$")
# Whole seconds, then an optional fraction of 1 to 9 digits (milliseconds, microseconds, nanoseconds).
UTC_RE = re.compile(r"^([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})(?:\.([0-9]{1,9}))?Z$", re.A)
CT_RE = re.compile(r"^([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})(?:\.([0-9]{1,9}))?(-0[56]:00)$", re.A)


def instant(whole, frac, offset):
    """-> (aware datetime to the second, nanoseconds) or raises ValueError. Compared as a tuple,
    so two times in the same second keep their order at full precision."""
    dt = datetime.fromisoformat(whole + offset)
    return dt.astimezone(timezone.utc), int((frac or "").ljust(9, "0"))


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


def utc_instant(text):
    """-> (datetime, nanoseconds) for a well-formed UTC time, else None."""
    m = UTC_RE.match(text)
    if not m:
        return None
    try:
        return instant(m.group(1), m.group(2), "+00:00")
    except ValueError:
        return None


def check_times(row):
    """-> (problem or None, (aware UTC datetime, nanoseconds) or None)."""
    u, c = row["time_utc"], row["time_ct"]
    if u == "unknown" or c == "unknown":
        if u != c:
            return "one time is `unknown` and the other is not", None
        if row["confidence"] != "low":
            return "unknown time must carry confidence low", None
        return None, None
    mu, mc = UTC_RE.match(u), CT_RE.match(c)
    if not mu:
        return f"time_utc `{u}` is not YYYY-MM-DDTHH:MM:SS[.fraction]Z", None
    if not mc:
        return f"time_ct `{c}` is not YYYY-MM-DDTHH:MM:SS[.fraction]-06:00 or -05:00", None
    try:
        iu = instant(mu.group(1), mu.group(2), "+00:00")
        ic = instant(mc.group(1), mc.group(2), mc.group(3))
        dc = datetime.fromisoformat(mc.group(1) + mc.group(3))
    except ValueError as e:
        return f"not a real date or time: {e}", None
    if iu != ic:
        return f"time_utc {u} and time_ct {c} are not the same instant", None
    if CT is not None:
        want = iu[0].astimezone(CT).utcoffset()
        if dc.utcoffset() != want:
            hours = int(want.total_seconds() // 3600)
            return f"time_ct offset is wrong for that date: Central Time was UTC{hours:+03d}:00", None
    return None, iu


def check_gap(row, start):
    """-> list of problems with a row's gap fields. start is the row's checked start instant or None."""
    end, reason = row.get("gap_end_utc"), row.get("gap_reason")
    if row["kind"] != "gap":
        if end or reason:
            return ["gap_end_utc and gap_reason are for kind `gap` rows only; leave them empty"]
        return []
    if end is None or reason is None:
        return ["a gap row needs the gap_end_utc and gap_reason columns in the table"]
    probs = []
    if row["time_utc"] == "unknown":
        probs.append("a gap needs a known start time in time_utc and time_ct")
    if not reason:
        probs.append("gap_reason is empty: say why nothing was supplied")
    if not end:
        probs.append("gap_end_utc is empty: write the end time or `open`")
    elif end != "open":
        stop = utc_instant(end)
        if stop is None:
            probs.append(f"gap_end_utc `{end}` is not YYYY-MM-DDTHH:MM:SS[.fraction]Z or `open`")
        elif start is not None and stop <= start:
            probs.append(f"gap_end_utc {end} is not after the gap start {row['time_utc']}")
    return probs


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
    bad = {"I02": 0, "I03": 0, "I04": 0, "I07": 0}
    stamps = []
    gaps = 0
    for n, row in enumerate(rows, 1):
        who = f"row {row['seq'] or n}"
        is_gap = row["kind"] == "gap"
        gaps += is_gap
        problem, when = check_times(row)
        if problem:
            bad["I02"] += 1
            out.append(("FAIL", "I02", timeline, f"{who}: {problem}"))
        elif when is not None:
            stamps.append(when)
        if is_gap:
            if row["evidence_path"] != "none" or row["sha256"] != "none":
                bad["I03"] += 1
                out.append(("FAIL", "I03", timeline, f"{who}: a gap row cites no evidence: evidence_path and sha256 read `none`"))
        elif not row["evidence_path"] or row["evidence_path"] == "none" or not HEX64.match(row["sha256"]):
            bad["I03"] += 1
            out.append(("FAIL", "I03", timeline, f"{who}: needs an evidence_path and a 64-hex lowercase sha256"))
        probs = []
        if not row["source"]:
            probs.append("source is empty")
        if not row["event"]:
            probs.append("event is empty")
        if row["kind"] not in ("observed", "inferred", "gap"):
            probs.append(f"kind `{row['kind']}` is not observed, inferred or gap")
        if row["confidence"] not in ("high", "medium", "low"):
            probs.append(f"confidence `{row['confidence']}` is not high, medium or low")
        if probs:
            bad["I04"] += 1
            out.append(("FAIL", "I04", timeline, f"{who}: " + "; ".join(probs)))
        gprobs = check_gap(row, when)
        if gprobs:
            bad["I07"] += 1
            out.append(("FAIL", "I07", timeline, f"{who}: " + "; ".join(gprobs)))
    if gaps == len(rows):  # never a quiet PASS: a timeline must cite some evidence
        bad["I03"] += 1
        out.append(("FAIL", "I03", timeline, "every row is a gap: no row cites evidence. "
                    "A timeline needs at least one observed or inferred row"))
    for cid, label in (("I02", "times"), ("I03", "evidence path and hash"), ("I04", "source, event, kind, confidence")):
        if not bad[cid]:
            out.append(("PASS", cid, timeline, f"{label} well formed in every row"))
    if not bad["I07"]:
        out.append(("PASS", "I07", timeline, f"{gaps} gap row(s), each with a start, an end or `open`, and a reason"))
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
            if row["kind"] == "gap":  # a gap cites no evidence (I03 checks its cells read `none`)
                continue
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
    # 2026-12-13: gap rows (kind gap, optional gap_end_utc and gap_reason columns) and fractional seconds.
    ghead = ("| seq | time_utc | time_ct | source | event | kind | evidence_path | sha256 | confidence | gap_end_utc | gap_reason |\n"
             "|---|---|---|---|---|---|---|---|---|---|---|\n")
    g_good = good_row.rstrip("\n") + "  |  |\n"
    gap_row = ("| 2 | 2026-12-07T14:05:00Z | 2026-12-07T08:05:00-06:00 | EV-01 lines 4412-4413 | no events in the supplied log"
               " | gap | none | none | medium | 2026-12-07T14:40:00Z | log rotation, rotated file not supplied |\n")
    open_gap = gap_row.replace("2026-12-07T14:40:00Z", "open")
    frac_a = good_row.replace("14:03:22Z", "14:03:22.250Z").replace("08:03:22-06:00", "08:03:22.25-06:00")
    frac_b = (good_row.replace("| 1 |", "| 2 |").replace("14:03:22Z", "14:03:22.750Z")
              .replace("08:03:22-06:00", "08:03:22.750-06:00"))
    cases += [
        ("gap-row-passes", "# t\n\n" + ghead + g_good + gap_row, index, set()),
        ("open-gap-row-passes", "# t\n\n" + ghead + g_good + open_gap, index, set()),
        ("gap-row-missing-reason", "# t\n\n" + ghead + g_good + gap_row.replace("log rotation, rotated file not supplied", ""),
         None, {"I07"}),
        ("gap-row-missing-end", "# t\n\n" + ghead + g_good + gap_row.replace("2026-12-07T14:40:00Z", ""), None, {"I07"}),
        ("gap-row-end-before-start", "# t\n\n" + ghead + g_good + gap_row.replace("14:40:00Z", "14:01:00Z"), None, {"I07"}),
        ("gap-row-unknown-start", "# t\n\n" + ghead + g_good + gap_row.replace(
            "2026-12-07T14:05:00Z | 2026-12-07T08:05:00-06:00", "unknown | unknown").replace("| medium |", "| low |"),
         None, {"I07"}),
        ("gap-row-with-hash", "# t\n\n" + ghead + g_good + gap_row.replace("| none | none |", f"| ev/app.log | {a} |"),
         index, {"I03"}),
        ("gap-row-without-gap-columns", "# t\n\n" + head + good_row + "| 2 | 2026-12-07T14:05:00Z | 2026-12-07T08:05:00-06:00"
         " | EV-01 lines 4412-4413 | no events | gap | none | none | medium |\n", None, {"I07"}),
        ("non-gap-row-without-hash", "# t\n\n" + ghead + g_good + g_good.replace("| 1 |", "| 2 |")
         .replace(f"| ev/app.log | {a} |", "| none | none |"), None, {"I03"}),
        ("non-gap-row-with-gap-cells", "# t\n\n" + ghead + good_row.rstrip("\n") + " 2026-12-07T14:40:00Z | why |\n",
         None, {"I07"}),
        ("only-gap-rows", "# t\n\n" + ghead + gap_row, None, {"I03"}),
        ("only-gap-rows-with-index", "# t\n\n" + ghead + gap_row + open_gap.replace("| 2 |", "| 3 |"), index, {"I03"}),
        ("non-gap-row-path-none", "# t\n\n" + head + good_row.replace("ev/app.log", "none"), None, {"I03"}),
        ("gap-row-hash-only", "# t\n\n" + ghead + g_good + gap_row.replace("| none | none |", f"| none | {a} |"), None, {"I03"}),
        ("gap-row-path-only", "# t\n\n" + ghead + g_good + gap_row.replace("| none | none |", "| ev/app.log | none |"),
         None, {"I03"}),
        ("fractions-same-instant","# t\n\n" + head + frac_a + frac_b, None, set()),
        ("fractions-differ-between-zones", "# t\n\n" + head + frac_a.replace("08:03:22.25-06:00", "08:03:22.26-06:00"),
         None, {"I02"}),
        ("fraction-too-long", "# t\n\n" + head + good_row.replace("14:03:22Z", "14:03:22.1234567890Z")
         .replace("08:03:22-06:00", "08:03:22.1234567890-06:00"), None, {"I02"}),
    ]
    # (name, timeline text, expect an I05 WARN): every one of these must have no FAIL.
    order_cases = [
        ("out-of-order", "# t\n\n" + head + good_row.replace("2026-12-07T14:03:22Z", "2026-12-07T15:03:22Z")
         .replace("08:03:22-06:00", "09:03:22-06:00") + good_row, True),
        ("same-second-fractions-in-order", "# t\n\n" + head + frac_a + frac_b, False),
        ("same-second-fractions-out-of-order", "# t\n\n" + head + frac_b + frac_a.replace("| 1 |", "| 3 |"), True),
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
        for name, ttext, want_warn in order_cases:
            order = tmp / f"{name}-timeline.md"
            order.write_text(ttext, encoding="utf-8")
            res = findings(order)
            warned = any(l == "WARN" and c == "I05" for l, c, _, _ in res)
            ok = warned == want_warn and not any(l == "FAIL" for l, _, _, _ in res)
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected {'one' if want_warn else 'no'} WARN I05 and no FAIL,"
                  f" got WARN I05 {warned}, FAIL ids {sorted({c for l, c, _, _ in res if l == 'FAIL'})}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    note = "" if CT is not None else " (no time zone data: the daylight-time case was skipped)"
    print(f"self-test: {len(cases) + len(argv_cases) + len(order_cases)} cases, {wrong} wrong{note}")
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
