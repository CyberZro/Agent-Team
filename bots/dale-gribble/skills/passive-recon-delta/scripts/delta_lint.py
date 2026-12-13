#!/usr/bin/env python3
"""Lint the layout of a passive recon delta. PROPOSED pack lint, layout only.

    python3 -I -B scripts/delta_lint.py DELTA.md [DELTA.md ...]
    python3 -I -B scripts/delta_lint.py --self-test

This is NOT the live check. On the box the live script
{WS}/skills/passive-recon-delta/scripts/verify-delta.sh (pinned in _meta/live-pins.json) stays
authoritative: it re-hashes evidence and checks the baseline and the watcher log. This lint
reads one delta file and checks that the pieces the brief records for a delta are present.

The file is read with the pack's shared strict reader (the packtext block below, a byte-for-byte
copy of _tools/packtext.py). HTML comments are blanked before the body is read, so text a reader
cannot see never counts toward a pass. A body line reads as `key: value` whatever its markdown
form: a list marker -, *, +, 1. or 1), a blockquote, a bold or capitalised key all read the same.

Checks (FAIL unless marked WARN):
  D00 the file can be opened
  D01 the file reads as plain text and its front matter parses. Strict UTF-8 (one leading byte
      order mark is dropped, CRLF reads as LF); no hidden or line-breaking character (zero-width,
      bidi, U+2028, U+0085, a vertical tab, a control); no word that mixes Latin letters with
      another script or with non-ASCII digits. The front matter opens with `---` on line 1 and
      holds `key: value` lines only; an indented line continues the value above it, as YAML
      folds it; a duplicate key (also one that differs only in case), `key : value` and a quoted
      key are errors. Names the line.
  D02 id is REC-YYYY-MM-DD-<slug>, ASCII digits, and the date is a real calendar date
  D03 scope_ref is filled, in the front matter or on a visible body line (WARN if it is not a
      SCOPE-YYYY-MM-DD-slug id with a real date)
  D04 New, Changed and Removed sections exist as level 2 to 4 headings outside code fences and
      HTML comments (WARN for a no-change report without them)
  D05 none of those sections is empty (write `none`). A section with no letter or digit a reader
      can see is empty: text inside an HTML comment and hidden characters do not count
  D06 a Handoff section has a visible line for Bill and a line for Cotton
  D07 signoff, exactly the artifact_lint A08 rule: `pending Hank Hood` (or `pending Hood
      countersign`) PASS; `countersigned by Hank Hood, tNNu` (tNNu stands for his real message id;
      also `signed by` / `approved by` Hood) WARN, because an id in a file is a claim a person checks in chat; anything else FAIL,
      including a value that merely contains a t-form id or the word "pending" somewhere
  D08 at least one sha256 (64 hex) is cited outside HTML comments
  D09 timestamp is ASCII ISO 8601, parses, has a whole-minute offset of at most 14:00 (as artifact_lint
      A05), stays inside the years 1 to 9999, and is not in the future (WARN if it has no offset)
  D10 WARN: template placeholders are still in the file
  D11 WARN: one of the twelve front-matter fields is missing

Standard library only. Read-only: it writes only inside a temporary directory during
--self-test. No network, no subprocess. One line per finding:
`PASS|WARN|FAIL <check-id> <file>: <detail>`. Exit code = FAIL count, capped at 100.
An unknown option exits 2.
"""
import re
import shutil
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

TWELVE = ["id", "title", "version", "status", "timestamp", "author_bot", "source", "evidence",
          "confidence", "classification", "supersedes", "signoff"]
