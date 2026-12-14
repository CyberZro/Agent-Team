#!/usr/bin/env python3
"""Stack one supplied alert or log export, least common first. PROPOSED, an analysis aid.

    python3 -I -B scripts/stack_count.py EXPORT --field NAME [--field NAME ...] [--where NAME=VALUE ...]
                                         [--time NAME [--gap MINUTES]] [--format csv|jsonl] [--limit N]
    python3 -I -B scripts/stack_count.py --self-test
    python3 -I -B scripts/stack_count.py --help

Reads one export a human supplied as a file: CSV (comma-separated, the first record is the
header, RFC 4180 quoting) or JSONL (one JSON object per line). The format comes from the name
(.csv, .jsonl, .ndjson) or from --format. It groups the rows by the named fields and prints
each group with its count, its first and last seen time (with --time) and the line numbers of
its first rows, least common first, ties in order of first line. --where NAME=VALUE (repeatable,
all must hold) counts only the rows whose field NAME has that value: a string by its text, any
other JSON value by its compact JSON, so n=1 matches both 1 and "1"; an absent field never
matches. It is how a pivot reads one indicator's rows, and how one host's holes show. It is
not a check of an artifact and proves nothing about the events: it shows what the export
holds, so a person reads the rare end first.

The export is read with the pack's shared strict reader (_tools/packtext.py, copied below):
strict UTF-8, one leading BOM dropped, CRLF read as LF. A hidden or line-breaking character
(a lone CR, a NUL, a zero-width space, U+2028) or a word that mixes scripts (a Cyrillic
letter in a Latin host name) makes the whole export unreadable, and SC00 names the line. A
JSONL row is checked again after JSON decoding, so an escaped hidden character or look-alike
letter (written as a backslash-u escape) is a malformed row, not a quiet second value.

Output, in this order:
  1. finding lines, `PASS|WARN|FAIL <id> <export>: <detail>`
  2. the stack table, when at least one row was counted:
       STACK fields=<f1,f2> time=<name or -> where=<name="value",... or -> rows=<counted> groups=<n> complete=<yes|no>
             first=<time or -> last=<time or -> sha256=<64 hex of the bytes read>   (one line)
       count | first_seen | last_seen | <f1> | <f2> | lines
       <n> | <time or -> | <time or -> | <value> | <value> | <line>, <line> ... +<k> more
     A value prints as JSON: a string in double quotes; a number, true, false or null bare; an
     object or a list as compact JSON with sorted keys; `(absent)` when the row has no such
     field. A `|` inside a value prints as \\u007c and a line break as \\n, so each table row
     is one line, starts with its count, and no value can print a line that looks like a
     finding. A time with a zone, an offset or Unix time prints in UTC with Z; a zone-less
     time prints as written, with a T (WARN SC08). `lines` lists the first five physical
     lines of the group (the CSV header is line 1). complete=no when a row was left out or a
     time could not be read: the counts are then not the whole export. With --limit N only
     the N least common groups print, then `groups not printed: <k>`.
  3. the last line: `stack_count: <rows> row(s) counted, <groups> group(s), <F> FAIL, <W> WARN`

Rules (a rule that hits many rows prints one line per row for the first ten, then one line
for the rest, by line ranges):
  SC00 FAIL  the export cannot be read: missing, a link or not a regular file, over 64 MiB,
             changed while it was read, not UTF-8, a hidden or line-breaking character, a word
             that mixes scripts (the line is named)
  SC01 FAIL  the export has no data rows: empty, blank lines only, or a CSV header only
  SC02 WARN  line endings are mixed (CRLF and LF): read as LF, and line numbers count LF
  SC03 FAIL  a malformed row, by line: a CSV record whose cell count differs from the header,
             a quote inside an unquoted field, text after a closing quote, a quoted field never
             closed; a JSONL line that is not one JSON object, holds a duplicate key, NaN or
             Infinity, or decodes to a hidden character or a mixed-script word. The row is not
             counted and the table says complete=no. It is never skipped in silence.
  SC04 FAIL  the CSV header cannot be read, or names a column twice
  SC05 FAIL  a named field (--field or --time) is absent from every row: no table prints
  SC06 WARN  a named field is absent or empty in some rows: counted as (absent) or ""
  SC07 FAIL  a --time value cannot be read in a row (empty, absent, not a real time), or the
             export mixes zoned and zone-less times, which cannot be put in one order
  SC08 WARN  the --time values carry no zone: first and last seen print as written
  SC09 WARN  blank lines were skipped (by line)
  SC10 WARN  with --gap: a span longer than MINUTES with no row, across the rows counted (the
             whole export, or the rows --where keeps), with the time and line on each side
             (PASS when there is none). Not computed when SC07 found mixed zones. One host's
             holes show only with --where <host field>=<host>: other hosts' rows fill them.
  SC11 FAIL  with --where: no row matches, so nothing was counted (PASS names how many match).
             The checks after SC05 (SC06 to SC10) read only the rows that match.

Accepted times: YYYY-MM-DD, then T or a space, then HH:MM:SS, an optional fraction of 1 to 9
digits, then Z, +HH:MM, -HH:MM, +HHMM, -HHMM or nothing; or Unix time as 10 digits (seconds,
optional fraction) or 13 digits (milliseconds), as a string or a JSON number. ASCII digits
only. A dotted --field such as process.name reads that exact key in a JSONL row when the row
has it, and otherwise walks nested objects.

Limits: the reader refuses an export that holds a look-alike word even when that word is the
indicator; the SC00 line names it and a person decides. A word spelled wholly in another
script is not caught. CSV is comma-separated only. The table counts rows; it says nothing
about what is normal for a host or an account.

Standard library only. No network, no subprocess. Reads only the export named on the command
line; writes nothing except inside a temporary folder during --self-test. Exit code = number
of FAIL lines, capped at 100. A usage error (an unknown option, a missing or empty value, a
repeated option or field, a --where without `=` or without a name or naming a field twice,
--gap without --time, --self-test or -h beside anything else, no
--field, a format that cannot be told from the name) exits 2 before anything is read.
"""
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import stat
import sys
import tempfile
from datetime import datetime, timedelta, timezone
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


USAGE = ("usage: stack_count.py EXPORT --field NAME [--field NAME ...] [--where NAME=VALUE ...] "
         "[--time NAME [--gap MINUTES]] "
         "[--format csv|jsonl] [--limit N] | --self-test | --help")
MAX_BYTES = 64 * 1024 * 1024   # the large-output cap of integrity-records
ROW_LINES = 10                 # per rule: one line per row for the first ten, then one line for the rest
SHOW_LINES = 5                 # line numbers shown per group in the table
FORMATS = {".csv": "csv", ".jsonl": "jsonl", ".ndjson": "jsonl"}
ISO_TIME = re.compile(r"^([0-9]{4}-[0-9]{2}-[0-9]{2})[T ]([0-9]{2}:[0-9]{2}:[0-9]{2})(?:\.([0-9]{1,9}))?"
                      r"(Z|[+-][0-9]{2}:?[0-9]{2})?$", re.A)
