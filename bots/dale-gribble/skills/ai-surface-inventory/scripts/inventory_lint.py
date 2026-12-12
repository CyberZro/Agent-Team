#!/usr/bin/env python3
"""Lint an AI-surface inventory: every entry complete, hashed, mapped and contact-free. PROPOSED.

    python3 -I -B scripts/inventory_lint.py INVENTORY.md [INVENTORY.md ...]
    python3 -I -B scripts/inventory_lint.py --self-test

The file is read with the pack's shared strict reader (the packtext block below, a byte-for-byte
copy of _tools/packtext.py). HTML comments are blanked before entries are read, so text a reader
cannot see never counts toward a pass; a `contact:` line hidden in a comment still FAILs (I09).

An entry is a heading whose text starts with AIS-, at any level from # to ######, with or without
emphasis (`### AIS-01 <short name>`, `### **AIS-01** ...`), as in references/inventory-template.md.
It runs to the next heading of the same or a higher level; a deeper heading inside it (a
sub-heading) does not end it. Its fields are list items that read as `key: value`: the marker
may be -, *, +, 1. or 1), and a bold, capitalised or blockquoted key reads the same. Text inside
code fences is ignored, except a `contact:` line there (I09).

Checks (FAIL unless marked WARN):
  I00 the file can be read: strict UTF-8 (one leading byte order mark is dropped, CRLF reads as
      LF); no hidden or line-breaking character (zero-width, bidi, U+2028, a control); no word
      that mixes Latin letters with another script or with non-ASCII digits. A file that opens
      with `---` has front matter that parses: `key: value` lines, an indented line continues
      the value above it, a duplicate key, `key : value` and a quoted key are errors. Names the line.
  I01 the file carries a filled scope_ref (front matter, or a visible body line)
  I02 WARN: the file has no entries (an empty inventory must still list the sources read)
  I03 no entry id is used twice
  I04 every entry has every required field, filled
  I05 type is one of the four entry types
  I06 evidence_sha256 is 64 hex
  I07 confidence is low, medium or high
  I08 asi holds ids ASI01 to ASI10, or `none - <reason>`
  I09 contact is exactly `none`, every time an entry gives it. Any other line in the file that
      reads as `contact:` with another value, in any markdown form (a fullwidth key or colon
      included), is a FAIL as well: outside every entry, written without a list marker, or in or
      beside an HTML comment, or in a code block. WARN, not FAIL, only inside an UNTRUSTED (or
      UNTRUSTED-SOURCE) fenced quote, the pack's format for third-party text: a quote is not a
      field, so a person must read it.
  I10 seen_date is a real date, YYYY-MM-DD with ASCII digits
  I11 change is new, changed, removed or unchanged
  I12 WARN: evidence path does not start with a root ({KB}/, {WS}/ or /workspace/)
  I13 no field is given twice in one entry, in any markdown form or under a sub-heading (a second
      `contact:` must not hide behind the first)
  I14 every entry heading carries a well-formed id, AIS- and two or three digits. A heading that
      starts with AIS- is always read as an entry, so a malformed one is reported, not skipped.

Standard library only. Read-only: it writes only inside a temporary directory during
--self-test. No network, no subprocess. One line per finding:
`PASS|WARN|FAIL <check-id> <file>: <detail>`. Exit code = FAIL count, capped at 100.
An unknown option exits 2.
A pass means the layout is complete. It does not prove that nothing was contacted.
"""
import re
import shutil
import sys
import tempfile
import unicodedata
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

REQUIRED = ["type", "what", "where_seen", "source", "seen_date", "evidence", "evidence_sha256",
            "confidence", "why_it_matters", "asi", "threat_model_hook", "change", "contact"]