# Dates are read by pt_date (ASCII, a real calendar date); the patterns only cut out the date.
REC_ID = re.compile(r"^REC-([0-9]{4}-[0-9]{2}-[0-9]{2})-[a-z0-9]+(?:-[a-z0-9]+)*$", re.A)
SCOPE_ID = re.compile(r"^SCOPE-([0-9]{4}-[0-9]{2}-[0-9]{2})-[a-z0-9]+(?:-[a-z0-9]+)*$", re.A)
HEX64 = re.compile(r"(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])")
HEADING = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*$")
CLOSING_HASHES = re.compile(r"(?:^|[ \t]+)#+$")
FENCE_OPEN = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
FENCE_CLOSE = re.compile(r"^ {0,3}(`{3,}|~{3,})[ \t]*$")
# A <placeholder>, but not the <!-- that opens an HTML comment.
PLACEHOLDER = re.compile(r"<(?!!--)[^<>\n]{1,80}>")
NO_CHANGE = re.compile(r"\bno[- ]change\b", re.I | re.A)
# Signoff patterns and Hood ids are the packtext block's: PT_PENDING, PT_HOOD_SIGNED, PT_HOOD_ID.


def clean(v):
    """A body value without one pair of matching quotes or backticks around it."""
    v = (v or "").strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'`":
        v = v[1:-1]
    return v.strip()


def has_visible(text):
    """True when a reader would see a letter or digit in `text`; hidden characters do not count."""
    return any(ch.isalnum() and not pt_is_hidden(ch) for ch in text or "")


def fence_flags(lines):
    """-> one bool per line: True for a line that opens, sits inside or closes a code fence.
    As in CommonMark: an opener is three or more backticks or tildes indented at most three
    spaces; the closer is the same character, at least as many, indented at most three spaces and
    alone on its line. An unclosed fence runs to the end of the file."""
    flags, fence = [], None
    for line in lines:
        if fence is None:
            m = FENCE_OPEN.match(line)
            if m and not (m.group(1)[0] == "`" and "`" in m.group(2)):
                fence = m.group(1)
                flags.append(True)
            else:
                flags.append(False)
        else:
            m = FENCE_CLOSE.match(line)
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
            flags.append(True)
    return flags


def heading_of(line):
    """-> (level, text) for an ATX heading line, else None. Closing #s are dropped."""
    m = HEADING.match(line)
    if not m:
        return None
    return len(m.group(1)), CLOSING_HASHES.sub("", (m.group(2) or "").strip()).strip()


def sections(lines):
    """-> {lower-cased heading: text under it} for level 2 to 4 headings outside code fences.
    `lines` is the body with HTML comments already blanked. Emphasis around a heading is dropped."""
    out, cur = {}, None
    for line, fenced in zip(lines, fence_flags(lines)):
        if fenced:
            continue
        h = heading_of(line)
        if h:
            cur = h[1].strip("*_` \t").lower() if 2 <= h[0] <= 4 else None
            if cur is not None:
                out.setdefault(cur, [])
        elif cur is not None:
            out[cur].append(line)
    return {k: "\n".join(v) for k, v in out.items()}


def has_line_for(name, text):
    """True when `text` holds a visible `Name: ...` line in any markdown form."""
    for line in text.split("\n"):
        kv = pt_md_kv(line)
        if kv and kv[0] == name.lower():
            return True
    return re.search(rf"(?<![A-Za-z0-9_]){name}[*_`]*[ \t]*:", text, re.A) is not None


def offset_ok(offset):
    """True when a UTC offset is whole minutes and at most 14:00 either way, as artifact_lint A05 requires."""
    if offset is None:
        return False
    size = abs(offset)
    return size.microseconds == 0 and size.seconds % 60 == 0 and size <= timedelta(hours=14)


def check_signoff(value):
    """-> (level, detail) for D07: the artifact_lint A08 rule, unchanged."""
    s = (value or "").strip()
    if PT_PENDING.match(s):
        return "PASS", "signoff is pending Hood"
    m = PT_HOOD_SIGNED.match(s)
    if m:
        return "WARN", (f"signoff is the one signed shape and cites {m.group(1)}. An id in a file is a claim: "
                        "a person must read that message in chat.")
    cited = PT_HOOD_ID.search(s)
    return "FAIL", ("a new delta carries exactly `signoff: pending Hank Hood` (or `pending Hood countersign`), the "
                    "artifact_lint A08 rule. The only other value accepted, and only as a WARN, is "
                    "`countersigned by Hank Hood, tNNu` (tNNu stands for his real message id)"
                    + (f"; {cited.group(0)} written in other words does not count" if cited else "")
                    + ". Record Hank's gate V1 in the Handoff section, not in signoff.")


