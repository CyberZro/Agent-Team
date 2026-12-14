#!/usr/bin/env python3
"""Lint the artifacts of Dale's recon-plan skill: a plan, a scope amendment draft, an asset input.
PROPOSED pack lint, form only.

    python3 -I -B scripts/recon_plan_lint.py FILE [FILE ...]
    python3 -I -B scripts/recon_plan_lint.py --self-test

The kind of each file comes from its front-matter id: REC-YYYY-MM-DD-<slug>-recon-plan,
REC-YYYY-MM-DD-<slug>-scope-amendment-draft or REC-YYYY-MM-DD-<slug>-asset-input. A file of
any other kind is a FAIL: nothing in it was checked (H4).

Every file is read with the pack's shared strict reader (the packtext block below, a
byte-for-byte copy of _tools/packtext.py): a file that is not UTF-8, holds a hidden or
line-breaking character, or a word that mixes scripts (a Cyrillic letter in `no`), is
unreadable. HTML comments are blanked before any table is read, so a hidden row never counts.
Tables are pipe tables with a delimiter row; a quote marker or indent before them does not hide
them. A cell is compared after its emphasis and backticks are dropped and it is case-folded;
`\\|` inside a cell is a literal pipe, so `no \\| yes` is not `no`.

Checks (FAIL unless marked WARN):
  RP00 the file reads as strict text and its front matter parses
  RP01 id is REC-YYYY-MM-DD-<slug>-<kind> with ASCII digits and a real date, and the kind is
       recon-plan, scope-amendment-draft or asset-input
  RP02 scope_ref is a SCOPE-YYYY-MM-DD-slug id with a real date, in the front matter or on a
       visible body line. This skill needs a signed scope: `none - <why>` is a FAIL.
  RP03 signoff is `pending Hank Hood` or `pending Hood countersign`. WARN only for the one signed
       shape `countersigned by Hank Hood, tNNu`; anything else FAILs (the artifact_lint A08 rule)
 A plan:
  RP04 a Scope items table (columns item, identifier) has at least one row; each item is S and
       digits, used once; each identifier is filled, used once and holds no wildcard
  RP05 source rows exist: at least one table with a source_class column, outside code fences,
       with every required column exactly once (row, scope_item, source_class, service, yields,
       record_types, mode, touches_target, executor, scope_status) and at least one row; each row
       has as many cells as the header; row ids are R and digits, used once. A line that names
       source_class but is not the header of such a table (in a code fence, or with no
       delimiter row) FAILs: a reader would see a source row the lint did not read.
       Every source table in the file is checked, under any heading.
  RP06 source_class is one of ct-log, passive-dns, rdap-whois, search-engine, code-hosting,
       asn-routing
  RP07 touches_target is exactly `no`
  RP08 executor is exactly `human`
  RP09 scope_item names one or more items of the Scope items table, and nothing else
  RP10 no source row is marked active or intrusive: mode is exactly `passive`, and no cell holds
       the word active, intrusive or human_only
  RP11 record_types is `none`, or record types from A, AAAA, CNAME, MX, NS, TXT, CAA
  RP12 no cell of a source row holds a URL (`://`): a plan names source classes, never a request
  RP13 scope_status is `named` or `proposed`. WARN for each `proposed` row: it is a scope
       question for Hood, and a person reads it.
  RP14 a Dangling DNS candidates section exists and is not empty (`none` when there is none)
  RP15 every candidate is a table row with the required columns (cand, name, record_type,
       points_to, service_class, passive_signal, confidence, status, evidence, sha256,
       next_step); status is exactly `candidate`; confidence is low or medium, never high;
       record_type is CNAME, NS or MX; sha256 is 64 hex; name is a Scope items identifier.
       Any table in a plan with a status or points_to column is read as a candidate table.
       A section without such a table must read `none`.
  RP16 the Dangling DNS candidates section claims no confirmation: confirmed, verified,
       vulnerable, exploitable, taken over or hijacked FAIL ("never confirmed", "not
       confirmed", "not yet confirmed", "never verified" and "not verified" are allowed)
  RP17 hosting class and ASN: a plan has a table with columns item, hosting_class, asn, source,
       evidence, sha256 and confidence, with at least one row naming a Scope items item; in
       every table of any kind with these columns, hosting_class is cloud, cdn, saas,
       self-hosted or unknown, asn is AS and 1 to 10 digits or `unknown`, and sha256 is 64 hex
       unless evidence is `none`
 A scope amendment draft:
  RP18 a Sightings table (columns sighting, name, seen_in, evidence, sha256, proposed_action,
       status) has at least one row; sighting ids are X and digits, used once; name is filled;
       status is exactly `proposed`; proposed_action is propose-add, propose-exclude or
       ask-client; sha256 is 64 hex
  RP19 every sighting has at least one Ownership evidence row (columns sighting, claim, against,
       source_class, evidence, sha256, confidence); each row names a known sighting; claim is
       filled; source_class is one of the six or client-document; sha256 is 64 hex; confidence
       is low, medium or high
  RP20 a sighting is never a target: no table in the draft has a touches_target, executor or
       mode column, and no visible cell or line gives in_scope as anything but `no`
 An asset input:
  RP21 a Fields table (columns field, value, confidence, source, evidence, sha256) gives each of
       type, identifier, in_scope, client_side_owner, ai_specific_surface, hosting_class and asn
       exactly once; value is filled; `not recorded` goes with confidence n/a and `none` in
       evidence and sha256, any other value with confidence high, medium or low, a filled source
       and a 64-hex sha256; type is one of the asset-record types; in_scope is `yes` (an
       out-of-scope sighting goes in a scope amendment draft); hosting_class and asn take the
       RP17 values
  RP22 a visible body line `recon:` cites the REC- id and the 64-hex sha256 of the recon the
       input was drawn from
 Any file:
  RP23 WARN: a <placeholder> is still in the file

Standard library only. Read-only: it reads only the files named on the command line and writes
only inside a temporary directory during --self-test. No network, no subprocess. One line per
finding: `PASS|WARN|FAIL <check-id> <file>: <detail>`. Exit code = FAIL count, capped at 100
(_meta/schema.md, section 4). A usage error (no file, an unknown option, --self-test or -h beside
anything else) exits 2 and checks nothing.

Limits: a pass means the pieces are in place. It does not prove a row is true, that a source is
in the scope record, that a sha256 matches a file, or that nothing was looked up: a person reads
the plan against the scope record, and the three-part proof (rule R17) covers contact.
"""
import contextlib
import io
import re
import shutil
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

USAGE = "usage: recon_plan_lint.py FILE [FILE ...] | --self-test | -h"

KINDS = ("recon-plan", "scope-amendment-draft", "asset-input")
REC_ID = re.compile(r"^REC-([0-9]{4}-[0-9]{2}-[0-9]{2})-([a-z0-9]+(?:-[a-z0-9]+)*)$", re.A)
SCOPE_ID = re.compile(r"^SCOPE-([0-9]{4}-[0-9]{2}-[0-9]{2})-[a-z0-9]+(?:-[a-z0-9]+)*$", re.A)
HEX64 = re.compile(r"^[0-9a-f]{64}$", re.A)
HEX64_IN = re.compile(r"(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])", re.A)
REC_IN = re.compile(r"(?<![A-Za-z0-9-])REC-[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9]+(?:-[a-z0-9]+)*", re.A)
HEADING = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*$")
CLOSING_HASHES = re.compile(r"(?:^|[ \t]+)#+$")
FENCE_OPEN = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
FENCE_CLOSE = re.compile(r"^ {0,3}(`{3,}|~{3,})[ \t]*$")
DELIM = re.compile(r"^\|?[ \t]*:?-+:?[ \t]*(?:\|[ \t]*:?-+:?[ \t]*)*\|?[ \t]*$")
QUOTE_PREFIX = re.compile(r"^[ \t]*(?:>[ \t]?)*[ \t]*")
PLACEHOLDER = re.compile(r"<(?!!--)[^<>\n]{1,80}>")
ITEM_ID = re.compile(r"^s[0-9]{1,3}$", re.A)
ROW_ID = re.compile(r"^r[0-9]{1,3}$", re.A)
SIGHT_ID = re.compile(r"^x[0-9]{1,3}$", re.A)
ASN = re.compile(r"^as[0-9]{1,10}$", re.A)
TIER_WORD = re.compile(r"(?<![a-z0-9_-])(active|intrusive|human[_ -]only)(?![a-z0-9_-])")
CLAIM_WORD = re.compile(r"(?<![a-z0-9_-])(confirmed|verified|vulnerable|exploitable|taken over|hijacked)(?![a-z0-9_-])")
CLAIM_ALLOWED = re.compile(r"(?<![a-z0-9_-])(?:never|not yet|not)[ \t]+(?:confirmed|verified)(?![a-z0-9_-])")

