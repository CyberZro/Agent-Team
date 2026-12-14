#!/usr/bin/env python3
"""Check a human-tester finding record, or screen tester notes before intake. PROPOSED, form checks only.

    python3 -I -B scripts/finding_check.py RECORD.md [RECORD.md ...]
    python3 -I -B scripts/finding_check.py --screen NOTES [NOTES ...]
    python3 -I -B scripts/finding_check.py --self-test

Part of the `finding-intake` skill (Peggy Hill). The record layout it reads is in
references/finding-record.md: front matter, then `## Record` (one `- key: value` line per
field), `## Description`, `## Reproduction summary`, `## Evidence` (a table) and `## Gaps`
(a table). Every file is read with the pack's shared strict reader (_tools/packtext.py, copied
below): not UTF-8, a hidden or line-breaking character, or a word that mixes scripts makes the
file unreadable; front matter must parse; HTML comments are blanked and fenced blocks are
ignored before any field, section or table is read, so hidden text never counts toward a pass.

Record mode, one run per record:
  FI00  the file is readable under those rules and its front matter parses
  FI01  one visible `## Record` section, and in it every required field exactly once and
        filled (not empty, not a `<placeholder>`, not TBD): finding_id, title, affected_asset,
        scope_item, tester, notes_ref, date_observed, likelihood, likelihood_reason, impact,
        impact_reason, rating, finding_status, validation, gate_note, remediation, withheld
  FI02  `## Description` and `## Reproduction summary` hold text, and each cites the notes
        lines it came from as [notes L3], [notes L3-L9] or [notes L3-L6, L10]
  FI03  finding_id is HTF-YYYY-MM-DD-slug with a real ASCII date, and equals the front-matter id
  FI04  scope_item names a SCOPE-YYYY-MM-DD-slug id with a real date and the item inside it
        (text after the id), and the front-matter scope_ref names the same id
  FI05  likelihood and impact are low, medium or high (or `gap`), each with a reason that is
        more than the level word; rating is the cell of the 3x3 matrix in report-generation's
        report-skeleton.md for that likelihood and impact, labelled `PROPOSED scheme, not
        adopted`; when either level is `gap`, rating is `gap`. A mismatch FAILs.
  FI06  an `## Evidence` table with columns ev_id, path, sha256 and at least one row; every row
        has a path (not `none`) and a sha256 of 64 lowercase hex
  FI07  notes_ref holds the notes path and their sha256 (64 lowercase hex)
  FI08  finding_status is draft, submitted to gate, accepted or rejected; validation is
        tester-reported or validated; `validated` only with `accepted`; accepted and rejected
        cite the gate note (a GATE-YYYY-MM-DD-... id and its sha256) in gate_note, which
        reads `none` before a verdict
  FI09  date_observed is a real ASCII date not after today, or `gap`
  FI10  a field may read exactly `gap` only if it is date_observed, likelihood, impact, their
        reasons, rating or remediation; every gap field has a `## Gaps` table row naming it
        (field, missing, asked_of, all filled; a rating gap is covered by its likelihood or
        impact row)
  FI11  no line looks like a secret (see below). Reads every line, HTML comments and fenced
        blocks included, and still runs when FI00 FAILs. Prints the line and the kind, never
        the value.
  FI12  no fenced block labelled as a payload: a fence whose info string, or the label line
        just above it (one ending in a colon), says payload, exploit, poc, proof of concept,
        shellcode or attack. Reads HTML comments too. Any other fenced block is a WARN: a
        person checks it holds no request, response or input text.

Screen mode (--screen) reads tester notes before intake and runs FI00 (readable, not empty),
FI11 and FI12 only. A clean screen is not proof the notes are safe: it is a pattern check.

FI11 heuristics, documented so a reviewer can judge the misses:
  - a private key header (BEGIN ... PRIVATE KEY)
  - a password=, token=, secret=, api_key=, session= style assignment with a value straight
    after the `=`, unless the value is a redaction marker ([REDACTED...], <...>, none, ***)
  - a `password:` or `secret:` style line whose value is one token of 4 or more characters
    that is not a redaction marker
  - a token of 20 or more characters, with letters and digits, right after the word bearer,
    token, api key, secret, authorization or cookie
  - a JWT-shaped value (three dot-joined parts, the first starting eyJ) or an AWS key id shape
  - a run of 32 or more characters from [A-Za-z0-9+/=_-] with upper case, lower case and a
    digit, few `/` and `-` (at most one per 16 characters, and at least two allowed, so a path
    does not count), Shannon entropy of at least 4.3 bits per character, and
    less than 60% of it in word-like letter runs (four or more letters, all lower case or one
    capital then lower case), so a long CamelCase name is not taken for a token
Misses: a secret in hex only (not after a key word), a short password in prose, a secret split
across lines, one spelled in words. On random base64 (2026-12-14) the run rule caught about 95%
of 32-character tokens and over 96% of longer ones. A person still reads every record at the gate.

Limits: it checks form, not truth. It does not open the notes or the evidence, does not prove a
hash matches a file (`sha256sum` does), and cannot tell whether the asset is really in the scope
record: it checks that a scope item is cited. The matrix is copied from report-skeleton.md,
which stays its home: if the two differ, that file wins and this script is wrong.

Output: one line per finding, `PASS|WARN|FAIL <id> <file>: <detail>`, then a summary line.
Exit code = FAIL count, capped at 100 (_meta/schema.md section 4). A usage error (no file, an
unknown option, --self-test or -h beside anything else, --screen with no file) prints usage to
stderr and exits 2 before anything is read. Standard library only; no network, no subprocess;
reads only the files named; writes nothing except in a temporary folder during --self-test.
"""
import base64
import contextlib
import hashlib
import io
import math
import re
import shutil
import sys
import tempfile
from datetime import date, timedelta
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

# The 3x3 matrix of report-generation/references/report-skeleton.md (rating scheme, PROPOSED, not
# adopted). Key: (likelihood, impact). That file is the home: if the two differ, it wins.
MATRIX = {
    ("high", "low"): "medium", ("high", "medium"): "high", ("high", "high"): "high",
    ("medium", "low"): "low", ("medium", "medium"): "medium", ("medium", "high"): "high",
    ("low", "low"): "low", ("low", "medium"): "low", ("low", "high"): "medium",
}
LEVELS = ("low", "medium", "high")
RATING_LABEL = "proposed scheme, not adopted"
REQUIRED = ("finding_id", "title", "affected_asset", "scope_item", "tester", "notes_ref", "date_observed",
            "likelihood", "likelihood_reason", "impact", "impact_reason", "rating", "finding_status",
            "validation", "gate_note", "remediation", "withheld")