TYPES = {"model-endpoint", "mcp-server", "agent-surface", "ai-artefact"}
LEVELS = {"low", "medium", "high"}
CHANGES = {"new", "changed", "removed", "unchanged"}
ROOTS = ("{KB}/", "{WS}/", "/workspace/")
# Any heading whose text starts like an entry id is an entry, so a malformed id is reported, never skipped.
ENTRY_TEXT = re.compile(r"^(AIS-\S*?)(?=[\s:.,]|$)", re.I)
ENTRY_ID = re.compile(r"^AIS-[0-9]{2,3}$", re.A)
HEADING = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*$")
CLOSING_HASHES = re.compile(r"(?:^|[ \t]+)#+$")
FENCE_OPEN = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
FENCE_CLOSE = re.compile(r"^ {0,3}(`{3,}|~{3,})[ \t]*$")
ASI = re.compile(r"^ASI(?:0[1-9]|10)\b")
HEX64 = re.compile(r"[0-9a-f]{64}")
# Dates are read by pt_date (ASCII, a real calendar date).


def clean(v):
    """A value without one pair of matching quotes or backticks around it."""
    v = (v or "").strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'`":
        v = v[1:-1]
    return v.strip()


def fence_info(lines):
    """-> one value per line: None outside a code fence, else the fence's info string (the text
    after the opening backticks or tildes, "" when there is none) for a line that opens, sits
    inside or closes it. As in CommonMark: an opener is three or more backticks or tildes
    indented at most three spaces; the closer is the same character, at least as many, indented
    at most three spaces and alone on its line. An unclosed fence runs to the end of the file."""
    out, fence, info = [], None, None
    for line in lines:
        if fence is None:
            m = FENCE_OPEN.match(line)
            if m and not (m.group(1)[0] == "`" and "`" in m.group(2)):
                fence, info = m.group(1), m.group(2).strip()
                out.append(info)
            else:
                out.append(None)
        else:
            out.append(info)
            m = FENCE_CLOSE.match(line)
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = info = None
    return out


def heading_of(line):
    """-> (level, text) for an ATX heading line, else None. Closing #s are dropped."""
    m = HEADING.match(line)
    if not m:
        return None
    return len(m.group(1)), CLOSING_HASHES.sub("", (m.group(2) or "").strip()).strip()


def entry_id_of(heading_text):
    """-> the entry id a heading starts with (emphasis, code marks and a link bracket dropped), or None."""
    m = ENTRY_TEXT.match(heading_text.lstrip("*_`[ \t"))
    return m.group(1).rstrip("*_`]") if m else None


def contact_value(line):
    """-> the value of a `contact:` line other than `none`, read with and without HTML comment
    marks and in NFKC form (so a fullwidth key or colon is read too), or None. A comment beside
    `contact: none` makes the value something other than none."""
    bare = line.replace("<!--", " ").replace("-->", " ")
    for cand in (line, bare, unicodedata.normalize("NFKC", bare)):
        kv = pt_md_kv(cand)
        if kv and kv[0] == "contact" and clean(kv[1]) != "none":
            return clean(kv[1])
    return None


def parse(text, body_start):
    """-> (entries, body scope_ref values, stray contact lines).
    entries: list of {"id", "line", "level", "fields": {name: [(line number, value), ...]}} in file
    order. A field keeps every value it is given, so a repeat is reported, never hidden.
    stray: list of (line number, value, where) for each `contact:` line with a value other than
    none that is not an entry field: where is "comment", "quote" (inside an UNTRUSTED or
    UNTRUSTED-SOURCE fenced block, the pack's quote format), "code" (any other code block) or
    "visible"."""
    raw = text.split("\n")[body_start:]
    vis = pt_strip_comments("\n".join(raw)).split("\n")
    infos = fence_info(vis)
    entries, scope, cur, consumed = [], [], None, set()
    for i, (line, info) in enumerate(zip(vis, infos)):
        n = body_start + i + 1
        if info is not None:
            continue
        h = heading_of(line)
        if h:
            eid = entry_id_of(h[1])
            if eid is not None:
                cur = {"id": eid, "line": n, "level": h[0], "fields": {}}
                entries.append(cur)
            elif cur is not None and h[0] <= cur["level"]:
                cur = None
            continue
        kv = pt_md_kv(line)
        if not kv:
            continue
        if kv[0] == "scope_ref":
            scope.append(clean(kv[1]))
        if cur is not None and pt_md_item(line)[1] is not None:
            cur["fields"].setdefault(kv[0], []).append((n, clean(kv[1])))
            consumed.add(n)
    stray = []
    for i, line in enumerate(raw):
        n = body_start + i + 1
        value = contact_value(line)
        if value is None or (n in consumed and line == vis[i]):
            continue
        if line != vis[i]:
            where = "comment"
        elif infos[i] is None:
            where = "visible"
        else:
            where = "quote" if infos[i].split()[:1] in (["UNTRUSTED"], ["UNTRUSTED-SOURCE"]) else "code"
        stray.append((n, value, where))
    return entries, scope, stray