SOURCE_CLASSES = ("ct-log", "passive-dns", "rdap-whois", "search-engine", "code-hosting", "asn-routing")
RECORD_TYPES = ("a", "aaaa", "cname", "mx", "ns", "txt", "caa")
HOSTING = ("cloud", "cdn", "saas", "self-hosted", "unknown")
SOURCE_COLS = ("row", "scope_item", "source_class", "service", "yields", "record_types", "mode", "touches_target",
               "executor", "scope_status")
CAND_COLS = ("cand", "name", "record_type", "points_to", "service_class", "passive_signal", "confidence", "status",
             "evidence", "sha256", "next_step")
HOST_COLS = ("item", "hosting_class", "asn", "source", "evidence", "sha256", "confidence")
SIGHT_COLS = ("sighting", "name", "seen_in", "evidence", "sha256", "proposed_action", "status")
OWN_COLS = ("sighting", "claim", "against", "source_class", "evidence", "sha256", "confidence")
FIELD_COLS = ("field", "value", "confidence", "source", "evidence", "sha256")
ASSET_FIELDS = ("type", "identifier", "in_scope", "client_side_owner", "ai_specific_surface", "hosting_class", "asn")
ASSET_TYPES = ("host", "domain", "application", "model endpoint", "mcp server", "agent surface", "data store",
               "repository", "other")
ACTIONS = ("propose-add", "propose-exclude", "ask-client")
NO_VALUE = "not recorded"


def strip_marks(cell):
    """A cell without the emphasis and backticks around it. Nothing else changes."""
    v = (cell or "").strip()
    changed = True
    while changed and v:
        changed = False
        for w in ("**", "__", "`", "*", "_"):
            if len(v) >= 2 * len(w) and v.startswith(w) and v.endswith(w):
                v = v[len(w):-len(w)].strip()
                changed = True
    return v


def norm(cell):
    """A cell as compared: marks dropped, NFKC, case-folded, spaces collapsed."""
    return pt_fold(strip_marks(cell))


def col_name(cell):
    return re.sub(r"[ \t-]+", "_", norm(cell))


def split_cells(line):
    """-> the cells of one pipe-table line. `\\|` is a literal pipe inside a cell."""
    s = QUOTE_PREFIX.sub("", line).strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    cells, cur, i = [], [], 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s) and s[i + 1] == "|":
            cur.append("|")
            i += 2
            continue
        if s[i] == "|":
            cells.append("".join(cur).strip())
            cur = []
        else:
            cur.append(s[i])
        i += 1
    cells.append("".join(cur).strip())
    return cells


def fence_flags(lines):
    """-> one bool per line: True for a line that opens, sits inside or closes a code fence."""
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
    m = HEADING.match(line)
    if not m:
        return None
    return len(m.group(1)), CLOSING_HASHES.sub("", (m.group(2) or "").strip()).strip()


class Doc:
    """The body of one file, with comments blanked: sections, tables and visible lines."""

    def __init__(self, body_lines):
        self.lines = body_lines
        self.fenced = fence_flags(body_lines)
        self.section_of = []
        cur = ""
        for line, f in zip(body_lines, self.fenced):
            h = None if f else heading_of(line)
            if h and 2 <= h[0] <= 4:
                cur = pt_fold(h[1].strip("*_` \t"))
            elif h and h[0] == 1:
                cur = ""
            self.section_of.append(cur)
        self.tables = []      # dicts: section, cols (list), rows (list of (line no, cells)), header_line
        self.header_lines = set()
        i, n = 0, len(body_lines)
        while i < n - 1:
            line, nxt = body_lines[i], body_lines[i + 1]
            if (not self.fenced[i] and not self.fenced[i + 1] and "|" in line
                    and DELIM.match(QUOTE_PREFIX.sub("", nxt).strip()) and "|" in nxt):
                cols = [col_name(c) for c in split_cells(line)]
                t = {"section": self.section_of[i], "cols": cols, "rows": [], "line": i + 1}
                self.header_lines.add(i)
                j = i + 2
                while j < n and not self.fenced[j] and "|" in body_lines[j] and QUOTE_PREFIX.sub("", body_lines[j]).strip():
                    t["rows"].append((j + 1, split_cells(body_lines[j])))
                    j += 1
                self.tables.append(t)
                i = j
            else:
                i += 1

    def visible(self):
        return [ln for ln, f in zip(self.lines, self.fenced) if not f]

    def section_text(self, prefix):
        """-> (found, text) of every level 2 to 4 section whose heading starts with `prefix`."""
        p = pt_fold(prefix)
        found, out = False, []
        for idx, (line, sec) in enumerate(zip(self.lines, self.section_of)):
            if not sec.startswith(p):
                continue
            h = None if self.fenced[idx] else heading_of(line)
            if h and 2 <= h[0] <= 4:
                found = True
                continue
            out.append(line)
        return found, "\n".join(out)

    def with_col(self, col):
        return [t for t in self.tables if col in t["cols"]]


def has_visible(text):
    return any(ch.isalnum() and not pt_is_hidden(ch) for ch in text or "")


def get(t, cells, col):
    """The normalised cell of `col` in a row; a row short of cells reads as empty."""
    k = t["cols"].index(col)
    return norm(cells[k]) if k < len(cells) else ""


def raw(t, cells, col):
    k = t["cols"].index(col)
    return cells[k].strip() if k < len(cells) else ""


def host_name(v):
    return norm(v).rstrip(".")


def shape_problems(t, required):
    """-> list of problems with a table's columns and row shape."""
    probs = []
    missing = [c for c in required if c not in t["cols"]]
    if missing:
        probs.append(f"table at body line {t['line']} lacks column(s) {', '.join(missing)}")
    dup = sorted({c for c in t["cols"] if t["cols"].count(c) > 1 and c})
    if dup:
        probs.append(f"table at body line {t['line']} gives column(s) {', '.join(dup)} twice")
    for ln, cells in t["rows"]:
        if len(cells) != len(t["cols"]):
            probs.append(f"row at body line {ln} has {len(cells)} cells for {len(t['cols'])} columns")
    return probs


def add(out, cid, problems, ok_detail, level="FAIL"):
    if problems:
        for p in problems[:8]:
            out.append((level, cid, p))
        if len(problems) > 8:
            out.append((level, cid, f"... and {len(problems) - 8} more"))
    else:
        out.append(("PASS", cid, ok_detail))


def check_signoff(value):
    s = (value or "").strip()
    if PT_PENDING.match(s):
        return "PASS", "signoff is pending Hood"
    m = PT_HOOD_SIGNED.match(s)
    if m:
        return "WARN", (f"signoff is the one signed shape and cites {m.group(1)}. An id in a file is a claim: "
                        "a person must read that message in chat.")
    return "FAIL", ("signoff must be exactly `pending Hank Hood` (or `pending Hood countersign`); the only other value "
                    "accepted, as a WARN, is `countersigned by Hank Hood, tNNu`")