MAY_BE_GAP = ("date_observed", "likelihood", "likelihood_reason", "impact", "impact_reason", "rating", "remediation")
STATUSES = ("draft", "submitted to gate", "accepted", "rejected")
VALIDATION = ("tester-reported", "validated")
EMPTY_WORDS = ("", "tbd", "todo", "?", "-", "...", "tba")

HEX64 = re.compile(r"^[0-9a-f]{64}$")
HEX64_IN = re.compile(r"(?<![0-9A-Fa-f])[0-9a-f]{64}(?![0-9A-Fa-f])")
FINDING_ID = re.compile(r"^HTF-([0-9]{4}-[0-9]{2}-[0-9]{2})-[a-z0-9]+(?:-[a-z0-9]+)*$", re.A)
SCOPE_ID = re.compile(r"\bSCOPE-([0-9]{4}-[0-9]{2}-[0-9]{2})-[a-z0-9]+(?:-[a-z0-9]+)*", re.A)
GATE_ID = re.compile(r"\bGATE-([0-9]{4}-[0-9]{2}-[0-9]{2})-[a-z0-9]+(?:-[a-z0-9]+)*", re.A)
NOTES_CITE = re.compile(r"\[notes L[0-9]+(?:-L?[0-9]+)?(?:, ?L[0-9]+(?:-L?[0-9]+)?)*\]", re.A)
HEADING = re.compile(r"^(#{1,6})[ \t]+(.*?)[ \t]*#*[ \t]*$")
FENCE_OPEN = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{3,}")

# FI11: lines that look like a secret. Each pattern names a kind; the value is never printed.
_KEY_HEADER = re.compile(r"-{5}BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY")
_ASSIGN = re.compile(r"(?i)\b(?:pass(?:word|wd|phrase)?|pwd|secret|client[_-]?secret|token|access[_-]?token|"
                     r"auth[_-]?token|api[_-]?key|apikey|access[_-]?key|session(?:[_-]?id)?|sid|jwt)[ \t]*=(?![ \t=])"
                     r"[\"']?([^\s\"'&;,)]+)")
_COLON_LINE = re.compile(r"(?i)^[\W_]*(?:pass(?:word|wd|phrase)?|pwd|secret|client[_-]?secret|api[_-]?key|apikey|"
                         r"access[_-]?key|private[_-]?key|auth[_-]?token|access[_-]?token|token|session[_-]?cookie|"
                         r"cookie)[*_`]*[ \t]*:[*_`]*[ \t]*(\S+)[ \t]*$")
_AFTER_WORD = re.compile(r"(?i)\b(?:bearer|token|api[ _-]?key|secret|authorization|cookie)\b[^A-Za-z0-9\n]{1,4}"
                         r"([A-Za-z0-9._~+/=-]{20,})")
_JWT = re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{4,}")
_AWS = re.compile(r"(?<![A-Za-z0-9])(?:AKIA|ASIA)[0-9A-Z]{16}(?![A-Za-z0-9])")
_RUN = re.compile(r"[A-Za-z0-9+/=_-]{32,}")
_WORDY = re.compile(r"[A-Z][a-z]{3,}|[a-z]{4,}")
_REDACTED = re.compile(r"(?i)^[\"'`]?(?:[\[<({*]|redacted|withheld|removed|none|n/a|null|unset|x{3,}|\.{3})")
_PAYLOAD_WORDS = re.compile(r"(?i)\b(?:payloads?|exploits?|poc|proof[ -]of[ -]concept|shellcode|attack(?:[ -]string)?s?)\b")


def _entropy(s):
    n = len(s)
    return -sum((s.count(c) / n) * math.log2(s.count(c) / n) for c in set(s))


def _wordy(s):
    """Share of s that sits in word-like letter runs: high for CamelCase names, low for tokens."""
    return sum(len(w) for w in _WORDY.findall(s)) / len(s)