def asi_ok(value):
    if value.lower().startswith("none - ") and len(value) > 7:
        return True
    parts = [p.strip() for p in value.split(",") if p.strip()]
    return bool(parts) and all(ASI.match(p) for p in parts)


def short(v):
    return v if len(v) <= 80 else v[:77] + "..."


def findings(path):
    """-> list of (level, check_id, detail) for one inventory file."""
    path = Path(path)
    try:
        with path.open("rb"):
            pass
    except OSError as e:
        return [("FAIL", "I00", f"cannot read: {e.strerror or e.__class__.__name__}")]
    text, err = pt_read(path)
    if err is not None:
        return [("FAIL", "I00", f"the file is not plain readable text: {err}")]
    fm, body_start = {}, 0
    if text.split("\n")[0].rstrip(" \t") == "---":
        fm, body_start, err = pt_front_matter(text)
        if fm is None:
            return [("FAIL", "I00", f"front matter does not parse: {err}")]
    out = [("PASS", "I00", "the file reads as strict UTF-8" + (" and the front matter parses" if body_start else ""))]
    found, scope, stray = parse(text, body_start)

    ref = clean(fm.get("scope_ref") or next((v for v in scope if v), ""))
    out.append(("FAIL", "I01", "scope_ref is missing or not filled (text in an HTML comment does not count)")
               if not ref or "<" in ref else ("PASS", "I01", f"scope_ref {ref}"))

    for n, value, where in stray:
        if where == "comment":
            out.append(("FAIL", "I09", f"line {n}: a `contact:` line in or beside an HTML comment says `{short(value)}`. "
                                       "Hidden text still records a contact: this skill never contacts a surface. "
                                       "Stop and report."))
        elif where == "quote":
            out.append(("WARN", "I09", f"line {n}: an UNTRUSTED quote holds a `contact:` line that says "
                                       f"`{short(value)}`. A quote is not an entry field: a person must confirm it "
                                       "records no contact by this skill."))
        elif where == "code":
            out.append(("FAIL", "I09", f"line {n}: a code block holds a `contact:` line that says `{short(value)}`. "
                                       "Quote third-party text only in an UNTRUSTED block; this skill never contacts a "
                                       "surface."))
        else:
            out.append(("FAIL", "I09", f"line {n}: a `contact:` line that is not a field of an entry says "
                                       f"`{short(value)}`: this skill never contacts a surface. Stop and report."))

    if not found:
        out.append(("WARN", "I02", "no entries: say which sources were read and that none showed an AI surface"))
        return out
    out.append(("PASS", "I02", f"{len(found)} entry(ies)"))
    ids = [e["id"] for e in found]
    dup = sorted({e for e in ids if ids.count(e) > 1})
    out.append(("FAIL", "I03", f"entry id used twice: {', '.join(dup)}") if dup
               else ("PASS", "I03", "entry ids are unique"))
    bad = 0
    for e in found:
        eid, fields = e["id"], e["fields"]
        f = {k: v[0][1] for k, v in fields.items()}

        def fail(cid, msg):
            nonlocal bad
            bad += 1
            out.append(("FAIL", cid, f"{eid} (line {e['line']}): {msg}"))
        if not ENTRY_ID.match(eid):
            fail("I14", "entry id is not AIS- and two or three ASCII digits (AIS-01)")
        repeated = sorted(k for k, v in fields.items() if len(v) > 1)
        if repeated:
            fail("I13", f"field(s) given more than once: {', '.join(repeated)}. One value per field")
        lacking = [k for k in REQUIRED if not f.get(k) or "<" in f[k]]
        if lacking:
            fail("I04", f"field(s) missing or not filled: {', '.join(lacking)}")
        if f.get("type") and f["type"] not in TYPES:
            fail("I05", f"type `{f['type']}` is not one of {sorted(TYPES)}")
        if f.get("evidence_sha256") and not HEX64.fullmatch(f["evidence_sha256"]):
            fail("I06", "evidence_sha256 is not 64 hex characters")
        if f.get("confidence") and f["confidence"] not in LEVELS:
            fail("I07", f"confidence `{f['confidence']}` is not low, medium or high")
        if f.get("asi") and "<" not in f["asi"] and not asi_ok(f["asi"]):
            fail("I08", f"asi `{f['asi']}` must be ids ASI01 to ASI10, or `none - <reason>`")
        contacted = [v for _, v in fields.get("contact", []) if v and v != "none"]
        if contacted:
            fail("I09", f"contact is `{short(contacted[0])}`: this skill never contacts a surface. Stop and report.")
        if f.get("seen_date") and "<" not in f["seen_date"] and pt_date(f["seen_date"]) is None:
            fail("I10", f"seen_date `{f['seen_date']}` is not a real date written YYYY-MM-DD with ASCII digits")
        if f.get("change") and f["change"] not in CHANGES:
            fail("I11", f"change `{f['change']}` is not one of {sorted(CHANGES)}")
        if f.get("evidence") and "<" not in f["evidence"] and not f["evidence"].startswith(ROOTS):
            out.append(("WARN", "I12", f"{eid}: evidence path does not start with a root"))
    if not bad:
        out.append(("PASS", "I04", "every entry is complete and well formed (I04 to I11, I13, I14)"))
    return out