UNIX_S = re.compile(r"^([0-9]{10})(?:\.([0-9]{1,9}))?$", re.A)
UNIX_MS = re.compile(r"^([0-9]{10})([0-9]{3})$", re.A)
ABSENT = ("a", "")


# ---------------------------------------------------------------- reading

def text_problem(s):
    """-> None, or why a decoded string is unsafe to count: the strict reader's own rules,
    applied after JSON decoding, so an escape cannot carry in what the raw text may not."""
    for ch in s:
        if pt_is_hidden(ch):
            return f"hidden or line-breaking character U+{ord(ch):04X}"
    for word in _PT_WORD.findall(s):
        found = _pt_scripts(word)
        other = found - {"LATIN", "ASCII-DIGIT"}
        if "LATIN" in found and other:
            return f"a word mixes Latin letters with {sorted(other)[0]} characters"
        if "ASCII-DIGIT" in found and other and any(c.isdigit() and not c.isascii() for c in word):
            return "a word mixes ASCII and non-ASCII digits"
    return None


def read_export(path):
    """-> (text, raw bytes, error). The export is read under the shared strict reader."""
    p = Path(path)
    try:
        st = os.lstat(p)
    except OSError as e:
        return None, None, f"cannot read: {e.__class__.__name__}"
    if stat.S_ISLNK(st.st_mode):
        return None, None, "is a link: name the supplied file itself"
    if not stat.S_ISREG(st.st_mode):
        return None, None, "not a regular file"
    if st.st_size > MAX_BYTES:
        return None, None, (f"{st.st_size} bytes, over the size cap of {MAX_BYTES} bytes (64 MiB): ask the "
                            "supplier for smaller exports, or ask Hank; never trim it yourself")
    try:
        raw = p.read_bytes()
    except OSError as e:
        return None, None, f"cannot read: {e.__class__.__name__}"
    text, err = pt_read(p)
    if err:
        return None, raw, err
    try:
        again = p.read_bytes()
    except OSError as e:
        return None, raw, f"cannot read: {e.__class__.__name__}"
    if again != raw:
        return None, raw, "the file changed while it was read: hash it again and stop (integrity-records)"
    return text, raw, None


def csv_records(text):
    """-> [(first line, last line, cells, problem or None)] for each CSV record, RFC 4180 style.
    A line break inside a quoted cell stays in the cell; the record keeps its first line."""
    out, i, n, line = [], 0, len(text), 1
    while i < n:
        start, cells, buf, state, prob = line, [], [], "start", None
        while True:
            if i >= n:
                if state == "quoted":
                    prob = prob or "a quoted cell is never closed before the end of the file"
                cells.append("".join(buf))
                end = line
                break
            ch = text[i]
            i += 1
            if state == "quoted":
                if ch == '"':
                    state = "closing"
                else:
                    line += ch == "\n"
                    buf.append(ch)
                continue
            if state == "closing":
                if ch == '"':
                    buf.append('"')
                    state = "quoted"
                    continue
                if ch not in ",\n":
                    prob = prob or "text after a closing quote"
                    buf.append(ch)
                    state = "plain"
                    continue
            if ch == ",":
                cells.append("".join(buf))
                buf, state = [], "start"
                continue
            if ch == "\n":
                cells.append("".join(buf))
                end = line
                line += 1
                break
            if ch == '"':
                if state == "start":
                    state = "quoted"
                    continue
                prob = prob or "a quote inside an unquoted cell"
            buf.append(ch)
            state = "plain"
        out.append((start, end, cells, prob))
    return out


def _no_dup_keys(pairs):
    keys = [k for k, _ in pairs]
    dup = next((k for k in keys if keys.count(k) > 1), None)
    if dup is not None:
        raise ValueError(f"duplicate key {json.dumps(dup, ensure_ascii=False)}")
    return dict(pairs)


def _no_constant(name):
    raise ValueError(f"{name} is not JSON")


def json_problem(obj):
    """-> None, or the first decoded key or string that the strict reader would refuse."""
    stack = [obj]
    while stack:
        cur = stack.pop()
        if isinstance(cur, dict):
            for k, v in cur.items():
                why = text_problem(k)
                if why:
                    return f"a key decodes to: {why}"
                stack.append(v)
        elif isinstance(cur, list):
            stack.extend(cur)
        elif isinstance(cur, str):
            why = text_problem(cur)
            if why:
                return f"a value decodes to: {why}"
    return None


def jsonl_rows(text):
    """-> (rows [(line, dict)], bad [(line, why)], blank [line])."""
    rows, bad, blank = [], [], []
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    for n, ln in enumerate(lines, 1):
        if not ln.strip():
            blank.append(n)
            continue
        try:
            obj = json.loads(ln, object_pairs_hook=_no_dup_keys, parse_constant=_no_constant)
        except (ValueError, RecursionError) as e:
            bad.append((n, f"not one JSON object ({e.__class__.__name__}: {str(e).split(':')[0]})"))
            continue
        if not isinstance(obj, dict):
            bad.append((n, f"a JSON {type(obj).__name__}, not an object"))
            continue
        why = json_problem(obj)
        if why:
            bad.append((n, why))
            continue
        rows.append((n, obj))
    return rows, bad, blank


def csv_rows(text):
    """-> (header or None, header problem, rows [(line, dict)], bad [(line, why)], blank [line])."""
    rows, bad, blank, header, hprob = [], [], [], None, None
    for start, end, cells, prob in csv_records(text):
        if cells == [""] and prob is None:
            blank.append(start)
            continue
        where = start if start == end else f"{start}-{end}"
        if header is None:
            if prob:
                return None, f"line {where}: the header cannot be read: {prob}", [], [], blank
            dup = next((c for c in cells if cells.count(c) > 1), None)
            if dup is not None:
                return None, f"line {where}: the header names column {json.dumps(dup)} twice", [], [], blank
            header = cells
            continue
        if prob:
            bad.append((start, f"line {where}: {prob}"))
        elif len(cells) != len(header):
            bad.append((start, f"line {where}: {len(cells)} cell(s), the header has {len(header)}"))
        else:
            rows.append((start, dict(zip(header, cells))))
    return header, hprob, rows, bad, blank


# ---------------------------------------------------------------- values and times

def lookup(row, name):
    """-> value, or ABSENT. The exact key first; then a dotted name walks nested objects."""
    if name in row:
        return row[name]
    cur = row
    for part in name.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return ABSENT
    return cur


def key_of(value):
    if value is ABSENT:
        return ABSENT
    if isinstance(value, str):
        return ("s", value)
    return ("j", json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False))


def show(key):
    kind, text = key
    if kind == "a":
        return "(absent)"
    if kind == "s":
        text = json.dumps(text, ensure_ascii=False)
    return text.replace("|", "\\u007c")