def findings(path, now=None):
    """-> list of (level, check_id, detail) for one delta file."""
    path = Path(path)
    try:
        with path.open("rb"):
            pass
    except OSError as e:
        return [("FAIL", "D00", f"cannot read: {e.strerror or e.__class__.__name__}")]
    text, err = pt_read(path)
    if err is not None:
        return [("FAIL", "D01", f"the file is not plain readable text: {err}")]
    fm, body_start, err = pt_front_matter(text)
    if fm is None:
        return [("FAIL", "D01", err)]
    out = [("PASS", "D01", "the file reads as strict UTF-8 and the front matter parses")]

    lines = text.split("\n")
    body = pt_strip_comments("\n".join(lines[body_start:])).split("\n")
    fenced = fence_flags(body)
    visible = [ln for ln, f in zip(body, fenced) if not f]
    body_kv = [kv for kv in (pt_md_kv(ln) for ln in visible) if kv]

    rid = fm.get("id", "")
    m = REC_ID.match(rid)
    if not m:
        out.append(("FAIL", "D02", f"id `{rid}` is not REC-YYYY-MM-DD-<slug> with ASCII digits"))
    elif pt_date(m.group(1)) is None:
        out.append(("FAIL", "D02", f"id `{rid}`: its date {m.group(1)} is not a real date"))
    else:
        out.append(("PASS", "D02", f"id {rid}"))

    ref = clean(fm.get("scope_ref") or next((v for k, v in body_kv if k == "scope_ref"), ""))
    if not ref or "<" in ref:
        out.append(("FAIL", "D03", "scope_ref is missing or not filled (text in an HTML comment does not count)"))
    else:
        m = SCOPE_ID.match(ref)
        if not m or pt_date(m.group(1)) is None:
            out.append(("WARN", "D03", f"scope_ref `{ref}` is not a SCOPE-YYYY-MM-DD-slug id with a real date"))
        else:
            out.append(("PASS", "D03", f"scope_ref {ref}"))

    sec = sections(body)
    three = {}
    for word in ("new", "changed", "removed"):
        three[word] = next((v for k, v in sec.items() if re.match(rf"{word}\b", k)), None)
    missing = [w.capitalize() for w, v in three.items() if v is None]
    if not missing:
        out.append(("PASS", "D04", "New, Changed and Removed sections found"))
        empty = [w.capitalize() for w, v in three.items() if not has_visible(v)]
        out.append(("FAIL", "D05", f"empty section(s): {', '.join(empty)}. Write `none` where a reader can see it.")
                   if empty else ("PASS", "D05", "no section is empty"))
    elif NO_CHANGE.search("\n".join(visible)):
        out.append(("WARN", "D04", f"no-change report without section(s) {', '.join(missing)}: "
                                   "the template keeps all three and writes `none`"))
    else:
        out.append(("FAIL", "D04", f"missing section(s): {', '.join(missing)} (headings in an HTML comment or a "
                                   "code block do not count)"))

    hand = next((v for k, v in sec.items() if k.startswith("handoff")), None)
    if hand is None:
        out.append(("FAIL", "D06", "no Handoff section"))
    else:
        lacking = [n for n in ("Bill", "Cotton") if not has_line_for(n, hand)]
        out.append(("FAIL", "D06", f"Handoff section has no visible line for: {', '.join(lacking)}") if lacking
                   else ("PASS", "D06", "Handoff has a line for Bill and for Cotton"))

    if "signoff" not in fm:
        out.append(("FAIL", "D07", "signoff is missing"))
    else:
        level, detail = check_signoff(fm["signoff"])
        out.append((level, "D07", detail))

    n = len(HEX64.findall("\n".join(lines[:body_start]) + "\n" + "\n".join(body)))
    out.append(("PASS", "D08", f"{n} sha256 value(s) cited") if n
               else ("FAIL", "D08", "no sha256 (64 hex) cited outside HTML comments: evidence is cited by path plus "
                                    "sha256"))

    ts = fm.get("timestamp", "")
    stamp = None
    if ts and ts.isascii():
        try:
            stamp = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except ValueError:
            stamp = None
    if not ts:
        out.append(("FAIL", "D09", "timestamp is missing"))
    elif stamp is None:
        out.append(("FAIL", "D09", f"timestamp `{ts}` is not ISO 8601 with ASCII digits"))
    elif stamp.tzinfo is None:
        out.append(("WARN", "D09", "timestamp has no UTC offset, so it cannot be compared with the clock"))
    elif not offset_ok(stamp.utcoffset()):
        out.append(("FAIL", "D09", f"timestamp `{ts}`: the UTC offset must be whole minutes and at most 14:00, "
                                   "as in artifact_lint A05"))
    else:
        try:
            for hours in (0, -6, -5):  # the years 1 to 9999 must hold in UTC and in Central Time (A05)
                stamp.astimezone(timezone(timedelta(hours=hours)))
            future = stamp > (now or datetime.now(timezone.utc)) + timedelta(minutes=2)
        except (OverflowError, ValueError):
            future = None
        if future is None:
            out.append(("FAIL", "D09", f"timestamp {ts} is out of range"))
        elif future:
            out.append(("FAIL", "D09", f"timestamp {ts} is in the future: take it from `date` at write time"))
        else:
            out.append(("PASS", "D09", "timestamp is not in the future"))

    left = PLACEHOLDER.findall(text)
    if left:
        out.append(("WARN", "D10", f"{len(left)} template placeholder(s) left, first: {left[0]}"))
    absent = [k for k in TWELVE if not fm.get(k)]
    if absent:
        out.append(("WARN", "D11", f"front-matter field(s) missing or empty: {', '.join(absent)}"))
    return out