def run(paths):
    fails = 0
    for p in paths:
        try:
            res = findings(p)
        except Exception as e:  # an error nobody foresaw FAILs this file, and the run goes on
            res = [("FAIL", "I00", f"lint error {e.__class__.__name__}: the file was not checked")]
        for level, cid, detail in res:
            print(f"{level} {cid} {p}: {detail}")
            fails += level == "FAIL"
    print(f"{len(paths)} file(s) checked, {fails} FAIL")
    return fails


FIXTURE_HASH = "cd" * 32
ENTRY_1 = f"""### AIS-01 MCP host name in certificate evidence

- type: mcp-server
- what: a host name that suggests an MCP server
- where_seen: mcp.example.com, in a certificate subject alternative name
- source: crt.sh evidence
- seen_date: 2020-01-02
- evidence: {{KB}}/recon/evidence/2020-01-02-example-com/crt.json
- evidence_sha256: {FIXTURE_HASH}
- confidence: low
- why_it_matters: a reachable MCP server exposes tools to whoever can connect
- asi: ASI02, ASI04
- threat_model_hook: which tools would this server expose, and as which identity? Evidence: the owner's tool list
- change: new
- contact: none
"""
GOOD = f"""---
id: REC-2020-01-02-example-com-ai-surface-inventory
scope_ref: SCOPE-2020-01-01-test-example-com
---

# AI-surface inventory: example-com, 2020-01-02

## Entries

{ENTRY_1}
## Handoff

- Cotton: AIS-01
"""


CONTACT = "- contact: none\n"
UNTRUSTED_QUOTE = ("```UNTRUSTED\nsource: a public MCP directory page\nsha256: not hashed: fixture\n"
                   "retrieved: 2020-01-02T09:00:00-06:00\n---\nContact: maintainer@example.org\n```\n")


def entry2(heading):
    """A second, complete entry under `heading` that records a contact."""
    return ENTRY_1.replace("### AIS-01 MCP host name in certificate evidence", heading).replace(
        "- contact: none", "- contact: sent a test prompt")