def parse_time(value):
    """-> (kind 'z' or 'n', sort key, display) or None. 'z' is placed in UTC; 'n' has no zone."""
    if isinstance(value, bool) or value is ABSENT or value is None:
        return None
    if isinstance(value, (int, float)):
        value = repr(value)
    if not isinstance(value, str):
        return None
    s = value.strip()
    m = UNIX_MS.match(s)
    if m:
        whole, frac = m.group(1), m.group(2)
    else:
        m = UNIX_S.match(s)
        whole, frac = (m.group(1), m.group(2) or "") if m else (None, None)
    if whole is not None:
        try:
            dt = datetime.fromtimestamp(int(whole), tz=timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
        return "z", (dt, int(frac.ljust(9, "0") or 0)), dt.strftime("%Y-%m-%dT%H:%M:%S") + (f".{frac}" if frac else "") + "Z"
    m = ISO_TIME.match(s)
    if not m:
        return None
    day, clock, frac, zone = m.group(1), m.group(2), m.group(3) or "", m.group(4)
    try:
        dt = datetime.strptime(day + "T" + clock, "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return None
    nanos = int(frac.ljust(9, "0") or 0)
    tail = f".{frac}" if frac else ""
    if zone is None:
        return "n", (dt, nanos), day + "T" + clock + tail
    if zone != "Z":
        hh, mm = int(zone[1:3]), int(zone[-2:])
        if hh > 23 or mm > 59:
            return None
        off = timedelta(hours=hh, minutes=mm) * (1 if zone[0] == "+" else -1)
        dt = dt.replace(tzinfo=timezone(off)).astimezone(timezone.utc)
    else:
        dt = dt.replace(tzinfo=timezone.utc)
    return "z", (dt, nanos), dt.strftime("%Y-%m-%dT%H:%M:%S") + tail + "Z"


# ---------------------------------------------------------------- the run

def ranges(nums):
    """[3, 4, 5, 9] -> '3-5, 9'."""
    out, nums = [], sorted(nums)
    i = 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        out.append(str(nums[i]) if i == j else f"{nums[i]}-{nums[j]}")
        i = j + 1
    return ", ".join(out)


def per_row(found, level, cid, items, label):
    """One finding per row for the first ROW_LINES rows, then one for the rest. items: [(line, detail)]."""
    for _, detail in items[:ROW_LINES]:
        found.append((level, cid, detail))
    rest = items[ROW_LINES:]
    if rest:
        found.append((level, cid, f"{len(rest)} more {label}, not listed one by one: lines {ranges([n for n, _ in rest])}"))


def holes(times, minutes):
    """-> [(line, detail)] for each span longer than `minutes` with no row, across the whole export."""
    seq = sorted((t[1], n, t[2]) for n, t in times.items())
    out = []
    for (k1, n1, s1), (k2, n2, s2) in zip(seq, seq[1:]):
        secs = (k2[0] - k1[0]).total_seconds() + (k2[1] - k1[1]) / 1e9
        if secs > minutes * 60:
            span = secs / 60
            span = str(int(span)) if span == int(span) else f"{span:.1f}"
            out.append((n1, f"no rows for {span} minute(s): from {s1} (line {n1}) to {s2} (line {n2}); "
                        "a hole is a gap row, never a quiet period"))
    return out


def matches(row, where):
    """True when the row holds every (name, value) in where: a string by its text, any other value by its
    compact JSON, so n=1 matches both 1 and "1". An absent field never matches."""
    for name, want in where:
        v = lookup(row, name)
        if v is ABSENT or (v if isinstance(v, str) else key_of(v)[1]) != want:
            return False
    return True


def where_text(where, sep):
    return sep.join(f"{n}={json.dumps(v, ensure_ascii=False)}" for n, v in where) if where else "-"


def analyse(path, fields, time_field, fmt, limit, gap=None, where=()):
    """-> (findings [(level, id, detail)], table lines, rows counted, groups)."""
    found = []
    text, raw, err = read_export(path)
    if err:
        return [("FAIL", "SC00", err)], [], 0, 0
    sha = hashlib.sha256(raw).hexdigest()
    found.append(("PASS", "SC00", f"read under the strict reader, {len(raw)} bytes, sha256 {sha}"))
    crlf = raw.count(b"\r\n")
    lf_only = raw.count(b"\n") - crlf
    if crlf and lf_only:
        found.append(("WARN", "SC02", f"line endings are mixed: {crlf} CRLF and {lf_only} LF; read as LF, line "
                      "numbers count LF. Two exports may have been joined: ask the supplier"))
    if fmt == "csv":
        header, hprob, rows, bad, blank = csv_rows(text)
    else:
        header, hprob = None, None
        rows, bad, blank = jsonl_rows(text)
    if blank:
        found.append(("WARN", "SC09", f"{len(blank)} blank line(s) skipped: lines {ranges(blank)}"))
    if hprob:
        found.append(("FAIL", "SC04", hprob))
        return found, [], 0, 0
    if not rows and not bad:
        what = "a header and no data rows" if header is not None else "no data rows"
        found.append(("FAIL", "SC01", f"the export has {what}: nothing to count"))
        return found, [], 0, 0
    per_row(found, "FAIL", "SC03", [(n, why if why.startswith("line ") else f"line {n}: {why}") for n, why in bad],
            "malformed rows")
    if not bad:
        found.append(("PASS", "SC03", f"every row well formed, {len(rows)} row(s)"))
    if not rows:
        return found, [], 0, 0
    named = list(fields) + ([time_field] if time_field and time_field not in fields else [])
    named += [n for n, _ in where if n not in named]
    missing = []
    for name in named:
        if fmt == "csv":
            gone = name not in header
        else:
            gone = all(lookup(r, name) is ABSENT for _, r in rows)
        if gone:
            missing.append(name)
            seen = header if fmt == "csv" else sorted({k for _, r in rows for k in r})
            listed = ", ".join(json.dumps(k, ensure_ascii=False) for k in seen[:30]) + (" ..." if len(seen) > 30 else "")
            found.append(("FAIL", "SC05", f"field {json.dumps(name, ensure_ascii=False)} is absent from every row; "
                          f"{'the header names' if fmt == 'csv' else 'top-level keys seen'}: {listed}"))
    if missing:
        return found, [], 0, 0
    found.append(("PASS", "SC05", "every named field is in the export: " + ", ".join(named)))
    if where:
        kept = [(n, r) for n, r in rows if matches(r, where)]
        if not kept:
            found.append(("FAIL", "SC11", f"no row matches --where {where_text(where, ' and ')}: nothing counted"))
            return found, [], 0, 0
        found.append(("PASS", "SC11", f"{len(kept)} of {len(rows)} row(s) match --where {where_text(where, ' and ')}; "
                      "only they are counted"))
        rows = kept
    for name in fields:
        thin = [n for n, r in rows if lookup(r, name) is ABSENT or lookup(r, name) == ""]
        if thin:
            found.append(("WARN", "SC06", f"field {json.dumps(name, ensure_ascii=False)} is absent or empty in "
                          f"{len(thin)} of {len(rows)} row(s): lines {ranges(thin)}; counted as (absent) or \"\""))
    times, bad_time, kinds = {}, [], {}
    if time_field:
        for n, r in rows:
            got = parse_time(lookup(r, time_field))
            if got is None:
                v = lookup(r, time_field)
                shown = "absent" if v is ABSENT else json.dumps(v, ensure_ascii=False)[:60]
                bad_time.append((n, f"line {n}: {time_field} {shown} is not a time this script reads"))
            else:
                times[n] = got
                kinds.setdefault(got[0], []).append(n)
        per_row(found, "FAIL", "SC07", bad_time, "rows with an unreadable time")
        if len(kinds) > 1:
            found.append(("FAIL", "SC07", f"times mix zoned values (lines {ranges(kinds['z'][:50])}) and zone-less "
                          f"values (lines {ranges(kinds['n'][:50])}): they cannot be put in one order"))
            times = {}
        elif "n" in kinds:
            found.append(("WARN", "SC08", f"{time_field} carries no zone: first and last seen print as written; "
                          "the zone is unknown until the supplier states it. Never guess it"))
        if not bad_time and len(kinds) <= 1:
            found.append(("PASS", "SC07", f"{time_field} read in every row, {len(rows)} row(s)"))
        if gap and times:
            hit = holes(times, gap)
            per_row(found, "WARN", "SC10", hit, "holes")
            if not hit:
                found.append(("PASS", "SC10", f"no span longer than {gap} minute(s) without a row"))
    groups = {}
    for n, r in rows:
        key = tuple(key_of(lookup(r, name)) for name in fields)
        g = groups.setdefault(key, {"count": 0, "lines": [], "first": None, "last": None})
        g["count"] += 1
        g["lines"].append(n)
        t = times.get(n)
        if t is not None:
            if g["first"] is None or t[1] < g["first"][1]:
                g["first"] = t
            if g["last"] is None or t[1] > g["last"][1]:
                g["last"] = t
    order = sorted(groups.items(), key=lambda kv: (kv[1]["count"], kv[1]["lines"][0]))
    all_t = list(times.values())
    first = min(all_t, key=lambda t: t[1])[2] if all_t else "-"
    last = max(all_t, key=lambda t: t[1])[2] if all_t else "-"
    complete = "no" if bad or bad_time or (time_field and len(kinds) > 1) else "yes"
    table = [f"STACK fields={','.join(fields)} time={time_field or '-'} where={where_text(where, ',')} "
             f"rows={len(rows)} groups={len(order)} "
             f"complete={complete} first={first} last={last} sha256={sha}",
             "count | first_seen | last_seen | " + " | ".join(fields) + " | lines"]
    shown = order if limit is None else order[:limit]
    for key, g in shown:
        lines = ", ".join(str(n) for n in g["lines"][:SHOW_LINES])
        if len(g["lines"]) > SHOW_LINES:
            lines += f" +{len(g['lines']) - SHOW_LINES} more"
        cells = [str(g["count"]), g["first"][2] if g["first"] else "-", g["last"][2] if g["last"] else "-"]
        table.append(" | ".join(cells + [show(k) for k in key] + [lines]))
    if limit is not None and len(order) > limit:
        table.append(f"groups not printed: {len(order) - limit}")
    return found, table, len(rows), len(order)


def run(opts):
    found, table, nrows, ngroups = analyse(opts["export"], opts["fields"], opts["time"], opts["format"], opts["limit"],
                                           opts["gap"], opts["where"])
    fails = sum(level == "FAIL" for level, _, _ in found)
    warns = sum(level == "WARN" for level, _, _ in found)
    for level, cid, detail in found:
        print(f"{level} {cid} {opts['export']}: {detail}")
    for line in table:
        print(line)
    print(f"stack_count: {nrows} row(s) counted, {ngroups} group(s), {fails} FAIL, {warns} WARN")
    return fails


def parse_args(args):
    """-> ("self-test" | "help", None), ("run", options), or None for a usage error (exit 2).
    Every option is read before the export is touched."""
    if args == ["--self-test"]:
        return ("self-test", None)
    if args in (["-h"], ["--help"]):
        return ("help", None)
    opts = {"export": None, "fields": [], "time": None, "format": None, "limit": None, "gap": None, "where": []}
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("--field", "--time", "--format", "--limit", "--gap", "--where"):
            if i + 1 >= len(args) or not args[i + 1] or args[i + 1].startswith("-"):
                return None
            v = args[i + 1]
            if a == "--field":
                if v in opts["fields"]:
                    return None
                opts["fields"].append(v)
            elif a == "--time":
                if opts["time"] is not None:
                    return None
                opts["time"] = v
            elif a == "--where":
                name, eq, value = v.partition("=")
                if not eq or not name or name in [n for n, _ in opts["where"]]:
                    return None
                opts["where"].append((name, value))
            elif a == "--format":
                if opts["format"] is not None or v not in ("csv", "jsonl"):
                    return None
                opts["format"] = v
            else:
                key = a[2:]
                if opts[key] is not None or not re.fullmatch(r"[1-9][0-9]{0,8}", v, re.A):
                    return None
                opts[key] = int(v)
            i += 2
            continue
        if a.startswith("-") or opts["export"] is not None:
            return None
        opts["export"] = a
        i += 1
    if opts["export"] is None or not opts["fields"] or (opts["gap"] is not None and opts["time"] is None):
        return None
    if opts["format"] is None:
        opts["format"] = FORMATS.get(Path(opts["export"]).suffix.lower())
        if opts["format"] is None:
            return None
    return ("run", opts)


def main(argv=None):
    args = sys.argv[1:] if argv is None else list(argv)
    parsed = parse_args(args)
    if parsed is None:
        print(USAGE + " (the format comes from .csv, .jsonl or .ndjson, or from --format)", file=sys.stderr)
        sys.exit(2)
    mode, opts = parsed
    if mode == "self-test":
        sys.exit(min(self_test(), 100))
    if mode == "help":
        print(__doc__)
        sys.exit(0)
    sys.exit(min(run(opts), 100))


# ---------------------------------------------------------------- self-test (written first)

FINDING = re.compile(r"^(PASS|WARN|FAIL) (SC[0-9]{2}) ")
TABLE_ROW = re.compile(r"^[0-9]+ \| ")


def _shape_ok(out):
    """Every printed line is a finding, the STACK line, the column header, a table row, the
    not-printed line or the summary, and the summary is the last line."""
    lines = out.rstrip("\n").split("\n")
    if not lines or not lines[-1].startswith("stack_count: "):
        return False
    return all(FINDING.match(ln) or ln.startswith("STACK ") or ln.startswith("count | ")
               or TABLE_ROW.match(ln) or ln.startswith("groups not printed: ") for ln in lines[:-1])


def _rows(out):
    return [ln for ln in out.split("\n") if TABLE_ROW.match(ln)]


def _ids(out, level):
    return {m.group(2) for m in (FINDING.match(ln) for ln in out.split("\n")) if m and m.group(1) == level}


def _fails(out):
    return sum(1 for ln in out.split("\n") if ln.startswith("FAIL SC"))


def _cli(argv):
    """Run main() as the command line would: -> (exit code, printed text)."""
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            main(argv)
        return 0, buf.getvalue()
    except SystemExit as e:
        return (e.code if isinstance(e.code, int) else 1), buf.getvalue()


def _cases():
    """-> list of (name, file name, content str or bytes, argv after the export, FAIL ids,
    WARN ids or None for any, probe(out) or None)."""
    H = "time,host,user,event\n"
    R = ["2026-12-07T14:03:22Z,ws-01,alice,logon\n",
         "2026-12-07T14:05:00Z,ws-01,alice,logon\n",
         "2026-12-07T14:06:10Z,ws-02,bob,logon\n",
         "2026-12-07T14:07:00Z,ws-01,svc-backup,logon\n",
         "2026-12-07T13:59:59Z,dc-01,svc-backup,ticket\n"]
    good = H + "".join(R)
    host_t = ["--field", "host", "--time", "time"]
    want_host = ['1 | 2026-12-07T14:06:10Z | 2026-12-07T14:06:10Z | "ws-02" | 4',
                 '1 | 2026-12-07T13:59:59Z | 2026-12-07T13:59:59Z | "dc-01" | 6',
                 '3 | 2026-12-07T14:03:22Z | 2026-12-07T14:07:00Z | "ws-01" | 2, 3, 5']
    sha = hashlib.sha256(good.encode("utf-8")).hexdigest()
    head_ok = "rows=5 groups=3 complete=yes first=2026-12-07T13:59:59Z last=2026-12-07T14:07:00Z"

    def rows_are(want):
        return lambda out: _rows(out) == want

    J = ['{"ts": "2026-12-07T08:03:22-06:00", "host": {"name": "ws-01"}, "process.name": "a.exe", "n": 1}\n',
         '{"ts": 1796652300, "host": {"name": "ws-01"}, "process.name": "b.exe", "n": "1"}\n',
         '{"ts": "1796652400123", "host": {"name": "ws-02"}, "process.name": "a.exe", "n": 1}\n']
    jgood = "".join(J)
    z, cyr_i = chr(0x200B), chr(0x0456)
    many = H + "".join(f"2026-12-07T14:0{i}:00Z,ws-09,u{i},logon\n" for i in range(7))
    bad15 = "".join("{bad\n" for _ in range(15)) + J[0]
    W = H + ("2026-12-07T14:00:00Z,ws-01,a,x\n2026-12-07T14:05:00Z,ws-01,a,x\n2026-12-07T14:20:00Z,ws-02,b,x\n"
             "2026-12-07T14:35:00Z,ws-02,b,x\n2026-12-07T14:50:00Z,ws-01,a,x\n")
    ev_t = ["--field", "event", "--time", "time"]
    return [
        # the good paths, and what the table must say
        ("csv-good", "a.csv", good, host_t, set(), set(),
         lambda out: _rows(out) == want_host and head_ok in out and f"sha256={sha}" in out
         and "STACK fields=host time=time " in out),
        ("csv-two-fields", "a.csv", good, ["--field", "host", "--field", "user", "--time", "time"], set(), set(),
         rows_are(['1 | 2026-12-07T14:06:10Z | 2026-12-07T14:06:10Z | "ws-02" | "bob" | 4',
                   '1 | 2026-12-07T14:07:00Z | 2026-12-07T14:07:00Z | "ws-01" | "svc-backup" | 5',
                   '1 | 2026-12-07T13:59:59Z | 2026-12-07T13:59:59Z | "dc-01" | "svc-backup" | 6',
                   '2 | 2026-12-07T14:03:22Z | 2026-12-07T14:05:00Z | "ws-01" | "alice" | 2, 3'])),
        ("csv-no-time", "a.csv", good, ["--field", "event"], set(), set(),
         lambda out: _rows(out) == ['1 | - | - | "ticket" | 6', '4 | - | - | "logon" | 2, 3, 4, 5']
         and "time=- " in out and "first=- last=-" in out),
        ("csv-lines-capped-at-five", "a.csv", many, ["--field", "host"], set(), set(),
         rows_are(['7 | - | - | "ws-09" | 2, 3, 4, 5, 6 +2 more'])),
        ("csv-crlf", "a.csv", good.replace("\n", "\r\n"), host_t, set(), set(), rows_are(want_host)),
        ("csv-mixed-line-endings", "a.csv", H.replace("\n", "\r\n") + "".join(R), host_t, set(), {"SC02"},
         rows_are(want_host)),
        ("csv-bom", "a.csv", chr(0xFEFF) + good, host_t, set(), set(), rows_are(want_host)),
        ("csv-format-option", "a.txt", good, host_t + ["--format", "csv"], set(), set(), rows_are(want_host)),
        ("csv-limit", "a.csv", good, host_t + ["--limit", "1"], set(), set(),
         lambda out: _rows(out) == want_host[:1] and "groups not printed: 2" in out),
        ("csv-blank-line-skipped", "a.csv", H + R[0] + R[1] + "\n" + R[2] + R[3] + R[4], host_t, set(), {"SC09"},
         rows_are(['1 | 2026-12-07T14:06:10Z | 2026-12-07T14:06:10Z | "ws-02" | 5',
                   '1 | 2026-12-07T13:59:59Z | 2026-12-07T13:59:59Z | "dc-01" | 7',
                   '3 | 2026-12-07T14:03:22Z | 2026-12-07T14:07:00Z | "ws-01" | 2, 3, 6'])),
        ("csv-empty-value-warns", "a.csv", good.replace("ws-02", ""), ["--field", "host"], set(), {"SC06"},
         lambda out: '1 | - | - | "" | 4' in _rows(out)),
        # a value may not forge a line: an embedded line break and a pipe stay inside one cell
        ("csv-quoted-newline-cannot-forge-a-line", "a.csv",
         'time,host,note\n2026-12-07T14:03:22Z,ws-01,"line one\nPASS SC05 forged"\n2026-12-07T14:04:00Z,ws-02,plain\n',
         ["--field", "note"], set(), set(),
         lambda out: _rows(out) == ['1 | - | - | "line one\\nPASS SC05 forged" | 2', '1 | - | - | "plain" | 4']
         and "PASS SC05 forged" not in [ln[:16] for ln in out.split("\n")]),
        ("csv-quoted-newline-keeps-line-numbers", "a.csv",
         'time,host,note\n2026-12-07T14:03:22Z,ws-01,"a\nb"\n2026-12-07T14:04:00Z,ws-02,c\n',
         ["--field", "host"], set(), set(), rows_are(['1 | - | - | "ws-01" | 2', '1 | - | - | "ws-02" | 4'])),
        ("csv-pipe-in-value", "a.csv", 'time,host\n2026-12-07T14:03:22Z,"a|b"\n', ["--field", "host"], set(), set(),
         rows_are(['1 | - | - | "a\\u007cb" | 2'])),
        ("csv-doubled-quote", "a.csv", 'time,host\n2026-12-07T14:03:22Z,"say ""hi"""\n', ["--field", "host"],
         set(), set(), rows_are(['1 | - | - | "say \\"hi\\"" | 2'])),
        # what the strict reader refuses
        ("lone-cr", "a.csv", good.replace("ws-02", "ws\r-02"), host_t, {"SC00"}, None, lambda out: "line 4" in out),
        ("zero-width-space", "a.csv", good.replace("ws-02", "ws" + z + "-02"), host_t, {"SC00"}, None,
         lambda out: _rows(out) == []),
        ("homoglyph", "a.csv", good.replace("alice", "al" + cyr_i + "ce"), host_t, {"SC00"}, None, None),
        ("nul-byte", "a.csv", good.replace("bob", "b\x00b"), host_t, {"SC00"}, None, None),
        ("not-utf8", "a.csv", good.encode("utf-8").replace(b"bob", b"b\xe9b"), host_t, {"SC00"}, None, None),
        ("missing-file", "nope.csv", None, host_t, {"SC00"}, None, None),
        ("empty", "a.csv", "", host_t, {"SC01"}, None, None),
        ("header-only", "a.csv", H, host_t, {"SC01"}, None, None),
        ("jsonl-blank-only", "a.jsonl", "\n\n  \n", ["--field", "host"], {"SC01"}, None, None),
        # malformed CSV rows are named by line and never counted in silence
        ("csv-short-row", "a.csv", good + "2026-12-07T14:08:00Z,ws-03,carol\n", host_t, {"SC03"}, None,
         lambda out: "line 7" in out and "complete=no" in out and "rows=5 " in out),
        ("csv-unterminated-quote", "a.csv", good + '2026-12-07T14:08:00Z,ws-03,"carol,logon\n', host_t, {"SC03"},
         None, lambda out: "line 7" in out),
        ("csv-quote-inside-field", "a.csv", good.replace("ws-02", 'ws-0"2'), host_t, {"SC03"}, None,
         lambda out: "line 4" in out),
        ("csv-text-after-quote", "a.csv", good.replace("ws-02", '"ws-02"x'), host_t, {"SC03"}, None, None),
        ("csv-duplicate-header", "a.csv", "time,host,host\n2026-12-07T14:03:22Z,a,b\n", ["--field", "host"],
         {"SC04"}, None, lambda out: _rows(out) == []),
        ("csv-field-absent", "a.csv", good, ["--field", "hostname"], {"SC05"}, None, lambda out: _rows(out) == []),
        ("csv-time-field-absent", "a.csv", good, ["--field", "host", "--time", "when"], {"SC05"}, None, None),
        # JSONL
        ("jsonl-good", "a.jsonl", jgood, ["--field", "host.name", "--time", "ts"], set(), set(),
         rows_are(['1 | 2026-12-07T14:06:40.123Z | 2026-12-07T14:06:40.123Z | "ws-02" | 3',
                   '2 | 2026-12-07T14:03:22Z | 2026-12-07T14:05:00Z | "ws-01" | 1, 2'])),
        ("jsonl-flat-dotted-key", "a.jsonl", jgood, ["--field", "process.name"], set(), set(),
         rows_are(['1 | - | - | "b.exe" | 2', '2 | - | - | "a.exe" | 1, 3'])),
        ("jsonl-types-stay-apart", "a.ndjson", jgood, ["--field", "n"], set(), set(),
         rows_are(['1 | - | - | "1" | 2', '2 | - | - | 1 | 1, 3'])),
        ("jsonl-list-value", "a.jsonl", '{"tags": ["a", "b|c"]}\n{"tags": {"z": 1, "a": null}}\n',
         ["--field", "tags"], set(), set(),
         rows_are(['1 | - | - | ["a","b\\u007cc"] | 1', '1 | - | - | {"a":null,"z":1} | 2'])),
        ("jsonl-absent-in-some", "a.jsonl", jgood + '{"ts": "2026-12-07T14:09:00Z"}\n', ["--field", "host.name"],
         set(), {"SC06"}, lambda out: '1 | - | - | (absent) | 4' in _rows(out)),
        ("jsonl-crlf", "a.jsonl", jgood.replace("\n", "\r\n"), ["--field", "host.name"], set(), set(),
         rows_are(['1 | - | - | "ws-02" | 3', '2 | - | - | "ws-01" | 1, 2'])),
        ("jsonl-field-absent", "a.jsonl", jgood, ["--field", "user"], {"SC05"}, None, None),
        ("jsonl-nested-through-scalar", "a.jsonl", '{"host": "ws-01"}\n', ["--field", "host.name"], {"SC05"}, None, None),
        ("jsonl-not-json", "a.jsonl", jgood + "{not json}\n", ["--field", "host.name"], {"SC03"}, None,
         lambda out: "line 4" in out and "complete=no" in out),
        ("jsonl-array-line", "a.jsonl", jgood + "[1, 2]\n", ["--field", "host.name"], {"SC03"}, None, None),
        ("jsonl-string-line", "a.jsonl", jgood + '"just text"\n', ["--field", "host.name"], {"SC03"}, None, None),
        ("jsonl-duplicate-key", "a.jsonl", jgood + '{"host": {"name": "a"}, "host": {"name": "b"}}\n',
         ["--field", "host.name"], {"SC03"}, None, None),
        ("jsonl-nested-duplicate-key", "a.jsonl", jgood + '{"host": {"name": "a", "name": "b"}}\n',
         ["--field", "host.name"], {"SC03"}, None, None),
        ("jsonl-nan", "a.jsonl", jgood + '{"host": {"name": "a"}, "v": NaN}\n', ["--field", "host.name"], {"SC03"},
         None, None),
        ("jsonl-escaped-zero-width", "a.jsonl", jgood + '{"host": {"name": "ws\\u200b-01"}}\n',
         ["--field", "host.name"], {"SC03"}, None, lambda out: "line 4" in out),
        ("jsonl-escaped-homoglyph", "a.jsonl", jgood + '{"host": {"name": "ex\\u0430mple"}}\n',
         ["--field", "host.name"], {"SC03"}, None, None),
        ("jsonl-escaped-hidden-in-key", "a.jsonl", jgood + '{"ho\\u200bst": {"name": "a"}}\n',
         ["--field", "host.name"], {"SC03"}, None, None),
        ("jsonl-escaped-line-separator", "a.jsonl", jgood + '{"host": {"name": "a\\u2028b"}}\n',
         ["--field", "host.name"], {"SC03"}, None, None),
        ("jsonl-all-rows-bad", "a.jsonl", "{bad\n{bad\n", ["--field", "host"], {"SC03"}, None,
         lambda out: _rows(out) == [] and "STACK" not in out),
        ("jsonl-many-bad-rows", "a.jsonl", bad15, ["--field", "host.name"], {"SC03"}, None,
         lambda out: _fails(out) == 11 and "11-15" in out),
        # times
        ("time-unparseable", "a.csv", good.replace("2026-12-07T14:06:10Z", "yesterday"), host_t, {"SC07"}, None,
         lambda out: "line 4" in out and "complete=no" in out),
        ("time-empty", "a.csv", good.replace("2026-12-07T14:06:10Z", ""), host_t, {"SC07"}, None, None),
        ("time-impossible-date", "a.csv", good.replace("2026-12-07T14:06:10Z", "2026-02-30T14:06:10Z"), host_t,
         {"SC07"}, None, None),
        ("time-fraction-too-long", "a.csv", good.replace("14:06:10Z", "14:06:10.1234567890Z"), host_t, {"SC07"},
         None, None),
        ("time-fullwidth-digits", "a.csv",
         good.replace("2026-12-07T14:06:10Z", "".join(chr(0xFF10 + int(c)) for c in "2026") + "-12-07T14:06:10Z"),
         host_t, {"SC07"}, None, None),
        ("time-zone-less", "a.csv", good.replace("Z,", ","), host_t, set(), {"SC08"},
         lambda out: '3 | 2026-12-07T14:03:22 | 2026-12-07T14:07:00 | "ws-01" | 2, 3, 5' in _rows(out)),
        ("time-space-separator", "a.csv", good.replace("Z,", ",").replace("T", " "), host_t, set(), {"SC08"},
         lambda out: '1 | 2026-12-07T13:59:59 | 2026-12-07T13:59:59 | "dc-01" | 6' in _rows(out)),
        ("time-mixed-zoned-and-zone-less", "a.csv", good.replace("14:06:10Z", "14:06:10"), host_t, {"SC07"}, None,
         lambda out: "complete=no" in out),
        ("time-offsets", "a.csv", good.replace("2026-12-07T14:03:22Z", "2026-12-07T15:03:22+0100")
         .replace("2026-12-07T14:05:00Z", "2026-12-07T08:05:00-06:00"), host_t, set(), set(), rows_are(want_host)),
        ("time-fractions-same-second", "a.csv",
         H + "2026-12-07T14:03:22.900Z,ws-01,a,x\n2026-12-07T14:03:22.25Z,ws-01,b,x\n", host_t, set(), set(),
         rows_are(['2 | 2026-12-07T14:03:22.25Z | 2026-12-07T14:03:22.900Z | "ws-01" | 2, 3'])),
        ("time-unix-seconds-fraction", "a.jsonl", '{"ts": "1796652202.5", "h": "x"}\n', ["--field", "h", "--time", "ts"],
         set(), set(), rows_are(['1 | 2026-12-07T14:03:22.5Z | 2026-12-07T14:03:22.5Z | "x" | 1'])),
        ("time-json-bool", "a.jsonl", '{"ts": true, "h": "x"}\n', ["--field", "h", "--time", "ts"], {"SC07"}, None, None),
        # holes in time: reported, never filled
        ("time-gap-reported", "a.csv", H + "2026-12-07T14:00:00Z,ws-01,a,x\n2026-12-07T14:05:00Z,ws-01,a,x\n"
         "2026-12-07T14:45:00Z,ws-01,a,x\n2026-12-07T14:50:00Z,ws-02,a,x\n", host_t + ["--gap", "30"], set(), {"SC10"},
         lambda out: "from 2026-12-07T14:05:00Z (line 3) to 2026-12-07T14:45:00Z (line 4)" in out
         and "40 minute" in out),
        ("time-gap-unsorted-rows", "a.csv", H + "2026-12-07T14:45:00Z,ws-01,a,x\n2026-12-07T14:00:00Z,ws-01,a,x\n",
         host_t + ["--gap", "30"], set(), {"SC10"},
         lambda out: "from 2026-12-07T14:00:00Z (line 3) to 2026-12-07T14:45:00Z (line 2)" in out),
        ("time-gap-exactly-the-limit-is-not-a-hole", "a.csv",
         H + "2026-12-07T14:00:00Z,ws-01,a,x\n2026-12-07T14:30:00Z,ws-01,a,x\n", host_t + ["--gap", "30"], set(),
         set(), lambda out: "PASS SC10" in out),
        ("time-gap-none", "a.csv", good, host_t + ["--gap", "30"], set(), set(), lambda out: "PASS SC10" in out),
        ("time-gap-zone-less", "a.csv", H + "2026-12-07 14:00:00,ws-01,a,x\n2026-12-07 15:00:00,ws-01,a,x\n",
         host_t + ["--gap", "30"], set(), {"SC08", "SC10"},
         lambda out: "from 2026-12-07T14:00:00 (line 2) to 2026-12-07T15:00:00 (line 3)" in out),
        ("time-gap-not-read-when-zones-mix", "a.csv", good.replace("14:06:10Z", "14:06:10"),
         host_t + ["--gap", "1"], {"SC07"}, None, lambda out: "SC10" not in out),
        ("time-absent-in-a-row", "a.jsonl", jgood + '{"host": {"name": "ws-03"}}\n', ["--field", "host.name", "--time", "ts"],
         {"SC07"}, None, lambda out: "line 4" in out),
        # --where keeps only the rows that match, so one host's holes and one indicator's pivots show
        ("where-absent-prints-dash", "a.csv", good, host_t, set(), set(),
         lambda out: "time=time where=- rows=5 " in out and "SC11" not in out),
        ("where-whole-export-has-no-hole", "a.csv", W, host_t + ["--gap", "30"], set(), set(),
         lambda out: "PASS SC10" in out),
        ("where-host-hole", "a.csv", W, ev_t + ["--where", "host=ws-01", "--gap", "30"], set(), {"SC10"},
         lambda out: "from 2026-12-07T14:05:00Z (line 3) to 2026-12-07T14:50:00Z (line 6)" in out
         and "45 minute" in out and 'where=host="ws-01" rows=3 ' in out and "PASS SC11" in out
         and _rows(out) == ['3 | 2026-12-07T14:00:00Z | 2026-12-07T14:50:00Z | "x" | 2, 3, 6']
         and "stack_count: 3 row(s) counted" in out),
        ("where-no-row-matches", "a.csv", W, ev_t + ["--where", "host=ws-09"], {"SC11"}, None,
         lambda out: _rows(out) == [] and "STACK" not in out and "stack_count: 0 row(s)" in out),
        ("where-field-absent", "a.csv", W, ev_t + ["--where", "hostname=ws-01"], {"SC05"}, None,
         lambda out: _rows(out) == [] and "hostname" in out),
        ("where-two-filters-and", "a.csv", W, ["--field", "event", "--where", "host=ws-02", "--where", "user=b"],
         set(), set(), rows_are(['2 | - | - | "x" | 4, 5'])),
        ("where-two-filters-none", "a.csv", W, ["--field", "event", "--where", "host=ws-02", "--where", "user=a"],
         {"SC11"}, None, None),
        ("where-thin-field-outside-match-is-quiet", "a.csv", W.replace(",ws-02,b,", ",ws-02,,"),
         ["--field", "user", "--where", "host=ws-01"], set(), set(), rows_are(['3 | - | - | "a" | 2, 3, 6'])),
        ("where-empty-value-matches-empty", "a.csv", W.replace("14:20:00Z,ws-02,b,", "14:20:00Z,ws-02,,"),
         ["--field", "host", "--where", "user="], set(), set(), rows_are(['1 | - | - | "ws-02" | 4'])),
        ("where-bad-time-outside-match-is-quiet", "a.csv", good.replace("2026-12-07T14:06:10Z", "yesterday"),
         ["--field", "user", "--time", "time", "--where", "host=ws-01"], set(), set(),
         lambda out: "complete=yes" in out and len(_rows(out)) == 2),
        ("where-jsonl-dotted", "a.jsonl", jgood, ["--field", "process.name", "--where", "host.name=ws-02"], set(), set(),
         rows_are(['1 | - | - | "a.exe" | 3'])),
        ("where-jsonl-text-of-a-number", "a.jsonl", jgood, ["--field", "process.name", "--where", "n=1"], set(), set(),
         rows_are(['1 | - | - | "b.exe" | 2', '2 | - | - | "a.exe" | 1, 3'])),
        ("where-value-holds-equals", "a.csv", "time,host,note\n2026-12-07T14:00:00Z,ws-01,a=b\n"
         "2026-12-07T14:01:00Z,ws-02,c\n", ["--field", "host", "--where", "note=a=b"], set(), set(),
         rows_are(['1 | - | - | "ws-01" | 2'])),
    ]


def self_test():
    global MAX_BYTES
    tmp = Path(tempfile.mkdtemp(prefix="stack-count-selftest-"))
    wrong = total = 0

    def report(ok, name, detail):
        nonlocal wrong, total
        total += 1
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test {name}: {detail}")

    try:
        for name, fname, content, tail, want_fail, want_warn, probe in _cases():
            f = tmp / name / fname
            f.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(content, bytes):
                f.write_bytes(content)
            elif content is not None:
                f.write_bytes(content.encode("utf-8"))
            code, out = _cli([str(f)] + tail)
            got_fail, got_warn = _ids(out, "FAIL"), _ids(out, "WARN")
            ok = (got_fail == want_fail and (want_warn is None or got_warn == want_warn)
                  and code == min(_fails(out), 100) and _shape_ok(out) and (probe is None or bool(probe(out))))
            report(ok, name, f"expected FAIL {sorted(want_fail)}, WARN {'any' if want_warn is None else sorted(want_warn)};"
                   f" got FAIL {sorted(got_fail)}, WARN {sorted(got_warn)}, exit {code}")
        # a folder, a link and an export over the size cap are refused before anything is counted
        (tmp / "dir.csv").mkdir()
        code, out = _cli([str(tmp / "dir.csv"), "--field", "host"])
        report(_ids(out, "FAIL") == {"SC00"} and code == 1, "folder-is-not-an-export", f"exit {code}")
        good = tmp / "csv-good" / "a.csv"
        link = tmp / "link.csv"
        try:
            os.symlink(good, link)
            code, out = _cli([str(link), "--field", "host"])
            report(_ids(out, "FAIL") == {"SC00"} and code == 1, "link-is-not-an-export", f"exit {code}")
        except OSError:
            print("PASS self-test link-is-not-an-export: skipped, this system cannot make a link")
        saved, MAX_BYTES = MAX_BYTES, 16
        try:
            code, out = _cli([str(good), "--field", "host"])
        finally:
            MAX_BYTES = saved
        report(_ids(out, "FAIL") == {"SC00"} and code == 1 and "size cap" in out, "over-the-size-cap",
               f"exit {code}, FAIL {sorted(_ids(out, 'FAIL'))}")
        # usage errors exit 2 and read nothing
        e = str(good)
        for name, argv in (("no-arguments", []),
                           ("unknown-option", ["--bogus"]),
                           ("no-field", [e]),
                           ("field-without-value", [e, "--field"]),
                           ("field-value-is-an-option", [e, "--field", "--time"]),
                           ("empty-field-name", [e, "--field", ""]),
                           ("self-test-beside-a-file", ["--self-test", e]),
                           ("self-test-after-options", [e, "--field", "host", "--self-test"]),
                           ("help-beside-a-file", ["-h", e]),
                           ("two-exports", [e, e, "--field", "host"]),
                           ("time-twice", [e, "--field", "host", "--time", "a", "--time", "b"]),
                           ("field-twice", [e, "--field", "host", "--field", "host"]),
                           ("limit-zero", [e, "--field", "host", "--limit", "0"]),
                           ("limit-not-a-number", [e, "--field", "host", "--limit", "x"]),
                           ("format-unknown-from-name", [str(tmp / "nothing.txt"), "--field", "host"]),
                           ("format-not-supported", [e, "--field", "host", "--format", "xml"]),
                           ("equals-form-is-unknown", [e, "--field=host"]),
                           ("gap-without-time", [e, "--field", "host", "--gap", "30"]),
                           ("gap-zero", [e, "--field", "host", "--time", "time", "--gap", "0"]),
                           ("gap-not-a-number", [e, "--field", "host", "--time", "time", "--gap", "x"]),
                           ("gap-twice", [e, "--field", "host", "--time", "time", "--gap", "5", "--gap", "6"]),
                           ("where-without-value", [e, "--field", "host", "--where"]),
                           ("where-without-equals", [e, "--field", "host", "--where", "host"]),
                           ("where-empty-name", [e, "--field", "host", "--where", "=ws-01"]),
                           ("where-name-twice", [e, "--field", "host", "--where", "host=a", "--where", "host=b"])):
            code, out = _cli(argv)
            ok = code == 2 and not any(FINDING.match(ln) for ln in out.split("\n")) and "STACK" not in out
            report(ok, f"argv {name}", f"exit {code}, nothing read")
        code, out = _cli(["--help"])
        report(code == 0 and "SC07" in out, "argv help-alone", f"exit {code}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"self-test: {total} cases, {wrong} wrong")
    return wrong


if __name__ == "__main__":
    main()