def run(paths):
    fails = 0
    for p in paths:
        try:
            res = findings(p)
        except Exception as e:  # an error nobody foresaw FAILs this file, and the run goes on
            res = [("FAIL", "D00", f"lint error {e.__class__.__name__}: the file was not checked")]
        for level, cid, detail in res:
            print(f"{level} {cid} {p}: {detail}")
            fails += level == "FAIL"
    print(f"{len(paths)} file(s) checked, {fails} FAIL")
    return fails


FIXTURE_HASH = "ab" * 32
GOOD = f"""---
id: REC-2020-01-02-example-com-delta
title: "Passive attack-surface delta: example-com, 2020-01-02"
version: "1"
status: draft
timestamp: "2020-01-02T20:14:07-06:00"
author_bot: Dale Gribble
source: "crt.sh JSON; DNS-over-HTTPS; public RDAP"
evidence: "evidence/2020-01-02-example-com/ SHA256SUMS sha256 {FIXTURE_HASH}"
confidence: high
classification: fixture
supersedes: null
signoff: pending Hank Hood
scope_ref: SCOPE-2020-01-01-test-example-com
---

# Passive attack-surface delta: example-com, 2020-01-02

Result: changes found

## New

- one certificate for www.example.com | evidence: crt.json sha256 {FIXTURE_HASH} | confidence: high

## Changed

none

## Removed

none

## Handoff

- Bill: none
- Cotton: none
- Hank: gate V1 requested.
"""
SIGN = "signoff: pending Hank Hood\n"
GOOD_ID = "REC-2020-01-02-example-com-delta"
SCOPE = "scope_ref: SCOPE-2020-01-01-test-example-com\n"