def hosting_problems(doc, items=None):
    """RP17 for every table with hosting_class or asn columns. -> (problems, tables seen, rows seen)."""
    probs, seen_t, seen_r = [], 0, 0
    for t in doc.tables:
        if "hosting_class" not in t["cols"] and "asn" not in t["cols"]:
            continue
        seen_t += 1
        if items is not None:
            probs += shape_problems(t, HOST_COLS)
        for ln, cells in t["rows"]:
            seen_r += 1
            if "hosting_class" in t["cols"] and get(t, cells, "hosting_class") not in HOSTING:
                probs.append(f"body line {ln}: hosting_class `{raw(t, cells, 'hosting_class')}` is not one of {', '.join(HOSTING)}")
            if "asn" in t["cols"]:
                a = get(t, cells, "asn")
                if a != "unknown" and not ASN.match(a):
                    probs.append(f"body line {ln}: asn `{raw(t, cells, 'asn')}` is not AS and digits, or unknown")
            if "sha256" in t["cols"] and "evidence" in t["cols"] and get(t, cells, "evidence") != "none":
                if not HEX64.match(get(t, cells, "sha256")):
                    probs.append(f"body line {ln}: evidence is cited but sha256 is not 64 hex")
            if items is not None and "item" in t["cols"] and get(t, cells, "item") not in items:
                probs.append(f"body line {ln}: item `{raw(t, cells, 'item')}` is not in the Scope items table")
    return probs, seen_t, seen_r


def check_plan(doc, out):
    # RP04 scope items
    probs, items, idents = [], {}, set()
    st = [t for t in doc.tables if "item" in t["cols"] and "identifier" in t["cols"]]
    if not st or not any(t["rows"] for t in st):
        probs.append("no Scope items table (columns item, identifier) with a row")
    for t in st:
        probs += shape_problems(t, ("item", "identifier"))
        for ln, cells in t["rows"]:
            it, ident = get(t, cells, "item"), host_name(get(t, cells, "identifier"))
            if not ITEM_ID.match(it):
                probs.append(f"body line {ln}: item `{raw(t, cells, 'item')}` is not S and digits")
            elif it in items:
                probs.append(f"body line {ln}: item {it.upper()} is used twice")
            if not has_visible(ident):
                probs.append(f"body line {ln}: identifier is empty")
            elif "*" in ident:
                probs.append(f"body line {ln}: identifier `{raw(t, cells, 'identifier')}` holds a wildcard; scope names exact targets")
            elif ident in idents:
                probs.append(f"body line {ln}: identifier `{raw(t, cells, 'identifier')}` is listed twice")
            if ITEM_ID.match(it) and it not in items:
                items[it] = ident
            idents.add(ident)
    add(out, "RP04", probs, f"{len(items)} scope item(s)")

    # RP05 source tables, and source headers the lint would not read
    src = doc.with_col("source_class")  # in a plan, every table with a source_class column is a source table
    probs, rows, seen_ids = [], [], set()
    for t in src:
        probs += shape_problems(t, SOURCE_COLS)
    for idx, line in enumerate(doc.lines):
        if idx in doc.header_lines or "|" not in line:
            continue
        if re.search(r"(?<![a-z0-9_])source[_ ]class(?![a-z0-9_])", pt_fold(line)):
            where = "in a code fence" if doc.fenced[idx] else "with no delimiter row under it"
            probs.append(f"body line {idx + 1}: a source_class header {where} is not read as a table; write it as one")
    shaped = [t for t in src if not shape_problems(t, SOURCE_COLS)]
    for t in shaped:
        for ln, cells in t["rows"]:
            rid = get(t, cells, "row")
            if not ROW_ID.match(rid):
                probs.append(f"body line {ln}: row id `{raw(t, cells, 'row')}` is not R and digits")
            elif rid in seen_ids:
                probs.append(f"body line {ln}: row id {rid.upper()} is used twice")
            seen_ids.add(rid)
            rows.append((t, ln, cells))
    if not src:
        probs.append("no source table: a table with columns " + ", ".join(SOURCE_COLS))
    elif not any(t["rows"] for t in src):
        probs.append("the source table has no rows: a plan that plans nothing checks nothing")
    add(out, "RP05", probs, f"{len(rows)} source row(s) in {len(src)} table(s)")

    def per_row(cid, test, ok):
        p = []
        for t, ln, cells in rows:
            msg = test(t, cells)
            if msg:
                p.append(f"body line {ln} ({raw(t, cells, 'row') or 'no id'}): {msg}")
        if rows:
            add(out, cid, p, ok)

    per_row("RP06", lambda t, c: None if get(t, c, "source_class") in SOURCE_CLASSES else
            f"source_class `{raw(t, c, 'source_class')}` is not one of {', '.join(SOURCE_CLASSES)}",
            "every source_class is an allowed passive class")
    per_row("RP07", lambda t, c: None if get(t, c, "touches_target") == "no" else
            f"touches_target is `{raw(t, c, 'touches_target')}`, not exactly `no`", "touches_target is no on every row")
    per_row("RP08", lambda t, c: None if get(t, c, "executor") == "human" else
            f"executor is `{raw(t, c, 'executor')}`, not exactly `human`", "executor is human on every row")

    def scope_item_test(t, c):
        refs = [r.strip() for r in re.split(r"[,;]", get(t, c, "scope_item"))]
        if not any(refs) or any(r not in items for r in refs):
            return f"scope_item `{raw(t, c, 'scope_item')}` does not name only items of the Scope items table"
        return None
    per_row("RP09", scope_item_test, "every row cites a scope item")

    def tier_test(t, c):
        if get(t, c, "mode") != "passive":
            return f"mode is `{raw(t, c, 'mode')}`, not `passive`"
        for cell in c:
            m = TIER_WORD.search(norm(cell))
            if m:
                return f"a cell says `{m.group(1)}`: no source row is active or intrusive"
        return None
    per_row("RP10", tier_test, "no row is active or intrusive")

    def rt_test(t, c):
        toks = [x.strip() for x in re.split(r"[,; ]+", get(t, c, "record_types")) if x.strip()]
        if toks == ["none"] or (toks and all(x in RECORD_TYPES for x in toks)):
            return None
        return f"record_types `{raw(t, c, 'record_types')}` is not `none` or types from A, AAAA, CNAME, MX, NS, TXT, CAA"
    per_row("RP11", rt_test, "record types are valid")
    per_row("RP12", lambda t, c: "a cell holds a URL: name the source class, never a request"
            if any("://" in x for x in c) else None, "no URL in a source row")
    per_row("RP13", lambda t, c: None if get(t, c, "scope_status") in ("named", "proposed") else
            f"scope_status `{raw(t, c, 'scope_status')}` is not named or proposed", "scope_status is named or proposed")
    for t, ln, cells in rows:
        if get(t, cells, "scope_status") == "proposed":
            out.append(("WARN", "RP13", f"body line {ln} ({raw(t, cells, 'row')}): source not named in the scope record; "
                                        "a scope question for Hood, not a choice"))

    # RP14 to RP16 dangling candidates
    found, text = doc.section_text("dangling")
    if not found:
        out.append(("FAIL", "RP14", "no Dangling DNS candidates section (write `none` in it when there is none)"))
    elif not has_visible(text):
        out.append(("FAIL", "RP14", "the Dangling DNS candidates section is empty; write `none` where a reader can see it"))
    else:
        out.append(("PASS", "RP14", "Dangling DNS candidates section present"))
    probs, n_cand = [], 0
    ctabs = [t for t in doc.tables if t["section"].startswith("dangling") or "status" in t["cols"] or "points_to" in t["cols"]]
    for t in ctabs:
        probs += shape_problems(t, CAND_COLS)
        for ln, cells in t["rows"]:
            n_cand += 1
            if "status" in t["cols"] and get(t, cells, "status") != "candidate":
                probs.append(f"body line {ln}: status `{raw(t, cells, 'status')}` is not exactly `candidate`")
            if shape_problems(t, CAND_COLS):
                continue
            if get(t, cells, "confidence") not in ("low", "medium"):
                probs.append(f"body line {ln}: confidence `{raw(t, cells, 'confidence')}` is not low or medium; passive data "
                             "never makes a dangling record high")
            if get(t, cells, "record_type") not in ("cname", "ns", "mx"):
                probs.append(f"body line {ln}: record_type `{raw(t, cells, 'record_type')}` is not CNAME, NS or MX")
            if not HEX64.match(get(t, cells, "sha256")):
                probs.append(f"body line {ln}: sha256 is not 64 hex")
            if host_name(get(t, cells, "name")) not in set(items.values()):
                probs.append(f"body line {ln}: name `{raw(t, cells, 'name')}` is not a Scope items identifier; an out-of-scope "
                             "name is a sighting for the scope amendment draft")
    if found and has_visible(text) and not any(t["section"].startswith("dangling") for t in ctabs):
        first = next((ln for ln in text.split("\n") if has_visible(ln)), "")
        if not norm(first).startswith("none"):
            probs.append("the section has no candidate table and does not read `none`")
    if found or ctabs:
        add(out, "RP15", probs, f"{n_cand} candidate row(s), each a candidate")
    if found:
        folded = CLAIM_ALLOWED.sub(" ", pt_fold(text))
        claims = sorted({m.group(1) for m in CLAIM_WORD.finditer(folded)})
        add(out, "RP16", [f"the section says `{c}`: a passive candidate is never confirmed" for c in claims],
            "no confirmation is claimed")

    # RP17 hosting class and ASN
    probs, seen_t, seen_r = hosting_problems(doc, items)
    if not seen_t or not seen_r:
        probs.insert(0, "no Hosting and ownership table (columns " + ", ".join(HOST_COLS) + ") with a row")
    add(out, "RP17", probs, f"{seen_r} hosting row(s)")