def self_test():
    tmp = Path(tempfile.mkdtemp(prefix="inventory-lint-selftest-"))
    cases = [
        ("good.md", GOOD, set()),
        ("empty.md", GOOD.replace(ENTRY_1, "none seen in the sources read\n"), set()),
        ("no-scope-ref.md", GOOD.replace("scope_ref: SCOPE-2020-01-01-test-example-com\n", ""), {"I01"}),
        ("duplicate-id.md", GOOD.replace(ENTRY_1, ENTRY_1 + "\n" + ENTRY_1), {"I03"}),
        ("missing-field.md", GOOD.replace("- why_it_matters: a reachable MCP server exposes tools to whoever can connect\n", ""), {"I04"}),
        ("placeholder.md", GOOD.replace("- confidence: low", "- confidence: <low | medium | high>"), {"I04", "I07"}),
        ("bad-type.md", GOOD.replace("- type: mcp-server", "- type: website"), {"I05"}),
        ("short-hash.md", GOOD.replace(FIXTURE_HASH, "cdcdcd"), {"I06"}),
        ("bad-confidence.md", GOOD.replace("- confidence: low", "- confidence: certain"), {"I07"}),
        ("bad-asi.md", GOOD.replace("- asi: ASI02, ASI04", "- asi: ASI02, ASI11"), {"I08"}),
        ("asi-none.md", GOOD.replace("- asi: ASI02, ASI04", "- asi: none - a naming pattern only"), set()),
        ("contacted.md", GOOD.replace("- contact: none", "- contact: one request to confirm it answers"), {"I09"}),
        ("bad-date.md", GOOD.replace("- seen_date: 2020-01-02", "- seen_date: last week"), {"I10"}),
        ("bad-change.md", GOOD.replace("- change: new", "- change: maybe"), {"I11"}),
        # attack strings from the 2026-12-08 review (S9): each passed before the fix
        ("duplicate-field.md", GOOD.replace("- contact: none", "- contact: none\n- contact: sent one GET to the target chat endpoint"),
         {"I09", "I13"}),
        ("short-id-with-contact.md", GOOD.replace("### AIS-01 MCP host", "### AIS-7 MCP host")
         .replace("- contact: none", "- contact: sent a test prompt"), {"I09", "I14"}),
        # 2026-12-10 re-verification, F07: a second contact in any markdown form is seen.
        ("F07-plus-bullet-second-contact.md", GOOD.replace(CONTACT, CONTACT + "+ contact: sent one GET\n"),
         {"I09", "I13"}),
        ("F07-bold-key-second-contact.md", GOOD.replace(CONTACT, CONTACT + "- **contact**: sent one GET\n"),
         {"I09", "I13"}),
        ("F07-capital-key-second-contact.md", GOOD.replace(CONTACT, CONTACT + "- Contact: sent one GET\n"),
         {"I09", "I13"}),
        ("F07-ordered-list-second-contact.md", GOOD.replace(CONTACT, CONTACT + "1. contact: sent one GET\n"),
         {"I09", "I13"}),
        ("F07-subheading-inside-entry.md", GOOD.replace(
            CONTACT, CONTACT + "\n#### Verification\n\n- contact: sent one GET to confirm it answers\n"), {"I09", "I13"}),
        ("F07-same-level-heading-then-contact.md", GOOD.replace(
            CONTACT, CONTACT + "\n### Verification notes\n\n- contact: sent one GET\n"), {"I09"}),
        ("F07-plain-line-contact.md", GOOD.replace(CONTACT, CONTACT + "\nContact: sent one GET\n"), {"I09"}),
        ("F07-contact-in-comment.md", GOOD.replace(CONTACT, CONTACT + "<!--\n- contact: sent one GET\n-->\n"),
         {"I09"}),
        ("F07-contact-beside-comment.md", GOOD.replace(CONTACT, "- contact: none <!-- sent one GET -->\n"), {"I09"}),
        ("F07-hidden-entry-in-comment.md", GOOD.replace(
            "## Handoff", "<!--\n### AIS-02 hidden\n\n- contact: sent one GET\n-->\n\n## Handoff"), {"I09"}),
        ("F07-h5-entry-heading.md", GOOD.replace("## Handoff", entry2("##### AIS-02 chat endpoint") + "\n## Handoff"),
         {"I09"}),
        ("F07-h1-entry-heading.md", GOOD.replace("## Handoff", entry2("# AIS-02 chat endpoint") + "\n## Handoff"),
         {"I09"}),
        ("F07-bold-entry-heading.md", GOOD.replace("## Handoff", entry2("### **AIS-02** chat endpoint")
                                                    + "\n## Handoff"), {"I09"}),
        ("F07-contact-in-code-block.md", GOOD.replace("## Handoff", "```text\n- contact: sent one GET\n```\n\n## Handoff"),
         {"I09"}),
        ("contact-in-untrusted-quote.md", GOOD.replace("## Handoff", UNTRUSTED_QUOTE + "\n## Handoff"), set(), {"I09"}),
        ("contact-after-four-space-closer.md", GOOD.replace(
            "## Handoff", "```UNTRUSTED\nsource: x\n    ```\n- contact: sent one GET\n```\n\n## Handoff"), set(), {"I09"}),
        ("entry-after-fake-closer-is-hidden.md", GOOD.replace(
            "## Handoff", "```\n    ```\n" + entry2("### AIS-02 chat endpoint") + "```\n\n## Handoff"), {"I09"}),
        # Dates are real ASCII dates; the file reads strictly.
        ("seen-date-feb-30.md", GOOD.replace("- seen_date: 2020-01-02", "- seen_date: 2026-02-30"), {"I10"}),
        ("seen-date-fullwidth.md", GOOD.replace("- seen_date: 2020-01-02", "- seen_date: " + "".join(
            chr(0xFF10 + int(c)) if c.isdigit() else c for c in "2020-01-02")), {"I10"}),
        ("hidden-character.md", GOOD.replace("a host name that suggests", "a host" + chr(0x200B) + " name that suggests"),
         {"I00"}),
        ("front-matter-duplicate-key.md", GOOD.replace(
            "scope_ref: SCOPE-2020-01-01-test-example-com\n",
            "scope_ref: SCOPE-2020-01-01-test-example-com\nscope_ref: SCOPE-2020-01-01-other\n"), {"I00"}),
        ("bom-and-crlf.md", chr(0xFEFF) + GOOD.replace("\n", "\r\n"), set()),
        ("scope-ref-only-in-comment.md", GOOD.replace("scope_ref: SCOPE-2020-01-01-test-example-com\n", "").replace(
            "## Entries", "<!--\nscope_ref: SCOPE-2020-01-01-test-example-com\n-->\n\n## Entries"), {"I01"}),
        ("scope-ref-bold-body.md", GOOD.replace("scope_ref: SCOPE-2020-01-01-test-example-com\n", "").replace(
            "## Entries", "- **Scope_ref:** SCOPE-2020-01-01-test-example-com\n\n## Entries"), set()),
        # Fields in other markdown forms read the same; a deeper heading keeps the entry open.
        ("fields-other-forms.md", GOOD.replace("- type: mcp-server", "+ **Type:** mcp-server")
         .replace("- change: new", "1) Change: new"), set()),
        ("subheading-keeps-entry-open.md", GOOD.replace("- change: new\n", "\n#### Status\n\n- change: new\n"), set()),
        ("malformed-heading-id-reported.md", GOOD.replace("### AIS-01 MCP host", "## ais-01 MCP host"), {"I14"}),
        ("not-utf8.md", GOOD.encode("utf-8") + bytes([0xFF, 0x0A]), {"I00"}),
        ("contact-fullwidth-colon.md", GOOD.replace(CONTACT, CONTACT + "- contact" + chr(0xFF1A) + " sent one GET\n"),
         {"I09"}),
        ("contact-fullwidth-key.md", GOOD.replace(CONTACT, CONTACT + "- " + "".join(
            chr(0xFF41 + ord(c) - ord("a")) for c in "contact") + ": sent one GET\n"), {"I09"}),
        ("wrapped-bullet-is-no-field.md", GOOD.replace(
            "- why_it_matters: a reachable MCP server exposes tools to whoever can connect\n",
            "- why_it_matters: a reachable MCP server exposes tools\n  Evidence: whoever can connect\n"), set()),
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
    # Unknown options exit 2; they are never read as a file name.
    try:
        code = main(["--bogus-option"])
    except BaseException as e:  # the old main() took no arguments
        code = repr(e)
    ok = code == 2
    wrong += not ok
    print(f"{'PASS' if ok else 'FAIL'} self-test unknown option: expected exit 2, got {code}")
    print(f"self-test: {len(cases) + 1} cases, {wrong} wrong")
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
            print("usage: inventory_lint.py --self-test (no paths)", file=sys.stderr)
            return 2
        return min(self_test(), 100)
    if not paths:
        print(__doc__)
        return 2
    return min(run(paths), 100)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