def self_test():
    tmp = Path(tempfile.mkdtemp(prefix="delta-lint-selftest-"))
    three = "## New\n\n- one certificate for www.example.com | evidence: crt.json sha256 " + FIXTURE_HASH + \
            " | confidence: high\n\n## Changed\n\nnone\n\n## Removed\n\nnone\n\n"
    cases = [
        ("good.md", GOOD, set()),
        ("no-front-matter.md", GOOD.split("---\n", 2)[2], {"D01"}),
        ("bad-id.md", GOOD.replace("id: REC-2020-01-02-example-com-delta", "id: delta-2020-01-02"), {"D02"}),
        ("no-scope-ref.md", GOOD.replace("scope_ref: SCOPE-2020-01-01-test-example-com\n", ""), {"D03"}),
        ("no-removed.md", GOOD.replace("## Removed\n\nnone\n\n", ""), {"D04"}),
        ("no-change-no-sections.md", GOOD.replace("Result: changes found", "Result: no-change").replace(three, ""), set()),
        ("empty-changed.md", GOOD.replace("## Changed\n\nnone\n", "## Changed\n"), {"D05"}),
        ("no-handoff.md", GOOD.split("## Handoff")[0], {"D06"}),
        ("handoff-no-cotton.md", GOOD.replace("- Cotton: none\n", ""), {"D06"}),
        ("no-signoff.md", re.sub(r"signoff: .*\n", "", GOOD), {"D07"}),
        ("signoff-per-gate-form.md", GOOD.replace("signoff: pending Hank Hood",
         'signoff: "pending Hank Hill (gate V1) and Hank Hood; hash and index pending"'), {"D07"}),
        ("signoff-no-longer-pending.md", GOOD.replace("signoff: pending Hank Hood",
         'signoff: "no longer pending: Hood signed off"'), {"D07"}),
        ("signoff-claims-approval.md", GOOD.replace("signoff: pending Hank Hood",
         "signoff: approved by Hank Hill"), {"D07"}),
        ("signoff-quoted-canonical.md", GOOD.replace("signoff: pending Hank Hood",
         'signoff: "pending Hank Hood"'), set()),
        ("signoff-countersign.md", GOOD.replace("signoff: pending Hank Hood",
         "signoff: pending Hood countersign"), set()),
        ("signoff-cites-hood-id.md", GOOD.replace("signoff: pending Hank Hood",
         'signoff: "Hank Hill, on Hood t99u"'), {"D07"}),
        ("signoff-cites-reminder-id.md", GOOD.replace("signoff: pending Hank Hood",
         'signoff: "Hank Hill, on Hood pt99u"'), {"D07"}),
        ("no-hash.md", GOOD.replace(FIXTURE_HASH, "abc123"), {"D08"}),
        ("future.md", GOOD.replace("2020-01-02T20:14:07-06:00", "2999-01-02T20:14:07-06:00"), {"D09"}),
        ("bad-timestamp.md", GOOD.replace("2020-01-02T20:14:07-06:00", "yesterday evening"), {"D09"}),
        # 2026-12-10, lead: D09 offset range kept in step with artifact_lint A05 (F14).
        ("D09-offset-plus-23-59.md", GOOD.replace("2020-01-02T20:14:07-06:00", "2020-01-02T20:14:07+23:59"), {"D09"}),
        ("D09-offset-minus-14-01.md", GOOD.replace("2020-01-02T20:14:07-06:00", "2020-01-02T20:14:07-14:01"), {"D09"}),
        ("D09-offset-with-seconds.md", GOOD.replace("2020-01-02T20:14:07-06:00", "2020-01-02T20:14:07-06:00:30"),
         {"D09"}),
        ("D09-year-one-plus-14.md", GOOD.replace("2020-01-02T20:14:07-06:00", "0001-01-01T00:00:00+14:00"), {"D09"}),
        ("D09-offset-plus-14-is-fine.md", GOOD.replace("2020-01-02T20:14:07-06:00", "2020-01-02T20:14:07+14:00"),
         set()),
        # 2026-12-10 re-verification. F01: the signoff YAML reads is not the one the lint read.
        ("F01-continuation-line.md", GOOD.replace(SIGN, SIGN + "  and approved by Hank Hill, no longer pending\n"),
         {"D07"}),
        ("F01-space-before-colon.md", GOOD.replace(SIGN, SIGN + "signoff : approved by Hank Hill\n"), {"D01"}),
        ("F01-quoted-key.md", GOOD.replace(SIGN, SIGN + '"signoff": approved by Hank Hill\n'), {"D01"}),
        ("F01-duplicate-key.md", GOOD.replace(SIGN, "signoff: approved by Hank Hill\n" + SIGN), {"D01"}),
        ("F01-line-separator.md", GOOD.replace(SIGN, SIGN[:-1] + chr(0x2028) + "approved by Hank Hill\n"), {"D01"}),
        ("F01-next-line.md", GOOD.replace(SIGN, SIGN[:-1] + chr(0x85) + "approved by Hank Hill\n"), {"D01"}),
        ("F01-vertical-tab.md", GOOD.replace(SIGN, SIGN[:-1] + chr(0x0B) + "approved by Hank Hill\n"), {"D01"}),
        ("F01-block-scalar.md", GOOD.replace(SIGN, "signoff: >-\n  approved by Hank Hill\n"), {"D07"}),
        # D07 is exactly the artifact_lint A08 rule: pending PASS, the one signed shape WARN, else FAIL.
        ("D07-hood-signed-shape.md", GOOD.replace(SIGN, 'signoff: "countersigned by Hank Hood, t45u"\n'), set(),
         {"D07"}),
        ("D07-other-signer-with-id.md", GOOD.replace(SIGN, 'signoff: "approved by Dale Gribble (t15u)"\n'), {"D07"}),
        ("D07-hank-hill-with-id.md", GOOD.replace(SIGN, "signoff: approved by Hank Hill t1u\n"), {"D07"}),
        ("D07-dotless-i.md", GOOD.replace(SIGN, "signoff: pend" + chr(0x131) + "ng Hank Hood\n"), {"D07"}),
        # F16: the id date must be a real date.
        ("F16-id-feb-30.md", GOOD.replace(GOOD_ID, "REC-2026-02-30-example-com-delta"), {"D02"}),
        ("F16-id-13-45.md", GOOD.replace(GOOD_ID, "REC-2026-13-45-example-com-delta"), {"D02"}),
        # F13: non-ASCII digits are not digits.
        ("F13-id-fullwidth-digits.md", GOOD.replace(GOOD_ID, "REC-" + "".join(
            chr(0xFF10 + int(c)) if c.isdigit() else c for c in "2020-01-02") + "-example-com-delta"), {"D02"}),
        ("F13-signoff-arabic-indic-id.md", GOOD.replace(SIGN, "signoff: approved by Dale Gribble t"
                                                         + chr(0x669) * 2 + "u\n"), {"D01"}),
        # F18: a section a reader sees as empty is empty.
        ("F18-changed-zero-width.md", GOOD.replace("## Changed\n\nnone\n", "## Changed\n\n" + chr(0x200B) + "\n"),
         {"D01"}),
        ("F18-changed-comment-only.md", GOOD.replace("## Changed\n\nnone\n", "## Changed\n\n<!-- -->\n"), {"D05"}),
        ("F18-changed-none-in-comment.md", GOOD.replace("## Changed\n\nnone\n", "## Changed\n\n<!-- none -->\n"),
         {"D05"}),
        ("F18-sections-in-comment.md", GOOD.replace("## New", "<!--\n## New").replace("## Handoff", "-->\n\n## Handoff"),
         {"D04"}),
        ("F18-handoff-in-comment.md", GOOD.replace("- Bill: none\n- Cotton: none\n",
                                                   "<!--\n- Bill: none\n- Cotton: none\n-->\n"), {"D06"}),
        ("F18-scope-ref-in-comment.md", GOOD.replace(SCOPE, "").replace(
            "Result: changes found", "<!--\nscope_ref: SCOPE-2020-01-01-test-example-com\n-->\nResult: changes found"),
         {"D03"}),
        # F23: one leading byte order mark and CRLF line ends read as plain text, as in artifact_lint.
        ("F23-bom.md", chr(0xFEFF) + GOOD, set()),
        ("F23-crlf.md", GOOD.replace("\n", "\r\n"), set()),
        # Body lines in any markdown form read the same.
        ("body-forms-handoff.md", GOOD.replace("- Bill: none\n- Cotton: none\n", "+ **Bill:** none\n1. cotton: none\n"),
         set()),
        ("body-forms-scope-ref.md", GOOD.replace(SCOPE, "").replace(
            "Result: changes found", "- **Scope_ref:** SCOPE-2020-01-01-test-example-com\n\nResult: changes found"), set()),
        # Fences: a heading inside a code block is not a section; a longer fence holds a shorter one.
        ("removed-only-in-code-block.md", GOOD.replace("## Removed\n\nnone\n", "````\n## Removed\n```\nnone\n````\n"),
         {"D04"}),
        ("removed-after-four-space-closer.md", GOOD.replace("## Removed\n\nnone\n", "```\n    ```\n## Removed\n\nnone\n```\n"),
         {"D04"}),
        ("not-utf8.md", GOOD.encode("utf-8") + bytes([0xFF, 0x0A]), {"D01"}),
        ("placeholder-in-comment-still-warns.md", GOOD.replace("Result: changes found",
                                                               "<!-- replace <slug> -->\nResult: changes found"), set(),
         {"D10"}),
    ]
    units = [
        ("a zero-width space alone is not visible text", has_visible(chr(0x200B)), False),
        ("a soft hyphen and a word joiner are not visible text", has_visible(chr(0xAD) + chr(0x2060)), False),
        ("`none` is visible text", has_visible(" none "), True),
        ("a lone dash is not visible text", has_visible("-"), False),
        # The D07 FAIL message shows the signed shape with a placeholder id, never a real Hood id.
        ("the D07 FAIL message names tNNu and no real id",
         ("tNNu" in check_signoff("approved by Hank Hill")[1]
          and not PT_HOOD_ID.search(check_signoff("approved by Hank Hill")[1])), True),
    ]
    wrong = 0
    try:
        for case in cases:
            name, text, expect = case[:3]
            want_warn = case[3] if len(case) > 3 else None
            f = tmp / name
            f.write_bytes(text.encode("utf-8") if isinstance(text, str) else text)
            try:
                res = findings(f)
            except Exception as e:  # a crash is a wrong case, and the run goes on
                res = [("CRASH", "--", repr(e))]
            got = {cid for level, cid, _ in res if level in ("FAIL", "CRASH")}
            warns = {cid for level, cid, _ in res if level == "WARN"}
            ok = got == expect and (want_warn is None or want_warn <= warns)
            wrong += not ok
            extra = "" if want_warn is None else f"; expected WARN ids to include {sorted(want_warn)}, got {sorted(warns)}"
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected FAIL ids {sorted(expect)}, got {sorted(got)}{extra}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for name, got, want in units:
        ok = got == want
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected {want}, got {got}")
    # Unknown options exit 2; they are never read as a file name.
    try:
        code = main(["--bogus-option"])
    except BaseException as e:  # the old main() took no arguments
        code = repr(e)
    ok = code == 2
    wrong += not ok
    print(f"{'PASS' if ok else 'FAIL'} self-test unknown option: expected exit 2, got {code}")
    total = len(cases) + len(units) + 1
    print(f"self-test: {total} cases, {wrong} wrong")
    return wrong


def main(argv):
    opts, paths, ended = [], [], False
    for a in argv:
        if not ended and a == "--":
            ended = True
        elif not ended and a.startswith("-"):
            opts.append(a)
        else:
            paths.append(a)
    unknown = [o for o in opts if o not in ("--self-test", "-h", "--help")]
    if unknown:
        print(f"unknown option(s): {' '.join(unknown)}", file=sys.stderr)
        return 2
    if "-h" in opts or "--help" in opts:
        if len(argv) != 1:
            print("-h and --help take no other argument (schema.md, section 4)", file=sys.stderr)
            return 2
        print(__doc__)
        return 0
    if "--self-test" in opts:
        if paths:
            print("usage: delta_lint.py --self-test (no paths)", file=sys.stderr)
            return 2
        return min(self_test(), 100)
    if not paths:
        print(__doc__)
        return 2
    return min(run(paths), 100)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