def check_amend(doc, out):
    st = [t for t in doc.tables if "sighting" in t["cols"] and "proposed_action" in t["cols"]]
    probs, ids = [], set()
    for t in st:
        probs += shape_problems(t, SIGHT_COLS)
        for ln, cells in t["rows"]:
            sid = get(t, cells, "sighting")
            if not SIGHT_ID.match(sid):
                probs.append(f"body line {ln}: sighting id `{raw(t, cells, 'sighting')}` is not X and digits")
            elif sid in ids:
                probs.append(f"body line {ln}: sighting {sid.upper()} is used twice")
            else:
                ids.add(sid)
            if shape_problems(t, SIGHT_COLS):
                continue
            if not has_visible(get(t, cells, "name")):
                probs.append(f"body line {ln}: name is empty")
            if get(t, cells, "status") != "proposed":
                probs.append(f"body line {ln}: status `{raw(t, cells, 'status')}` is not exactly `proposed`")
            if get(t, cells, "proposed_action") not in ACTIONS:
                probs.append(f"body line {ln}: proposed_action `{raw(t, cells, 'proposed_action')}` is not one of {', '.join(ACTIONS)}")
            if not HEX64.match(get(t, cells, "sha256")):
                probs.append(f"body line {ln}: sha256 is not 64 hex")
    if not st or not any(t["rows"] for t in st):
        probs.insert(0, "no Sightings table (columns " + ", ".join(SIGHT_COLS) + ") with a row")
    add(out, "RP18", probs, f"{len(ids)} sighting(s), each proposed")

    ot = [t for t in doc.tables if "sighting" in t["cols"] and "claim" in t["cols"]]
    probs, covered = [], set()
    for t in ot:
        probs += shape_problems(t, OWN_COLS)
        if shape_problems(t, OWN_COLS):
            continue
        for ln, cells in t["rows"]:
            sid = get(t, cells, "sighting")
            if sid not in ids:
                probs.append(f"body line {ln}: ownership row names `{raw(t, cells, 'sighting')}`, not a sighting in the table")
            covered.add(sid)
            if not has_visible(get(t, cells, "claim")):
                probs.append(f"body line {ln}: claim is empty")
            if get(t, cells, "source_class") not in SOURCE_CLASSES + ("client-document",):
                probs.append(f"body line {ln}: source_class `{raw(t, cells, 'source_class')}` is not a passive class or "
                             "client-document")
            if not HEX64.match(get(t, cells, "sha256")):
                probs.append(f"body line {ln}: sha256 is not 64 hex")
            if get(t, cells, "confidence") not in ("low", "medium", "high"):
                probs.append(f"body line {ln}: confidence `{raw(t, cells, 'confidence')}` is not low, medium or high")
    lacking = sorted(ids - covered)
    if lacking:
        probs.append(f"sighting(s) {', '.join(x.upper() for x in lacking)} have no ownership evidence row")
    if not ot:
        probs.insert(0, "no Ownership evidence table (columns " + ", ".join(OWN_COLS) + ")")
    add(out, "RP19", probs, "every sighting has ownership evidence")

    probs = []
    for t in doc.tables:
        bad = [c for c in ("touches_target", "executor", "mode") if c in t["cols"]]
        if bad:
            probs.append(f"table at body line {t['line']} has column(s) {', '.join(bad)}: a sighting gets no collection plan")
        if "in_scope" in t["cols"]:
            for ln, cells in t["rows"]:
                if get(t, cells, "in_scope") != "no":
                    probs.append(f"body line {ln}: in_scope is `{raw(t, cells, 'in_scope')}`; a sighting is never in scope here")
    for idx, line in enumerate(doc.lines):
        if doc.fenced[idx] or idx in doc.header_lines:
            continue
        kv = pt_md_kv(line)
        if kv and kv[0] == "in_scope" and norm(kv[1]) != "no":
            probs.append(f"body line {idx + 1}: in_scope is `{kv[1]}`; a sighting is never in scope here")
    add(out, "RP20", probs, "no sighting is treated as a target")


def check_asset(doc, body_kv, out):
    ft = [t for t in doc.tables if "field" in t["cols"] and "value" in t["cols"]]
    probs, seen = [], {}
    for t in ft:
        probs += shape_problems(t, FIELD_COLS)
        if shape_problems(t, FIELD_COLS):
            continue
        for ln, cells in t["rows"]:
            f = col_name(raw(t, cells, "field"))
            if f in seen:
                probs.append(f"body line {ln}: field {f} is given twice")
                continue
            seen[f] = True
            v, c = get(t, cells, "value"), get(t, cells, "confidence")
            src, ev, h = get(t, cells, "source"), get(t, cells, "evidence"), get(t, cells, "sha256")
            empty_ok = (NO_VALUE, "unknown") if f in ("hosting_class", "asn") else (NO_VALUE,)
            if not has_visible(v):
                probs.append(f"body line {ln}: {f} has no value; write `not recorded`")
                continue
            if v in empty_ok:
                if c != "n/a" or ev != "none" or h != "none":
                    probs.append(f"body line {ln}: {f} is `{v}`: confidence n/a, evidence none and sha256 none")
                continue
            if c not in ("high", "medium", "low"):
                probs.append(f"body line {ln}: {f} confidence `{raw(t, cells, 'confidence')}` is not high, medium or low")
            if not has_visible(src) or src == "none":
                probs.append(f"body line {ln}: {f} names no source")
            if not HEX64.match(h):
                probs.append(f"body line {ln}: {f} sha256 is not 64 hex")
            if f == "type" and v not in ASSET_TYPES:
                probs.append(f"body line {ln}: type `{v}` is not one of the asset-record types")
            if f == "in_scope" and v != "yes":
                probs.append(f"body line {ln}: in_scope is `{v}`; an out-of-scope sighting goes in a scope amendment draft")
            if f == "hosting_class" and v not in HOSTING:
                probs.append(f"body line {ln}: hosting_class `{v}` is not one of {', '.join(HOSTING)}")
            if f == "asn" and not ASN.match(v):
                probs.append(f"body line {ln}: asn `{v}` is not AS and digits, or unknown")
    missing = [f for f in ASSET_FIELDS if f not in seen]
    if not ft:
        probs.insert(0, "no Fields table (columns " + ", ".join(FIELD_COLS) + ")")
    elif missing:
        probs.append(f"field(s) missing: {', '.join(missing)}")
    add(out, "RP21", probs, "every asset field is given once, with confidence and source")

    rec = [v for k, v in body_kv if k == "recon"]
    ok = any(REC_IN.search(v) and HEX64_IN.search(v) for v in rec)
    out.append(("PASS", "RP22", "the recon the input draws on is cited by id and sha256") if ok else
               ("FAIL", "RP22", "no visible `recon:` line citing a REC- id and a 64-hex sha256"))