def secret_lines(text):
    """-> [(line number, kind)]. Reads every line as given (comments and fences included)."""
    out = []
    for n, line in enumerate(text.split("\n"), 1):
        kind = None
        if _KEY_HEADER.search(line):
            kind = "a private key header"
        elif _JWT.search(line) or _AWS.search(line):
            kind = "a value in a well-known credential shape (JWT or AWS key id)"
        else:
            for m in _ASSIGN.finditer(line):
                if not _REDACTED.match(m.group(1)):
                    kind = "a password=, token= or key= style assignment"
                    break
        if kind is None:
            m = _COLON_LINE.match(line)
            if m and len(m.group(1)) >= 4 and not _REDACTED.match(m.group(1)):
                kind = "a password: or secret: line holding one token"
        if kind is None:
            for m in _AFTER_WORD.finditer(line):
                v = m.group(1)
                if any(c.isalpha() for c in v) and any(c.isdigit() for c in v):
                    kind = "a long token after bearer, token, key, secret, authorization or cookie"
                    break
        if kind is None:
            for run in _RUN.findall(line):
                if (any(c.isupper() for c in run) and any(c.islower() for c in run) and any(c.isdigit() for c in run)
                        and sum(c in "/-" for c in run) <= max(2, len(run) // 16) and _entropy(run) >= 4.3
                        and _wordy(run) < 0.6):
                    kind = "a long high-entropy token"
                    break
        if kind:
            out.append((n, kind))
    return out


def fences(text):
    """-> [(opening line number, info string, label line or '')] for each fenced block, comments included."""
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        m = FENCE_OPEN.match(lines[i])
        if not m or (m.group(1)[0] == "`" and "`" in m.group(2)):
            i += 1
            continue
        mark, info = m.group(1), m.group(2).strip()
        k = i - 1
        while k >= 0 and not lines[k].strip():
            k -= 1
        label = lines[k].strip() if k >= 0 else ""
        out.append((i + 1, info, label))
        j = i + 1
        while j < len(lines):
            c = FENCE_OPEN.match(lines[j])
            if c and c.group(1)[0] == mark[0] and len(c.group(1)) >= len(mark) and not c.group(2).strip():
                break
            j += 1
        i = j + 1
    return out


def fence_findings(text):
    """FI12 on raw text: a payload-labelled fence FAILs, any other fence is a WARN."""
    out = []
    for n, info, label in fences(text):
        bare_label = label.strip("*_` \t>#-")
        if _PAYLOAD_WORDS.search(info) or (bare_label.endswith(":") and _PAYLOAD_WORDS.search(bare_label)):
            out.append(("FAIL", "FI12", f"line {n}: a fenced block labelled as a payload, exploit or proof of concept: "
                                        "summarise what was observed and cite the evidence file instead"))
        else:
            out.append(("WARN", "FI12", f"line {n}: a fenced block: a person checks it holds no request, response "
                                        "or input text"))
    return out


def raw_scans(raw):
    """FI11 and FI12 over the whole file as written."""
    out = [("FAIL", "FI11", f"line {n}: {kind} (value not shown)") for n, kind in secret_lines(raw)]
    if not out:
        out.append(("PASS", "FI11", "no line looks like a secret"))
    fz = fence_findings(raw)
    out += fz
    if not any(level == "FAIL" for level, _, _ in fz):
        out.append(("PASS", "FI12", "no fenced block labelled as a payload"))
    return out


def lenient(path):
    try:
        return Path(path).read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n")
    except OSError:
        return ""


def visible_lines(text):
    """Comments blanked, fenced lines blanked: what a reader sees as prose, lists, tables and headings."""
    out, mark = [], None
    for line in pt_strip_comments(text).split("\n"):
        m = FENCE_OPEN.match(line)
        if mark is None and m and not (m.group(1)[0] == "`" and "`" in m.group(2)):
            mark = m.group(1)
            out.append("")
            continue
        if mark is not None:
            if m and m.group(1)[0] == mark[0] and len(m.group(1)) >= len(mark) and not m.group(2).strip():
                mark = None
            out.append("")
            continue
        out.append(line)
    return out


def sections(lines, name):
    """-> list of bodies (lists of lines) of every `## name` section."""
    found, cur = [], None
    for line in lines:
        m = HEADING.match(line)
        if m and len(m.group(1)) <= 2:
            if cur is not None:
                found.append(cur)
                cur = None
            if len(m.group(1)) == 2 and pt_fold(m.group(2)) == pt_fold(name):
                cur = []
            continue
        if cur is not None:
            cur.append(line)
    if cur is not None:
        found.append(cur)
    return found


def cells(line):
    s = line.strip()
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") else s
    return [c.strip().strip("`").strip() for c in s.split("|")]


def table(lines, cols):
    """-> rows (dicts) of the first pipe table in lines whose header has every column in cols, else None."""
    i = 0
    while i < len(lines) - 1:
        if lines[i].lstrip().startswith("|") and TABLE_SEP.match(lines[i + 1]):
            head = [h.lower() for h in cells(lines[i])]
            rows, j = [], i + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                c = cells(lines[j])
                rows.append(dict(zip(head, c + [""] * (len(head) - len(c)))))
                j += 1
            if all(c in head for c in cols):
                return rows
            i = j
        else:
            i += 1
    return None


def unfilled(value):
    v = (value or "").strip()
    return v.lower() in EMPTY_WORDS or (v.startswith("<") and v.endswith(">"))


def is_gap(value):
    return pt_fold(value) == "gap"


def check_rating(f, out):
    lv, im = pt_fold(f["likelihood"]), pt_fold(f["impact"])
    probs = []
    for name, v in (("likelihood", lv), ("impact", im)):
        if v not in LEVELS + ("gap",):
            probs.append(f"{name} `{f[name]}` is not low, medium, high or gap")
        reason = pt_fold(f[name + "_reason"])
        if v in LEVELS and (reason in LEVELS + ("gap",) or len(reason.split()) < 3):
            probs.append(f"{name}_reason must argue the level in words, not repeat it")
    rating = pt_fold(f["rating"])
    first = re.split(r"[\s(,;:]+", rating, maxsplit=1)[0] if rating else ""
    if not probs:
        if "gap" in (lv, im):
            if rating != "gap":
                probs.append("likelihood or impact is `gap`, so rating must read exactly `gap`")
        else:
            want = MATRIX[(lv, im)]
            if first != want:
                probs.append(f"likelihood {lv} x impact {im} is `{want}` on the report-skeleton matrix; "
                             f"rating says `{f['rating']}`")
            elif RATING_LABEL not in rating:
                probs.append("the rating must carry the label `PROPOSED scheme, not adopted`")
    if probs:
        out.append(("FAIL", "FI05", "; ".join(probs)))
    else:
        out.append(("PASS", "FI05", f"rating `{f['rating']}` matches the matrix for likelihood {lv}, impact {im}"))


def check_record(path):
    """-> list of (level, check_id, detail) for one finding record."""
    text, err = pt_read(path)
    if err:
        out = [("FAIL", "FI00", err if err.startswith("cannot read") else f"cannot read: {err}")]
        if not err.startswith("cannot read"):
            out += [r for r in raw_scans(lenient(path)) if r[0] != "PASS"]
        return out
    fm, start = None, 0
    if text.split("\n", 1)[0].rstrip(" \t") == "---":
        fm, start, ferr = pt_front_matter(text)
        if ferr:
            return [("FAIL", "FI00", f"front matter does not parse: {ferr}")] + [r for r in raw_scans(text) if r[0] != "PASS"]
    out = [("PASS", "FI00", "readable; front matter parses" if fm is not None else "readable")]
    out += raw_scans(text)
    lines = visible_lines("\n".join(text.split("\n")[start:]))

    # FI01 the Record section and its fields
    recs = sections(lines, "Record")
    if len(recs) != 1:
        out.append(("FAIL", "FI01", "no visible `## Record` section: nothing else was checked" if not recs
                    else f"{len(recs)} `## Record` sections: write one"))
        return out
    f, dup = {}, []
    for line in recs[0]:
        kv = pt_md_kv(line) if line.strip() else None
        if not kv:
            continue
        k, v = kv
        if k in f:
            dup.append(k)
            continue
        f[k] = v
    missing = [k for k in REQUIRED if k not in f or unfilled(f[k])]
    if missing or dup:
        bits = []
        if missing:
            bits.append("missing or not filled: " + ", ".join(missing))
        if dup:
            bits.append("written more than once: " + ", ".join(sorted(set(dup))))
        out.append(("FAIL", "FI01", "; ".join(bits)))
    else:
        out.append(("PASS", "FI01", f"all {len(REQUIRED)} required fields present once and filled"))
    ok = {k: f[k] for k in REQUIRED if k in f and not unfilled(f[k])}

    # FI02 description and reproduction summary
    probs = []
    for name in ("Description", "Reproduction summary"):
        body = sections(lines, name)
        textual = "\n".join(body[0]).strip() if len(body) == 1 else ""
        if len(body) != 1 or not textual:
            probs.append(f"`## {name}` is missing, repeated or empty")
        elif not NOTES_CITE.search(textual):
            probs.append(f"`## {name}` cites no notes line, such as [notes L3-L9]")
    out.append(("FAIL", "FI02", "; ".join(probs)) if probs else ("PASS", "FI02", "description and reproduction summary cite the notes"))

    # FI03 finding id
    if "finding_id" in ok:
        fid = ok["finding_id"].strip()
        m = FINDING_ID.match(fid)
        if not m or pt_date(m.group(1)) is None:
            out.append(("FAIL", "FI03", f"finding_id `{fid}` is not HTF-YYYY-MM-DD-slug with a real date"))
        elif fm is None:
            out.append(("FAIL", "FI03", "no front matter: a record is an artifact whose `id` equals finding_id"))
        elif (fm.get("id") or "").strip() != fid:
            out.append(("FAIL", "FI03", f"front-matter id `{fm.get('id')}` is not finding_id `{fid}`"))
        else:
            out.append(("PASS", "FI03", f"finding_id {fid} matches the front-matter id"))

    # FI04 scope item
    if "scope_item" in ok:
        si = ok["scope_item"]
        m = SCOPE_ID.search(si)
        rest = (si[:m.start()] + si[m.end():]) if m else si
        if not m or pt_date(m.group(1)) is None:
            out.append(("FAIL", "FI04", "scope_item names no SCOPE-YYYY-MM-DD-slug record with a real date"))
        elif not re.search(r"[A-Za-z0-9]", rest):
            out.append(("FAIL", "FI04", "scope_item names the scope record but not the item in it (such as `Targets item 2`)"))
        else:
            ref = SCOPE_ID.search((fm or {}).get("scope_ref") or "")
            if not ref or ref.group(0) != m.group(0):
                out.append(("FAIL", "FI04", f"front-matter scope_ref does not name {m.group(0)}"))
            else:
                out.append(("PASS", "FI04", f"scope item cited in {m.group(0)}"))

    # FI05 rating
    if all(k in ok for k in ("likelihood", "likelihood_reason", "impact", "impact_reason", "rating")):
        check_rating(ok, out)

    # FI06 evidence
    ev = sections(lines, "Evidence")
    rows = table(ev[0], ("ev_id", "path", "sha256")) if len(ev) == 1 else None
    if not rows:
        out.append(("FAIL", "FI06", "no `## Evidence` table with columns ev_id, path, sha256 and at least one row"))
    else:
        bad = [r.get("ev_id") or f"row {n}" for n, r in enumerate(rows, 1)
               if not r["path"] or pt_fold(r["path"]) == "none" or not HEX64.match(r["sha256"])]
        out.append(("FAIL", "FI06", "needs a path and a 64-hex lowercase sha256: " + ", ".join(bad)) if bad
                   else ("PASS", "FI06", f"{len(rows)} evidence row(s), each with a path and a sha256"))

    # FI07 notes reference
    if "notes_ref" in ok:
        nr = ok["notes_ref"]
        h = HEX64_IN.search(nr)
        rest = re.sub(r"(?i)\bsha-?256\b", "", HEX64_IN.sub("", nr)) if h else ""
        out.append(("PASS", "FI07", "notes cited by path and sha256") if h and re.search(r"[A-Za-z0-9]", rest)
                   else ("FAIL", "FI07", "notes_ref needs the notes path and their sha256 (64 lowercase hex)"))

    # FI08 status, validation, gate note
    if all(k in ok for k in ("finding_status", "validation", "gate_note")):
        st, va, gn = pt_fold(ok["finding_status"]), pt_fold(ok["validation"]), ok["gate_note"]
        probs = []
        if st not in STATUSES:
            probs.append(f"finding_status `{ok['finding_status']}` is not one of: " + ", ".join(STATUSES))
        if va not in VALIDATION:
            probs.append(f"validation `{ok['validation']}` is not tester-reported or validated")
        if va == "validated" and st != "accepted":
            probs.append("`validated` needs finding_status accepted, written after Hank's gate note: never upgrade it yourself")
        if st in ("accepted", "rejected"):
            g = GATE_ID.search(gn)
            if not g or pt_date(g.group(1)) is None or not HEX64_IN.search(gn):
                probs.append(f"finding_status {st} needs gate_note to cite the gate note: a GATE- id and its sha256")
        elif st in STATUSES and pt_fold(gn) != "none":
            probs.append("gate_note reads `none` until a gate verdict exists")
        out.append(("FAIL", "FI08", "; ".join(probs)) if probs
                   else ("PASS", "FI08", f"status {st}, validation {va}"))

    # FI09 date observed
    if "date_observed" in ok:
        do = ok["date_observed"].strip()
        d = pt_date(do)
        if is_gap(do):
            out.append(("PASS", "FI09", "date_observed is a gap"))
        elif d is None:
            out.append(("FAIL", "FI09", f"date_observed `{do}` is not a real YYYY-MM-DD date or `gap`"))
        elif d > date.today():
            out.append(("FAIL", "FI09", f"date_observed {do} is after today"))
        else:
            out.append(("PASS", "FI09", f"date_observed {do}"))

    # FI10 gaps
    gapf = [k for k in REQUIRED if k in ok and is_gap(ok[k])]
    gsec = sections(lines, "Gaps")
    grows = (table(gsec[0], ("field", "missing", "asked_of")) if len(gsec) == 1 else None) or []
    named = {pt_fold(r["field"]) for r in grows if r["field"].strip()}
    probs = [f"{k} may not be a gap: the record cannot go to the gate without it" for k in gapf if k not in MAY_BE_GAP]
    for k in gapf:
        if k not in MAY_BE_GAP:
            continue
        cover = {k, k.replace("_reason", "")} | ({"likelihood", "impact"} if k == "rating" else set())
        if not named & cover:
            probs.append(f"{k} is a gap with no `## Gaps` row naming it")
    for r in grows:
        if r["field"].strip() and (not r["missing"].strip() or not r["asked_of"].strip()):
            probs.append(f"gap row `{r['field']}` needs what is missing and whom it was asked of")
    out.append(("FAIL", "FI10", "; ".join(probs)) if probs
               else ("PASS", "FI10", f"{len(gapf)} gap field(s), each named in the Gaps table"))
    return out


def screen(path):
    """-> list of (level, check_id, detail) for one notes file: FI00, FI11, FI12 only."""
    text, err = pt_read(path)
    if err:
        out = [("FAIL", "FI00", err if err.startswith("cannot read") else f"cannot screen: {err}")]
        if not err.startswith("cannot read"):
            out += [r for r in raw_scans(lenient(path)) if r[0] != "PASS"]
        return out
    if not text.strip():
        return [("FAIL", "FI00", "the file is empty: nothing was screened")]
    return [("PASS", "FI00", "readable")] + raw_scans(text)


def run(mode, paths):
    fails = 0
    for p in paths:
        res = screen(p) if mode == "screen" else check_record(p)
        for level, cid, detail in res:
            print(f"{level} {cid} {p}: {detail}")
            fails += level == "FAIL"
    verb = "screened" if mode == "screen" else "checked"
    print(f"{len(paths)} file(s) {verb}, {fails} FAIL")
    return fails


# ---------------------------------------------------------------- self-test

def _fixture_token(seed, n=44):
    """A fake high-entropy token built at run time, so no token-shaped text sits in this file."""
    for i in range(500):
        t = base64.b64encode(hashlib.sha256(f"{seed}-{i}".encode()).digest()).decode()[:n]
        if (any(c.isupper() for c in t) and any(c.islower() for c in t) and any(c.isdigit() for c in t)
                and sum(c in "/-" for c in t) <= 2 and _entropy(t) >= 4.3 and _wordy(t) < 0.5):
            return t
    raise RuntimeError("no fixture token")


def _fixture_hex(seed):
    return hashlib.sha256(f"finding-intake fixture {seed}".encode()).hexdigest()


def _fixture_record(over=None, drop=(), add="", fm_over=None, fm=True, desc=None, repro=None,
                    evidence=None, gaps="", extra=""):
    """A good record, with fields replaced (over), removed (drop) or added (add)."""
    seen = (date.today() - timedelta(days=3)).isoformat()
    fields = [
        ("finding_id", "HTF-2026-12-14-example-invoice-view"),
        ("title", "Invoice of another test customer returned to a signed-in test customer"),
        ("affected_asset", "app.example.com, customer invoice view"),
        ("scope_item", "SCOPE-2026-12-09-example-com, Targets item 1"),
        ("tester", "external web tester, handle T-1"),
        ("notes_ref", "{KB}/Inbox/2026-12-12-t1-notes.md sha256 " + _fixture_hex("notes")),
        ("date_observed", seen),
        ("likelihood", "high"),
        ("likelihood_reason", "any self-registered customer account can make the request [notes L4]"),
        ("impact", "medium"),
        ("impact_reason", "another customer's name, address and invoice amounts are shown [notes L6]"),
        ("rating", "high (PROPOSED scheme, not adopted)"),
        ("finding_status", "draft"),
        ("validation", "tester-reported"),
        ("gate_note", "none"),
        ("remediation", "check on the server that the requested invoice belongs to the signed-in customer"),
        ("withheld", "none"),
    ]
    over = dict(over or {})
    lines = []
    for k, v in fields:
        if k in drop:
            continue
        v = over.pop(k, v)
        lines.append(f"- {k}: {v}".rstrip())
    for k, v in over.items():
        lines.append(f"- {k}: {v}")
    front = {"id": "HTF-2026-12-14-example-invoice-view", "title": "\"Invoice of another test customer returned\"",
             "version": "\"0.1-draft\"", "status": "draft", "timestamp": "\"2026-12-14T10:15:00-06:00\"",
             "author_bot": "Peggy Hill", "source": "\"{KB}/Inbox/2026-12-12-t1-notes.md\"",
             "evidence": "\"see the Evidence table\"", "confidence": "medium", "classification": "internal",
             "supersedes": "null", "signoff": "pending Hank Hood", "scope_ref": "SCOPE-2026-12-09-example-com"}
    front.update(fm_over or {})
    head = ("---\n" + "".join(f"{k}: {v}\n" for k, v in front.items()) + "---\n\n") if fm else ""
    if desc is None:
        desc = "Signed in as test customer A, the tester was shown an invoice that belongs to test customer B. [notes L3-L6]"
    if repro is None:
        repro = ("The tester asked for an invoice by its number while signed in as A and was shown B's invoice; "
                 "the server did not refuse. Seen twice, as the tester reports. [notes L7-L9]")
    if evidence is None:
        evidence = ("| ev_id | path | sha256 | shows |\n|---|---|---|---|\n"
                    f"| EV-1 | {{KB}}/Inbox/2026-12-12-t1/response-summary-redacted.txt | {_fixture_hex('ev1')} |"
                    " response status and which fields belong to B, redacted |\n")
    body = ("# HTF-2026-12-14-example-invoice-view - invoice of another test customer returned\n\n"
            "> DRAFT. Tester-reported. Not validated, not client-ready.\n\n"
            "## Record\n\n" + "\n".join(lines) + "\n" + add + "\n"
            "## Description\n\n" + desc + "\n\n"
            "## Reproduction summary\n\n" + repro + "\n\n"
            "## Evidence\n\n" + evidence + "\n"
            "## Gaps\n\n| field | missing | asked_of |\n|---|---|---|\n" + gaps + "\n"
            "## Handoff\n\n- Hank: gate V2 requested by handoff note\n" + extra)
    return head + body


def self_test():
    tok = _fixture_token("entropy")
    pw_key = "pass" + "word"
    gap_row = "| {f} | the notes do not say | tester, through the parent |\n"
    gate = "GATE-2026-12-15-v2-example-invoice-view sha256 " + _fixture_hex("gate")
    future = (date.today() + timedelta(days=30)).isoformat()
    key_header = "-----BEGIN " + "RSA PRIVATE KEY-----"
    jwt = "eyJ" + tok[:12] + "." + "eyJ" + tok[12:24] + "." + tok[24:40]
    aws = "AK" + "IA" + "".join("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"[b % 32] for b in hashlib.sha256(b"aws").digest()[:16])
    zw, cyr_o = chr(0x200B), chr(0x043E)
    good = _fixture_record()
    fence = "```"
    cases = [
        # (name, record text or bytes, expected FAIL ids)
        ("good", good, set()),
        ("good-bold-keys", good.replace("- title:", "- **title:**").replace("- tester:", "- **tester**:"), set()),
        ("good-date-gap", _fixture_record({"date_observed": "gap"}, gaps=gap_row.format(f="date_observed")), set()),
        ("good-likelihood-gap", _fixture_record({"likelihood": "gap", "likelihood_reason": "gap", "rating": "gap"},
                                                gaps=gap_row.format(f="likelihood")), set()),
        ("good-accepted-validated", _fixture_record({"finding_status": "accepted", "validation": "validated",
                                                     "gate_note": gate}), set()),
        ("good-rejected", _fixture_record({"finding_status": "rejected", "gate_note": gate}), set()),
        ("good-submitted", _fixture_record({"finding_status": "submitted to gate"}), set()),
        ("good-low-low", _fixture_record({"likelihood": "low", "impact": "low", "rating": "low (PROPOSED scheme, not adopted)"}),
         set()),
        ("good-redaction-markers", _fixture_record(
            {"withheld": "notes line 12, a test account password, [REDACTED: password withheld]"},
            desc="Signed in as A, the tester saw B's invoice. [notes L3-L6]\n\n" + pw_key + ": [REDACTED]\n"
                 + pw_key + "=[REDACTED]\ntoken: none"), set()),
        ("good-no-false-positives", _fixture_record(
            desc="Seen in {KB}/Inbox/2026-12-12-T1/ResponseSummaryRedacted2026/Part-One.txt and in the "
                 "TesterNotesFromExternalWebTesterHandleT1 file. [notes L3-L6]"), set()),
        ("good-camelcase-name-is-not-a-token", _fixture_record(
            extra="\nThe tester named the capture ThisIsAnExampleOfCamelCaseTextFor2026Reports.\n"), set()),
        ("empty-file", "", {"FI01"}),
        ("no-record-section", good.replace("## Record", "## Fields"), {"FI01"}),
        ("missing-title", _fixture_record(drop=("title",)), {"FI01"}),
        ("empty-remediation", _fixture_record({"remediation": ""}), {"FI01"}),
        ("placeholder-tester", _fixture_record({"tester": "<role and handle>"}), {"FI01"}),
        ("tbd-affected-asset", _fixture_record({"affected_asset": "TBD"}), {"FI01"}),
        ("duplicate-status", _fixture_record(add="- finding_status: draft\n"), {"FI01"}),
        ("field-only-in-comment", good.replace("- title:", "<!-- - title:").replace(
            "signed-in test customer\n- affected", "signed-in test customer -->\n- affected"), {"FI01"}),
        ("record-in-code-fence", good.replace("## Record\n\n", "## Record\n\n" + fence + "\n").replace(
            "- withheld: none\n", "- withheld: none\n" + fence + "\n"), {"FI01"}),
        ("two-record-sections", good.replace("## Description", "## Record\n\n- title: other\n\n## Description"), {"FI01"}),
        ("bold-record-heading", good.replace("## Record", "## **Record**"), {"FI01"}),
        ("no-description", good.replace("## Description", "## Background"), {"FI02"}),
        ("empty-reproduction", _fixture_record(repro=""), {"FI02"}),
        ("description-without-notes-line", _fixture_record(desc="The tester saw another customer's invoice."), {"FI02"}),
        ("citation-only-in-comment", _fixture_record(desc="The tester saw B's invoice. <!-- [notes L3] -->"), {"FI02"}),
        ("citation-list", _fixture_record(desc="The tester saw B's invoice and called it confirmed. [notes L3-L6, L10]"), set()),
        ("citation-without-L", _fixture_record(desc="The tester saw B's invoice. [notes 3-6]"), {"FI02"}),
        ("id-mismatch", _fixture_record(fm_over={"id": "HTF-2026-12-14-other-finding"}), {"FI03"}),
        ("id-impossible-date", _fixture_record({"finding_id": "HTF-2026-02-30-example"}, fm_over={"id": "HTF-2026-02-30-example"}),
         {"FI03"}),
        ("id-other-prefix", _fixture_record({"finding_id": "FND-2026-12-14-example"}, fm_over={"id": "FND-2026-12-14-example"}),
         {"FI03"}),
        ("no-front-matter", _fixture_record(fm=False), {"FI03", "FI04"}),
        ("scope-item-without-id", _fixture_record({"scope_item": "app.example.com is in scope"}), {"FI04"}),
        ("scope-item-id-only", _fixture_record({"scope_item": "SCOPE-2026-12-09-example-com"}), {"FI04"}),
        ("scope-ref-differs", _fixture_record(fm_over={"scope_ref": "SCOPE-2026-12-01-other-client"}), {"FI04"}),
        ("scope-item-impossible-date", _fixture_record({"scope_item": "SCOPE-2026-13-09-example-com, Targets item 1"},
                                                       fm_over={"scope_ref": "SCOPE-2026-13-09-example-com"}), {"FI04"}),
        ("rating-mismatch", _fixture_record({"likelihood": "low", "impact": "high"}), {"FI05"}),
        ("rating-no-label", _fixture_record({"rating": "high"}), {"FI05"}),
        ("rating-critical", _fixture_record({"rating": "critical (PROPOSED scheme, not adopted)"}), {"FI05"}),
        ("likelihood-out-of-set", _fixture_record({"likelihood": "very high"}), {"FI05"}),
        ("reason-is-level-word", _fixture_record({"likelihood_reason": "high"}), {"FI05"}),
        ("gap-level-but-rated", _fixture_record({"likelihood": "gap", "likelihood_reason": "gap"},
                                                gaps=gap_row.format(f="likelihood")), {"FI05"}),
        ("rating-gap-but-levels-set", _fixture_record({"rating": "gap"}, gaps=gap_row.format(f="rating")), {"FI05"}),
        ("evidence-short-hash", _fixture_record(evidence="| ev_id | path | sha256 | shows |\n|---|---|---|---|\n"
                                                "| EV-1 | ev/a.txt | abc123 | x |\n"), {"FI06"}),
        ("evidence-upper-hash", _fixture_record(evidence="| ev_id | path | sha256 | shows |\n|---|---|---|---|\n"
                                                f"| EV-1 | ev/a.txt | {_fixture_hex('ev1').upper()} | x |\n"), {"FI06"}),
        ("evidence-no-table", _fixture_record(evidence="The tester attached a capture.\n"), {"FI06"}),
        ("evidence-header-only", _fixture_record(evidence="| ev_id | path | sha256 | shows |\n|---|---|---|---|\n"), {"FI06"}),
        ("evidence-path-none", _fixture_record(evidence="| ev_id | path | sha256 | shows |\n|---|---|---|---|\n"
                                               f"| EV-1 | none | {_fixture_hex('ev1')} | x |\n"), {"FI06"}),
        ("evidence-table-in-comment", _fixture_record(evidence="<!--\n| ev_id | path | sha256 | shows |\n|---|---|---|---|\n"
                                                      f"| EV-1 | ev/a.txt | {_fixture_hex('ev1')} | x |\n-->\n"), {"FI06"}),
        ("evidence-table-outside-section", _fixture_record(
            evidence="See below.\n", extra="\n| ev_id | path | sha256 | shows |\n|---|---|---|---|\n"
                                          f"| EV-1 | ev/a.txt | {_fixture_hex('ev1')} | x |\n"), {"FI06"}),
        ("notes-ref-without-hash", _fixture_record({"notes_ref": "{KB}/Inbox/2026-12-12-t1-notes.md"}), {"FI07"}),
        ("notes-ref-hash-only", _fixture_record({"notes_ref": "sha256 " + _fixture_hex("notes")}), {"FI07"}),
        ("status-approved", _fixture_record({"finding_status": "approved"}), {"FI08"}),
        ("validation-confirmed", _fixture_record({"validation": "confirmed by tester"}), {"FI08"}),
        ("validated-while-draft", _fixture_record({"validation": "validated"}), {"FI08"}),
        ("validated-while-submitted", _fixture_record({"finding_status": "submitted to gate", "validation": "validated"}),
         {"FI08"}),
        ("accepted-without-gate-note", _fixture_record({"finding_status": "accepted"}), {"FI08"}),
        ("accepted-gate-note-without-hash", _fixture_record({"finding_status": "accepted",
                                                             "gate_note": "GATE-2026-12-15-v2-example-invoice-view"}), {"FI08"}),
        ("draft-with-gate-note", _fixture_record({"gate_note": gate}), {"FI08"}),
        ("visible-validated-comment-says-otherwise", _fixture_record(
            {"validation": "validated"}, add="<!-- - validation: tester-reported -->\n").replace(
            "- validation: validated\n", "- validation: validated\n"), {"FI08"}),
        ("date-in-future", _fixture_record({"date_observed": future}), {"FI09"}),
        ("date-in-words", _fixture_record({"date_observed": "last Tuesday"}), {"FI09"}),
        ("date-fullwidth-digits", _fixture_record({"date_observed": "".join(chr(0xFF10 + int(c)) for c in "2026") + "-12-01"}),
         {"FI09"}),
        ("date-impossible", _fixture_record({"date_observed": "2026-02-30"}), {"FI09"}),
        ("gap-without-row", _fixture_record({"date_observed": "gap"}), {"FI10"}),
        ("gap-in-never-gap-field", _fixture_record({"affected_asset": "gap"}, gaps=gap_row.format(f="affected_asset")),
         {"FI10"}),
        ("gap-row-not-asked", _fixture_record({"date_observed": "gap"},
                                              gaps="| date_observed | the notes do not say |  |\n"), {"FI10"}),
        ("secret-assignment", _fixture_record(desc="The tester logged in with " + pw_key + "=" + tok[:14] + " [notes L3]"),
         {"FI11"}),
        ("secret-colon-single-token", _fixture_record(desc="Seen. [notes L3]\n\n" + pw_key + ": " + tok[:12]), {"FI11"}),
        ("secret-private-key-header", _fixture_record(extra="\n" + key_header + "\n"), {"FI11"}),
        ("secret-high-entropy-run", _fixture_record(extra="\nkept for later " + tok + "\n"), {"FI11"}),
        ("secret-bearer-token", _fixture_record(extra="\nAuthorization: Bearer " + tok + "\n"), {"FI11"}),
        ("secret-in-comment", _fixture_record(extra="\n<!-- token: " + tok + " -->\n"), {"FI11"}),
        ("secret-jwt-shape", _fixture_record(extra="\nthe cookie held " + jwt + "\n"), {"FI11"}),
        ("secret-aws-key-shape", _fixture_record(extra="\nkey id " + aws + "\n"), {"FI11"}),
        ("payload-fence-info", _fixture_record(extra="\n" + fence + "payload\nredacted\n" + fence + "\n"), {"FI12"}),
        ("payload-fence-label-line", _fixture_record(extra="\n**Payload used:**\n\n" + fence + "text\nredacted\n" + fence + "\n"),
         {"FI12"}),
        ("exploit-tilde-fence", _fixture_record(extra="\n~~~exploit\nredacted\n~~~\n"), {"FI12"}),
        ("poc-fence-second-word", _fixture_record(extra="\n" + fence + "http poc\nredacted\n" + fence + "\n"), {"FI12"}),
        ("payload-fence-in-comment", _fixture_record(extra="\n<!--\n" + fence + "payload\nredacted\n" + fence + "\n-->\n"),
         {"FI12"}),
        ("zero-width-in-field", good.replace("customer invoice view", "customer" + zw + " invoice view"), {"FI00"}),
        ("homoglyph-in-field", good.replace("invoice view", "inv" + cyr_o + "ice view"), {"FI00"}),
        ("not-utf8", good.encode("utf-8").replace(b"invoice view", b"invoice \xe9 view"), {"FI00"}),
        ("front-matter-duplicate-key", good.replace("confidence: medium\n", "confidence: medium\nconfidence: high\n"), {"FI00"}),
        ("front-matter-unclosed", "---\nid: HTF-2026-12-14-x\n\n# x\n", {"FI00"}),
        ("secret-in-unreadable-file", _fixture_record(extra="\n" + pw_key + "=" + tok[:14] + "\n").replace(
            "invoice view", "invoice" + zw + " view"), {"FI00", "FI11"}),
        ("missing-file", None, {"FI00"}),
    ]
    warn_cases = [
        # (name, record text, WARN id expected): none of these may FAIL
        ("plain-fence-is-a-warn", _fixture_record(extra="\n" + fence + "\nstatus 200, body withheld\n" + fence + "\n"), "FI12"),
    ]
    notes = ("# tester notes, T-1\n\nApp: app.example.com, invoice view.\nSigned in as test customer A, "
             "asked for an invoice by number, got B's.\nSeen twice. Capture saved as response-summary-redacted.txt\n")
    screen_cases = [
        ("notes-clean", notes, set()),
        ("notes-with-assignment", notes + "\nlogin used " + pw_key + "=" + tok[:14] + "\n", {"FI11"}),
        ("notes-with-key-header", notes + "\n" + key_header + "\n", {"FI11"}),
        ("notes-with-payload-fence", notes + "\nPayload:\n" + fence + "\nredacted\n" + fence + "\n", {"FI12"}),
        ("notes-empty", "", {"FI00"}),
        ("notes-blank-lines-only", "\n \n\t\n", {"FI00"}),
        ("notes-zero-width", notes.replace("invoice view", "invoice" + zw + " view"), {"FI00"}),
        ("notes-not-utf8", notes.encode("utf-8").replace(b"Seen twice", b"Seen \xe9 twice"), {"FI00"}),
    ]
    argv_cases = [
        ("no-arguments", [], None),
        ("unknown-option", ["--strict", "r.md"], None),
        ("option-after-file", ["r.md", "--strict"], None),
        ("self-test-beside-a-file", ["--self-test", "r.md"], None),
        ("help-beside-a-file", ["-h", "r.md"], None),
        ("screen-without-file", ["--screen"], None),
        ("screen-then-self-test", ["--screen", "--self-test"], None),
        ("screen-not-first", ["n.md", "--screen"], None),
        ("one-record", ["r.md"], ("check", ["r.md"])),
        ("two-records", ["r.md", "s.md"], ("check", ["r.md", "s.md"])),
        ("screen-two", ["--screen", "n.md", "o.md"], ("screen", ["n.md", "o.md"])),
        ("self-test-alone", ["--self-test"], ("self-test", [])),
    ]
    tmp = Path(tempfile.mkdtemp(prefix="finding-check-selftest-"))
    wrong = 0
    total = 0

    def write_fixture(name, text):
        f = tmp / name
        if text is None:
            return f  # never written: the missing-file case
        if isinstance(text, bytes):
            f.write_bytes(text)
        else:
            f.write_text(text, encoding="utf-8")
        return f

    try:
        for name, argv, want in argv_cases:
            try:
                got = parse_args(argv)
            except Exception as e:  # a crash counts as wrong
                got = f"crash: {e.__class__.__name__}"
            ok = got == want
            if want is None:
                code, printed = _cli(argv)
                ok = ok and code == 2 and "FI0" not in printed and "FI1" not in printed
            wrong += not ok
            total += 1
            print(f"{'PASS' if ok else 'FAIL'} self-test argv {name}: expected {want!r}, got {got!r}")
        for name, text, expect in cases:
            f = write_fixture(f"{name}.md", text)
            try:
                got = {cid for level, cid, _ in check_record(f) if level == "FAIL"}
            except Exception as e:
                got = {f"crash: {e.__class__.__name__}"}
            ok = got == expect
            wrong += not ok
            total += 1
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected FAIL ids {sorted(expect)}, got {sorted(got)}")
        for name, text, warn_id in warn_cases:
            f = write_fixture(f"{name}.md", text)
            res = check_record(f)
            fails = sorted({c for level, c, _ in res if level == "FAIL"})
            warned = any(level == "WARN" and c == warn_id for level, c, _ in res)
            ok = warned and not fails
            wrong += not ok
            total += 1
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected WARN {warn_id} and no FAIL, "
                  f"got WARN {warned}, FAIL ids {fails}")
        for name, text, expect in screen_cases:
            f = write_fixture(f"screen-{name}.txt", text)
            try:
                got = {cid for level, cid, _ in screen(f) if level == "FAIL"}
            except Exception as e:
                got = {f"crash: {e.__class__.__name__}"}
            ok = got == expect
            wrong += not ok
            total += 1
            print(f"{'PASS' if ok else 'FAIL'} self-test screen {name}: expected FAIL ids {sorted(expect)}, got {sorted(got)}")
        # A secret is reported by line and kind, never by value, in either mode.
        leak_record = write_fixture("leak.md", _fixture_record(extra="\nAuthorization: Bearer " + tok + "\n"))
        leak_notes = write_fixture("leak-notes.txt", notes + "\n" + pw_key + "=" + tok[:14] + "\n")
        for name, mode, f, part in (("record", "check", leak_record, tok), ("notes", "screen", leak_notes, tok[:14])):
            code, printed = _cli(([] if mode == "check" else ["--screen"]) + [str(f)])
            ok = code >= 1 and "FAIL FI11" in printed and part not in printed
            wrong += not ok
            total += 1
            print(f"{'PASS' if ok else 'FAIL'} self-test {name} secret is not printed: exit {code}")
        # A run's exit code is its FAIL count.
        code, printed = _cli([str(tmp / "good.md"), str(tmp / "missing-title.md"), str(tmp / "empty-file.md")])
        ok = code == 2 and printed.strip().endswith("3 file(s) checked, 2 FAIL")
        wrong += not ok
        total += 1
        print(f"{'PASS' if ok else 'FAIL'} self-test exit code is the FAIL count: exit {code}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"self-test: {total} cases, {wrong} wrong")
    return wrong


def _cli(argv):
    """Run main() as the command line would: -> (exit code, printed text)."""
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            main(argv)
        return 0, buf.getvalue()
    except SystemExit as e:
        return (e.code if isinstance(e.code, int) else 1), buf.getvalue()


USAGE = "usage: finding_check.py RECORD.md [RECORD.md ...] | --screen NOTES [NOTES ...] | --self-test | -h"


def parse_args(args):
    """-> (mode, files) or None for a usage error (exit 2). Nothing is read here."""
    args = list(args)
    if args == ["--self-test"]:
        return ("self-test", [])
    if args in (["-h"], ["--help"]):
        return ("help", [])
    if args[:1] == ["--screen"]:
        rest = args[1:]
        if not rest or any(a.startswith("-") for a in rest):
            return None
        return ("screen", rest)
    if not args or any(a.startswith("-") for a in args):
        return None
    return ("check", args)


def main(argv=None):
    parsed = parse_args(sys.argv[1:] if argv is None else argv)
    if parsed is None:
        print(USAGE, file=sys.stderr)
        sys.exit(2)
    mode, files = parsed
    if mode == "self-test":
        sys.exit(min(self_test(), 100))
    if mode == "help":
        print(__doc__)
        sys.exit(0)
    sys.exit(min(run(mode, files), 100))


if __name__ == "__main__":
    main()