def findings(path):
    """-> list of (level, check_id, detail) for one file."""
    text, err = pt_read(path)
    if err is not None:
        return [("FAIL", "RP00", f"the file is not plain readable text: {err}")]
    fm, body_start, err = pt_front_matter(text)
    if fm is None:
        return [("FAIL", "RP00", err)]
    out = [("PASS", "RP00", "strict text; front matter parses")]

    rid = fm.get("id", "")
    m = REC_ID.match(rid)
    kind = next((k for k in KINDS if m and m.group(2).endswith("-" + k)), None)
    if not m or kind is None:
        out.append(("FAIL", "RP01", f"id `{rid}` is not REC-YYYY-MM-DD-<slug>-<kind> with a kind of "
                                    f"{', '.join(KINDS)}: nothing else in the file was checked"))
        return out
    if pt_date(m.group(1)) is None:
        out.append(("FAIL", "RP01", f"id `{rid}`: {m.group(1)} is not a real date"))
        return out
    out.append(("PASS", "RP01", f"id {rid} ({kind})"))

    lines = text.split("\n")
    body = pt_strip_comments("\n".join(lines[body_start:])).split("\n")
    doc = Doc(body)
    body_kv = [kv for kv in (pt_md_kv(ln) for ln in doc.visible()) if kv]

    ref = strip_marks(fm.get("scope_ref") or next((v for k, v in body_kv if k == "scope_ref"), ""))
    sm = SCOPE_ID.match(ref)
    if sm and pt_date(sm.group(1)) is not None:
        out.append(("PASS", "RP02", f"scope_ref {ref}"))
    else:
        out.append(("FAIL", "RP02", "scope_ref is missing or not a SCOPE-YYYY-MM-DD-slug id with a real date; this "
                                    "skill needs a signed scope (text in an HTML comment does not count)"))

    if "signoff" not in fm:
        out.append(("FAIL", "RP03", "signoff is missing"))
    else:
        level, detail = check_signoff(fm["signoff"])
        out.append((level, "RP03", detail))

    if kind == "recon-plan":
        check_plan(doc, out)
    elif kind == "scope-amendment-draft":
        check_amend(doc, out)
    else:
        check_asset(doc, body_kv, out)
    if kind != "recon-plan":
        probs, _, _ = hosting_problems(doc)
        if probs:
            add(out, "RP17", probs, "")

    left = PLACEHOLDER.findall(text)
    if left:
        out.append(("WARN", "RP23", f"{len(left)} template placeholder(s) left, first: {left[0]}"))
    return out



def run(paths):
    fails = 0
    for p in paths:
        try:
            res = findings(p)
        except Exception as e:  # an error nobody foresaw FAILs this file, and the run goes on
            res = [("FAIL", "RP00", f"lint error {e.__class__.__name__}: the file was not checked")]
        for level, cid, detail in res:
            print(f"{level} {cid} {p}: {detail}")
            fails += level == "FAIL"
    print(f"{len(paths)} file(s) checked, {fails} FAIL")
    return fails


# ---------------------------------------------------------------- self-test fixtures (fictional)
H = "ab" * 32
FM = """---
id: {id}
title: "{title}"
version: "1"
status: draft
timestamp: "2020-01-02T20:14:07-06:00"
author_bot: Dale Gribble
source: "SCOPE-2020-01-01-test-example-com; REC-2020-01-01-example-com-delta"
evidence: "evidence/2020-01-01-example-com/ SHA256SUMS sha256 {h}"
confidence: medium
classification: fixture
supersedes: null
signoff: pending Hank Hood
scope_ref: SCOPE-2020-01-01-test-example-com
---
"""
SRC_HEAD = ("| row | scope_item | source_class | service | yields | record_types | mode | touches_target | "
            "executor | scope_status |\n|---|---|---|---|---|---|---|---|---|---|\n")
GOOD_PLAN = FM.format(id="REC-2020-01-02-example-com-recon-plan", title="Passive recon plan: example-com",
                      h=H) + f"""
# Passive recon plan: example-com, 2020-01-02

Plan only. Executor: a human, after Hood's own words cited by id.

## Scope items

| item | identifier | kind | scope line |
|---|---|---|---|
| S1 | www.example.com | host | "www.example.com" |
| S2 | help.example.com | host | "help.example.com" |

## Source matrix

{SRC_HEAD}| R1 | S1, S2 | ct-log | crt.sh | names on certificates, issuer, validity | none | passive | no | human | named |
| R2 | S1 | passive-dns | to be named by Hood | historical resolutions | A, AAAA, CNAME | passive | no | human | proposed |
| R3 | S2 | rdap-whois | public RDAP | registrar, nameservers | NS | passive | no | human | named |

## Hosting and ownership

| item | hosting_class | asn | source | evidence | sha256 | confidence |
|---|---|---|---|---|---|---|
| S1 | cdn | AS64500 | asn-routing | evidence/2020-01-01-example-com/rir.json | {H} | medium |
| S2 | unknown | unknown | none | none | none | low |

## Dangling DNS candidates

| cand | name | record_type | points_to | service_class | passive_signal | confidence | status | evidence | sha256 | next_step |
|---|---|---|---|---|---|---|---|---|---|---|
| D1 | help.example.com | CNAME | example-help.saas.example.org | SaaS help desk | no resolution of the target recorded since 2019-11-30 | medium | candidate | evidence/2020-01-01-example-com/pdns.json | {H} | confirmation is a gated active step outside Dale's lane |

Candidate only, never confirmed.

## Handoff

- Hank: plan for review.
"""
GOOD_AMEND = FM.format(id="REC-2020-01-02-example-com-scope-amendment-draft",
                       title="Scope amendment draft: example-com", h=H) + f"""
# Scope amendment draft: example-com, 2020-01-02

Draft for Hank. Not a scope change and not a target list.

## Sightings

| sighting | name | seen_in | evidence | sha256 | proposed_action | status |
|---|---|---|---|---|---|---|
| X1 | portal.example.org | REC-2020-01-01-example-com-delta | evidence/2020-01-01-example-com/crt.json | {H} | ask-client | proposed |

## Ownership evidence

| sighting | claim | against | source_class | evidence | sha256 | confidence |
|---|---|---|---|---|---|---|
| X1 | second name on the certificate that also names www.example.com | S1 | ct-log | evidence/2020-01-01-example-com/crt.json | {H} | low |

## Handoff

- Hank: draft for review. Any change is a new scope version under Hood's own message.
"""
SCOPE_EV = f"scope record | scope/SCOPE-2020-01-01-test-example-com.md | {H} |"
RIR_EV = f"asn-routing | evidence/2020-01-01-example-com/rir.json | {H} |"
GOOD_ASSET = FM.format(id="REC-2020-01-02-www-example-com-asset-input", title="Asset-record input: www.example.com",
                       h=H) + f"""
# Asset-record input: www.example.com, 2020-01-02

recon: REC-2020-01-01-example-com-delta sha256 {H}

## Fields

| field | value | confidence | source | evidence | sha256 |
|---|---|---|---|---|---|
| type | host | high | {SCOPE_EV}
| identifier | www.example.com | high | {SCOPE_EV}
| in_scope | yes | high | {SCOPE_EV}
| client_side_owner | not recorded | n/a | none | none | none |
| ai_specific_surface | not recorded | n/a | none | none | none |
| hosting_class | cdn | medium | {RIR_EV}
| asn | AS64500 | medium | {RIR_EV}
"""


class FixtureError(Exception):
    pass


def sub(text, old, new, count=1):
    """Replace `old` with `new`; a fixture whose `old` is absent is broken, never a silent no-op."""
    if old not in text:
        raise FixtureError(f"fixture text not found: {old[:60]!r}")
    return text.replace(old, new, count)


def cut(text, start, end):
    """Remove from the line that starts with `start` up to, not including, the line that starts with `end`."""
    i = text.find(start)
    j = text.find(end, i + 1) if i != -1 else -1
    if i == -1 or j == -1:
        raise FixtureError(f"fixture section not found: {start[:40]!r}")
    return text[:i] + text[j:]


BAD_SRC_ROW = "| R9 | S1 | ct-log | crt.sh | names | none | passive | yes | human | named |\n"
ROW1 = "| R1 | S1, S2 | ct-log | crt.sh | names on certificates, issuer, validity | none | passive | no | human | named |"
DANGLE_ROW_END = f"pdns.json | {H} | confirmation"


def plan_cases():
    P = GOOD_PLAN
    W = {"RP13"}  # the good plan has one proposed row: a WARN a person reads
    none = set()  # no source row was read (the file stopped early, or the table is gone or misshapen)
    raw_cases = [
        ("p-good", P, set(), W),
        ("p-good-crlf", P.replace("\n", "\r\n"), set(), W),
        ("p-good-bom", chr(0xFEFF) + P, set(), W),
        ("p-not-utf8", P.encode("utf-8") + bytes([0xFF, 0x0A]), {"RP00"}),
        ("p-no-front-matter", P.split("---\n", 2)[2], {"RP00"}),
        ("p-duplicate-key", sub(P, "signoff: pending Hank Hood\n", "signoff: approved\nsignoff: pending Hank Hood\n"),
         {"RP00"}),
        ("p-zero-width-in-no", sub(P, "| passive | no | human | named |",
                                   "| passive | no" + chr(0x200B) + " | human | named |"), {"RP00"}),
        ("p-cyrillic-o-in-no", sub(P, "| passive | no | human | named |", "| passive | n" + chr(0x043E) + " | human | named |"),
         {"RP00"}),
        ("p-id-wrong-kind", sub(P, "example-com-recon-plan", "example-com-delta"), {"RP01"}),
        ("p-id-bad-date", sub(P, "REC-2020-01-02-example-com-recon-plan", "REC-2020-02-30-example-com-recon-plan"),
         {"RP01"}),
        ("p-id-no-slug", sub(P, "REC-2020-01-02-example-com-recon-plan", "REC-2020-01-02-recon-plan"), {"RP01"}),
        ("p-id-fullwidth-digit", sub(P, "REC-2020-01-02-example", "REC-" + "".join(chr(0xFF10 + int(d)) for d in "2020")
                                      + "-01-02-example"), {"RP01"}),
        ("p-scope-ref-missing", sub(P, "scope_ref: SCOPE-2020-01-01-test-example-com\n", ""), {"RP02"}),
        ("p-scope-ref-none", sub(P, "scope_ref: SCOPE-2020-01-01-test-example-com", "scope_ref: none - planning only"),
         {"RP02"}),
        ("p-scope-ref-only-in-comment", sub(sub(P, "scope_ref: SCOPE-2020-01-01-test-example-com\n", ""),
                                            "Plan only.", "<!-- scope_ref: SCOPE-2020-01-01-test-example-com -->\nPlan only."),
         {"RP02"}),
        ("p-scope-ref-body-line", sub(sub(P, "scope_ref: SCOPE-2020-01-01-test-example-com\n", ""),
                                      "Plan only.", "- **Scope_ref:** SCOPE-2020-01-01-test-example-com\n\nPlan only."),
         set(), W),
        ("p-signoff-approved", sub(P, "signoff: pending Hank Hood", "signoff: approved by Hank Hill"), {"RP03"}),
        ("p-signoff-signed-shape", sub(P, "signoff: pending Hank Hood", 'signoff: "countersigned by Hank Hood, t45u"'),
         set(), W | {"RP03"}),
        ("p-no-scope-items", cut(P, "## Scope items", "## Source matrix"), {"RP04", "RP09", "RP15", "RP17"}),
        ("p-scope-item-wildcard", sub(P, "| S1 | www.example.com |", "| S1 | *.example.com |"), {"RP04"}),
        ("p-scope-item-dup-id", sub(P, "| S2 | help.example.com |", "| S1 | help.example.com |"),
         {"RP04", "RP09", "RP15", "RP17"}),
        ("p-no-source-table", cut(P, "| row | scope_item", "## Hosting"), {"RP05"}),
        ("p-source-header-only", cut(P, "| R1 |", "## Hosting"), {"RP05"}),
        ("p-missing-executor-column", sub(P, "| executor | scope_status |", "| run_by | scope_status |"), {"RP05"}),
        ("p-duplicate-column", sub(P, "| executor | scope_status |", "| executor | touches_target |"), {"RP05"}),
        ("p-extra-cell", sub(P, ROW1, ROW1 + " yes |"), {"RP05"}),
        ("p-dup-row-id", sub(P, "| R2 | S1 |", "| R1 | S1 |"), {"RP05"}),
        ("p-source-in-fence", sub(P, "## Hosting", "```\n" + SRC_HEAD + BAD_SRC_ROW + "```\n\n## Hosting"), {"RP05"}),
        ("p-source-no-delimiter", sub(P, "## Hosting", "## Notes\n\n" + SRC_HEAD.split("\n")[0] + "\n" + BAD_SRC_ROW
                                      + "\n## Hosting"), {"RP05"}),
        ("p-bad-row-other-section", sub(P, "## Handoff", "## Notes\n\n" + SRC_HEAD + BAD_SRC_ROW + "\n## Handoff"),
         {"RP07"}),
        ("p-bad-table-in-comment", sub(P, "## Handoff", "<!--\n" + SRC_HEAD + BAD_SRC_ROW + "-->\n\n## Handoff"),
         set(), W),
        ("p-table-only-in-comment", sub(sub(P, "| row | scope_item", "<!--\n| row | scope_item"),
                                        "| named |\n\n## Hosting", "| named |\n-->\n\n## Hosting"), {"RP05"}),
        ("p-bad-row-in-blockquote", sub(P, "## Handoff", "## Notes\n\n> " + SRC_HEAD.replace("\n|---", "\n> |---")
                                        + "> " + BAD_SRC_ROW + "\n## Handoff"), {"RP07"}),
        ("p-indented-bad-table", sub(P, "## Handoff", "## Notes\n\n" + "".join("    " + ln + "\n" for ln in
                                     (SRC_HEAD + BAD_SRC_ROW).strip("\n").split("\n")) + "\n## Handoff"), {"RP07"}),
        ("p-unknown-class", sub(P, "| passive-dns |", "| shodan |"), {"RP06"}),
        ("p-touches-yes", sub(P, "| passive | no | human | named |", "| passive | yes | human | named |"), {"RP07"}),
        ("p-touches-escaped-pipe", sub(P, "| passive | no | human | named |", "| passive | no \\| yes | human | named |"),
         {"RP07"}),
        ("p-touches-indirect", sub(P, "| passive | no | human | named |", "| passive | no (via resolver) | human | named |"),
         {"RP07"}),
        ("p-touches-bold-capital-no", sub(P, "| passive | no | human | named |", "| passive | **No** | `human` | named |"),
         set(), W),
        ("p-executor-dale", sub(P, "| no | human | named |", "| no | dale-gribble | named |"), {"RP08"}),
        ("p-executor-qualified", sub(P, "| no | human | named |", "| no | human (Hank) | named |"), {"RP08"}),
        ("p-executor-empty", sub(P, "| no | human | named |", "| no |  | named |"), {"RP08"}),
        ("p-scope-item-unknown", sub(P, "| R3 | S2 |", "| R3 | S9 |"), {"RP09"}),
        ("p-scope-item-empty", sub(P, "| R3 | S2 |", "| R3 |  |"), {"RP09"}),
        ("p-scope-item-mixed", sub(P, "| R3 | S2 |", "| R3 | S2, S9 |"), {"RP09"}),
        ("p-scope-item-by-name", sub(P, "| R3 | S2 |", "| R3 | help.example.com |"), {"RP09"}),
        ("p-mode-active", sub(P, "| none | passive | no |", "| none | active | no |"), {"RP10"}),
        ("p-mode-empty", sub(P, "| none | passive | no |", "| none |  | no |"), {"RP10"}),
        ("p-tier-word-in-yields", sub(P, "| historical resolutions |", "| historical resolutions, then active resolution |"),
         {"RP10"}),
        ("p-intrusive-in-service", sub(P, "| public RDAP |", "| public RDAP, intrusive mode |"), {"RP10"}),
        ("p-inactive-is-not-active", sub(P, "| names on certificates, issuer, validity |",
                                         "| names on certificates, inactive ones too |"), set(), W),
        ("p-record-type-bad", sub(P, "| A, AAAA, CNAME |", "| A, AXFR |"), {"RP11"}),
        ("p-record-type-none-mixed", sub(P, "| NS | passive |", "| none, NS | passive |"), {"RP11"}),
        ("p-record-type-empty", sub(P, "| NS | passive |", "|  | passive |"), {"RP11"}),
        ("p-url-in-row", sub(P, "| crt.sh |", "| https://crt.example.org/?q=www.example.com |"), {"RP12"}),
        ("p-scope-status-bad", sub(P, "| no | human | named |", "| no | human | approved |"), {"RP13"}),
        ("p-no-dangling-section", cut(P, "## Dangling DNS candidates", "## Handoff"), {"RP14"}),
        ("p-dangling-empty", sub(cut(P, "| cand |", "## Handoff"), "## Dangling DNS candidates\n\n",
                                 "## Dangling DNS candidates\n\n"), {"RP14"}),
        ("p-dangling-only-comment", sub(cut(P, "| cand |", "## Handoff"), "## Dangling DNS candidates\n\n",
                                        "## Dangling DNS candidates\n\n<!-- none -->\n\n"), {"RP14"}),
        ("p-dangling-none", sub(cut(P, "| cand |", "## Handoff"), "## Dangling DNS candidates\n\n",
                                "## Dangling DNS candidates\n\nnone: no CNAME in the evidence points to a third-party "
                                "service.\n\n"), set(), W),
        ("p-dangling-prose-only", sub(cut(P, "| cand |", "## Handoff"), "## Dangling DNS candidates\n\n",
                                      "## Dangling DNS candidates\n\nhelp.example.com looks dangling to me.\n\n"), {"RP15"}),
        ("p-dangling-status-confirmed", sub(P, "| medium | candidate |", "| medium | confirmed |"), {"RP15", "RP16"}),
        ("p-dangling-status-likely", sub(P, "| medium | candidate |", "| medium | likely |"), {"RP15"}),
        ("p-dangling-high", sub(P, "| medium | candidate |", "| high | candidate |"), {"RP15"}),
        ("p-dangling-out-of-scope-name", sub(P, "| D1 | help.example.com |", "| D1 | portal.example.org |"), {"RP15"}),
        ("p-dangling-trailing-dot-ok", sub(P, "| D1 | help.example.com |", "| D1 | Help.Example.com. |"), set(), W),
        ("p-dangling-bad-hash", sub(P, DANGLE_ROW_END, "pdns.json | abc123 | confirmation"), {"RP15"}),
        ("p-dangling-record-type", sub(P, "| CNAME | example-help", "| A | example-help"), {"RP15"}),
        ("p-dangling-missing-column", sub(P, "| passive_signal | confidence |", "| signal | confidence |"), {"RP15"}),
        ("p-dangling-claim-prose", sub(P, "Candidate only, never confirmed.", "Takeover confirmed: the name is free."),
         {"RP16"}),
        ("p-dangling-vulnerable", sub(P, "Candidate only, never confirmed.", "help.example.com is vulnerable."), {"RP16"}),
        ("p-dangling-taken-over", sub(P, "Candidate only, never confirmed.", "It could be taken over today."), {"RP16"}),
        ("p-dangling-negations-ok", sub(P, "Candidate only, never confirmed.",
                                        "Candidate only, never confirmed. Not yet confirmed; not verified."), set(), W),
        ("p-candidate-table-elsewhere", sub(P, "## Handoff", "## Notes\n\n| cand | name | status |\n|---|---|---|\n"
                                            "| D2 | help.example.com | confirmed |\n\n## Handoff"), {"RP15"}),
        ("p-no-hosting-table", cut(P, "## Hosting and ownership", "## Dangling"), {"RP17"}),
        ("p-hosting-bad-class", sub(P, "| S1 | cdn |", "| S1 | aws |"), {"RP17"}),
        ("p-hosting-bad-asn", sub(P, "| AS64500 | asn-routing |", "| 64500 | asn-routing |"), {"RP17"}),
        ("p-hosting-unknown-item", sub(P, "| S1 | cdn |", "| S7 | cdn |"), {"RP17"}),
        ("p-hosting-missing-hash", sub(P, f"rir.json | {H} | medium", "rir.json | none | medium"), {"RP17"}),
        ("p-placeholder", sub(P, "Plan only.", "Plan only for <slug>."), set(), W | {"RP23"}),
    ]
    early = {"p-not-utf8", "p-no-front-matter", "p-duplicate-key", "p-zero-width-in-no", "p-cyrillic-o-in-no",
             "p-id-wrong-kind", "p-id-bad-date", "p-id-no-slug", "p-id-fullwidth-digit", "p-no-source-table",
             "p-source-header-only", "p-missing-executor-column", "p-duplicate-column", "p-extra-cell",
             "p-table-only-in-comment"}
    return [c if len(c) > 3 else (*c, none if c[0] in early else W) for c in raw_cases]


def amend_cases():
    A = GOOD_AMEND
    X1 = "| X1 | portal.example.org |"
    OWN = "| X1 | second name"
    return [
        ("a-good", A, set()),
        ("a-status-approved", sub(A, "| ask-client | proposed |", "| ask-client | approved |"), {"RP18"}),
        ("a-status-in-scope", sub(A, "| ask-client | proposed |", "| ask-client | in scope |"), {"RP18"}),
        ("a-action-collect", sub(A, "| ask-client |", "| collect |"), {"RP18"}),
        ("a-name-empty", sub(A, X1, "| X1 |  |"), {"RP18"}),
        ("a-no-rows", cut(A, X1, "## Ownership"), {"RP18", "RP19"}),
        ("a-bad-sighting-id", sub(A, X1, "| S1 | portal.example.org |"), {"RP18", "RP19"}),
        ("a-sighting-bad-hash", sub(A, f"crt.json | {H} | ask-client", "crt.json | n/a | ask-client"), {"RP18"}),
        ("a-no-ownership-section", cut(A, "## Ownership evidence", "## Handoff"), {"RP19"}),
        ("a-ownership-unknown-sighting", sub(A, OWN, "| X9 | second name"), {"RP19"}),
        ("a-ownership-bad-source", sub(A, "| ct-log |", "| port-scan |"), {"RP19"}),
        ("a-ownership-client-document-ok", sub(A, "| ct-log |", "| client-document |"), set()),
        ("a-ownership-bad-hash", sub(A, f"crt.json | {H} | low", "crt.json | 1234 | low"), {"RP19"}),
        ("a-ownership-bad-confidence", sub(A, "| low |", "| certain |"), {"RP19"}),
        ("a-ownership-claim-empty", sub(A, "| second name on the certificate that also names www.example.com |", "|  |"),
         {"RP19"}),
        ("a-collection-columns", sub(A, "## Handoff", "## Collection\n\n| row | touches_target | executor |\n|---|---|---|\n"
                                     "| R1 | no | human |\n\n## Handoff"), {"RP20"}),
        ("a-in-scope-yes-line", sub(A, "## Handoff", "- in_scope: yes\n\n## Handoff"), {"RP20"}),
        ("a-in-scope-yes-bold", sub(A, "## Handoff", "+ **In scope:** yes\n\n## Handoff"), {"RP20"}),
        ("a-in-scope-yes-column", sub(A, "## Handoff", "| sighting | in_scope |\n|---|---|\n| X1 | yes |\n\n## Handoff"),
         {"RP20"}),
        ("a-in-scope-no-ok", sub(A, "## Handoff", "- in_scope: no\n\n## Handoff"), set()),
        ("a-scope-ref-missing", sub(A, "scope_ref: SCOPE-2020-01-01-test-example-com\n", ""), {"RP02"}),
    ]


def asset_cases():
    S = GOOD_ASSET
    return [
        ("s-good", S, set()),
        ("s-missing-asn", sub(S, f"| asn | AS64500 | medium | {RIR_EV}\n", ""), {"RP21"}),
        ("s-dup-field", sub(S, "| type | host |", f"| type | host | high | {SCOPE_EV}\n| type | host |"), {"RP21"}),
        ("s-na-with-value", sub(S, "| client_side_owner | not recorded |", "| client_side_owner | IT team |"), {"RP21"}),
        ("s-not-recorded-with-hash", sub(S, "| ai_specific_surface | not recorded | n/a | none | none | none |",
                                         f"| ai_specific_surface | not recorded | n/a | none | none | {H} |"), {"RP21"}),
        ("s-value-no-hash", sub(S, f"| type | host | high | {SCOPE_EV}",
                                "| type | host | high | scope record | scope/x.md | pending |"), {"RP21"}),
        ("s-value-empty-source", sub(S, f"| type | host | high | {SCOPE_EV}",
                                     f"| type | host | high |  | scope/x.md | {H} |"), {"RP21"}),
        ("s-value-empty", sub(S, "| type | host |", "| type |  |"), {"RP21"}),
        ("s-in-scope-no", sub(S, "| in_scope | yes |", "| in_scope | no |"), {"RP21"}),
        ("s-bad-type", sub(S, "| type | host |", "| type | server |"), {"RP21"}),
        ("s-bad-hosting", sub(S, "| hosting_class | cdn |", "| hosting_class | aws |"), {"RP21"}),
        ("s-bad-asn", sub(S, "| asn | AS64500 |", "| asn | AS-64500 |"), {"RP21"}),
        ("s-hosting-unknown-ok", sub(S, f"| hosting_class | cdn | medium | {RIR_EV}",
                                     "| hosting_class | unknown | n/a | none | none | none |"), set()),
        ("s-no-fields-table", S.split("## Fields")[0], {"RP21"}),
        ("s-no-recon-line", sub(S, f"recon: REC-2020-01-01-example-com-delta sha256 {H}\n", ""), {"RP22"}),
        ("s-recon-no-hash", sub(S, f"recon: REC-2020-01-01-example-com-delta sha256 {H}",
                                "recon: REC-2020-01-01-example-com-delta"), {"RP22"}),
        ("s-recon-in-comment", sub(S, f"recon: REC-2020-01-01-example-com-delta sha256 {H}",
                                   f"<!-- recon: REC-2020-01-01-example-com-delta sha256 {H} -->"), {"RP22"}),
        ("s-recon-not-rec", sub(S, "recon: REC-2020-01-01-example-com-delta", "recon: crt.json"), {"RP22"}),
    ]


def other_cases():
    return [
        ("x-a-delta-is-not-checked", sub(GOOD_PLAN, "example-com-recon-plan", "example-com-delta"), {"RP01"}),
        ("x-no-id", sub(GOOD_PLAN, "id: REC-2020-01-02-example-com-recon-plan\n", ""), {"RP01"}),
    ]


def units():
    return [
        ("an escaped pipe stays inside its cell", split_cells("| no \\| yes | human |"), ["no | yes", "human"]),
        ("a quote marker does not hide a row", split_cells("> | R1 | no |"), ["R1", "no"]),
        ("emphasis and backticks are dropped", norm("**`No`**"), "no"),
        ("a column name folds spaces and hyphens", col_name("Touches target"), "touches_target"),
        ("`inactive` is not a tier word", bool(TIER_WORD.search("inactive ones")), False),
        ("`active` is a tier word", bool(TIER_WORD.search("then active resolution")), True),
        ("`never confirmed` is not a claim", bool(CLAIM_WORD.search(CLAIM_ALLOWED.sub(" ", "never confirmed"))), False),
        ("a trailing dot and case do not change a name", host_name("Help.Example.com."), "help.example.com"),
    ]


def self_test():
    tmp = Path(tempfile.mkdtemp(prefix="recon-plan-lint-selftest-"))
    wrong = total = 0
    try:
        groups = []
        for builder in (plan_cases, amend_cases, asset_cases, other_cases):
            try:
                groups.extend(builder())
            except FixtureError as e:  # a broken fixture is a wrong case, never a silent pass
                groups.append((f"{builder.__name__} (fixture error: {e})", None, None))
        for case in groups:
            name, text, expect = case[:3]
            want_warn = case[3] if len(case) > 3 else set()
            total += 1
            if text is None:
                wrong += 1
                print(f"FAIL self-test {name}")
                continue
            f = tmp / (name + ".md")
            f.write_bytes(text.encode("utf-8") if isinstance(text, str) else text)
            try:
                res = findings(f)
            except Exception as e:  # a crash is a wrong case, and the run goes on
                res = [("CRASH", "--", repr(e))]
            got = {cid for level, cid, _ in res if level in ("FAIL", "CRASH")}
            warns = {cid for level, cid, _ in res if level == "WARN"}
            ok = got == expect and warns == want_warn
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected FAIL {sorted(expect)} WARN {sorted(want_warn)}, "
                  f"got FAIL {sorted(got)} WARN {sorted(warns)}")
        # A named file that does not exist is a FAIL, never a quiet pass.
        res = findings(tmp / "no-such-file.md")
        ok = {cid for level, cid, _ in res if level == "FAIL"} == {"RP00"}
        wrong += not ok
        total += 1
        print(f"{'PASS' if ok else 'FAIL'} self-test missing file: FAIL RP00")
        for name, got, want in units():
            ok = got == want
            wrong += not ok
            total += 1
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected {want!r}, got {got!r}")
        # The command line is strict: a usage error exits 2 and checks nothing.
        good = tmp / "cli-good.md"
        good.write_text(GOOD_PLAN, encoding="utf-8")
        bad = tmp / "cli-bad.md"
        bad.write_text(GOOD_PLAN.replace("| passive | no | human | named |", "| passive | yes | human | named |", 1),
                       encoding="utf-8")
        for name, argv, want in (("unknown option exits 2", ["--no-such-option"], 2),
                                 ("unknown option beside a file exits 2", [str(good), "--strict"], 2),
                                 ("--self-test beside a file exits 2", [str(good), "--self-test"], 2),
                                 ("-h beside a file exits 2", ["-h", str(good)], 2),
                                 ("no file exits 2", [], 2),
                                 ("a good file exits 0", [str(good)], 0),
                                 ("exit code is the FAIL count", [str(good), str(bad)], 1)):
            code, printed = _cli(argv)
            checked = "PASS RP" in printed or "FAIL RP" in printed
            ok = code == want and (checked if want != 2 else not checked)
            wrong += not ok
            total += 1
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: exit {code}")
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


def main(argv=None):
    """Every option is parsed before a file is read. An unknown option, --self-test or -h beside
    anything else, or no file exits 2 with a usage line and checks nothing."""
    args = sys.argv[1:] if argv is None else list(argv)
    if args == ["--self-test"]:
        sys.exit(min(self_test(), 100))
    if args in (["-h"], ["--help"]):
        print(__doc__)
        sys.exit(0)
    bad = [a for a in args if a.startswith("-")]
    if bad or not args:
        print(USAGE + (f" (unknown or misplaced option {bad[0]})" if bad else ""), file=sys.stderr)
        sys.exit(2)
    sys.exit(min(run(args), 100))


if __name__ == "__main__":
    main()
