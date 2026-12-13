#!/usr/bin/env python3
"""Lint a gate verdict note written from references/verdict-template.md. PROPOSED.

    python3 -I -B scripts/verdict_lint.py VERDICT.md [VERDICT.md ...]
    python3 -I -B scripts/verdict_lint.py --self-test

New in this pack. It is not a live script and replaces none: the live check scripts on the
box (pinned in _meta/live-pins.json) stay authoritative for hashes, scope and evidence. This
script only checks that a verdict note is complete and does not contradict itself. A clean
lint does not mean the gate was run well. It grants nothing.

Python 3 standard library only. No network, no subprocess, no eval, no install. Read-only:
reads the paths it is given and prints. Writes only inside a temporary directory during
--self-test. One line per finding: `PASS|WARN|FAIL <check-id> <file>: <detail>`.
Exit code = number of FAIL lines, capped at 100. A WARN never fails. An unknown option exits 2.

The file is read with the pack's shared strict reader (the packtext block below, a byte-for-byte
copy of _tools/packtext.py). HTML comments are blanked before the body is read, so text a reader
cannot see never counts toward a pass.

Checks:
  G00 the file can be read: strict UTF-8 (one leading byte order mark is dropped, CRLF reads as
      LF); no hidden or line-breaking character (zero-width, bidi, U+2028, a control); no word
      that mixes Latin letters with another script or with non-ASCII digits. Names the line.
  G01 front matter is present and parses: `key: value` lines; an indented line continues the
      value above it; a duplicate key (also one that differs only in case), `key : value` and a
      quoted key are errors. Names the line.
  G02 every required key is present and not empty (`null`, `~` and an unfilled <placeholder>
      count as empty)
  G03 gate is one of V1, V2, V3, V-final, V-SOW
  G04 verdict is one of pass, fail, pass-with-conditions
  G05 artifact_sha256 is 64 lowercase hex characters
  G06 author_bot is Hank Hill and nobody else (gate verdicts land in his lane), read as G07 reads
  G07 artifact_author does not name Hank Hill by any name, short form, initial or bot_id, alone or
      with others (he never gates his own work). The value is compared as word tokens: NFKC,
      case-folded, split at every character that is not a letter or digit and where a lower-case
      letter meets a capital. So Hank Hill, hank_hill, Hank-Hill, HankHill, hankhill, Hank,
      H. Hill, h.hill and the bot_id with or without dashes all match. `Hank` followed by `Hood`
      with nothing but spaces, `_` or `-` between is the person and does not match (`Hank, Hood`
      does). Hank fills this field himself, so the lint catches a slip, not a lie: the control
      is Hood's countersign.
  G08 c13 is proven, unproven or failed, and a passing verdict needs c13: proven
  G09 the C13 section records parts (a), (b) and (c): a line `(a) <label>: <result>` with any
      list marker or none, outside a fenced block
  G17 the C13 section has a `Result:` line (any list marker, bold or not); it holds only the
      value as the template writes it (`Result: proven.`, optionally followed by `The same value
      as `c13` above.`) and equals c13. With c13 proven, no line of the C13 section (the Result
      line and fenced blocks included) says a part was not established: not readable, unproven,
      not verified, failed, unavailable, not available, skipped, not done, not run, missing,
      blocked, pending, unknown, incomplete, partial, mismatch, n/a, could not, cannot,
      `Nothing sent: no` and the like
  G10 Checks. The Checks section holds table rows only (a level-3 or lower sub-heading is
      allowed); a list line, a paragraph or a fenced block there FAILs. Every table in every
      Checks section is read (`## Checks (continued)` is one), and so is any table elsewhere
      whose header has a Check and a Result cell. Each table has a header separator and a
      Result column, found by its header text. Each row's result (emphasis and case ignored) is
      one of pass, fail, not verified, condition, n/a and fits the verdict. With pass or
      pass-with-conditions, a `Not verified` section holds `- none` and nothing else.
  G11 Conditions. The Conditions section holds table rows only. The rows fit the verdict; each
      condition has an owner and a due date that is a real calendar date written YYYY-MM-DD.
  G12 Blocking findings. The section exists. With pass or pass-with-conditions it holds one
      `none` line and nothing else: a list item with any marker (-, *, +, 1., 1)), a paragraph,
      a table or a fenced block FAILs. With fail it lists at least one finding (any list marker).
  G13 decides_next names Hood as a word
  G14 signoff. `pending Hood countersign` or `pending Hank Hood`: PASS. The one signed shape,
      `countersigned by Hank Hood, tNNu`, tNNu his real id (also `signed` or `approved by Hood`, the comma
      optional, an ASCII t-form id and nothing else): WARN, because an id in a file is a claim
      that a person reads in chat. Any other value FAILs, also one that holds a t-form id
      somewhere in other words. A parent reminder id (pt12u) never counts.
  G15 (WARN) V-SOW is a PROPOSED gate
  G16 (WARN) timestamp is not ISO 8601 with a UTC offset, or not a real date and time

Section headings: ATX (`#` to `######`; a closing `#` run, emphasis and a trailing colon are
ignored) or setext (a line underlined with `=` or `-`). A heading maps to a template section by
its words: c13 -> C13 proof; a word starting with `block` -> Blocking findings; `not verified`
or `unverified` -> Not verified; condition(s) -> Conditions; check(s) -> Checks. A level-1
heading maps only when it starts with one of them. Two headings that map to one section are read
as one. Fenced blocks (``` or ~~~; the closing fence is the same character and at least as long)
hide headings, never content: a fenced line is not a table row, a part, a Result line or `none`,
and G17 still reads it.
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

REQUIRED = ["id", "title", "status", "timestamp", "author_bot", "signoff", "scope_ref", "gate",
            "verdict", "artifact_id", "artifact_sha256", "artifact_author", "c13", "decides_next"]
GATES = {"V1", "V2", "V3", "V-final", "V-SOW"}
VERDICTS = {"pass", "fail", "pass-with-conditions"}
C13 = {"proven", "unproven", "failed"}
ROW_RESULTS = {"pass", "fail", "not verified", "condition", "n/a"}
HEX64 = re.compile(r"[0-9a-f]{64}", re.A)
# Hank Hill's bot_id, 8908939d-102c-4e5c-88cf-17fa619f5fae, compared with its dashes removed.
HANK_BOT_ID = "8908939d102c4e5c88cf17fa619f5fae"
# Words that mean a C13 part was not established. With c13 proven, any of them is a contradiction.
NOT_ESTABLISHED = re.compile(
    r"\b(?:not readable|unreadable|not read|unproven|not proven|not verified|unverified|not checked|"
    r"unchecked|not established|could ?n[o']t|cannot|can't|unable|missing|blocked|"
    r"fail(?:s|ed|ing|ures?)?|unavailable|not available|skipped|not done|not run|not performed|"
    r"incomplete|partial(?:ly)?|pending|unknown|disagree(?:s|d)?|mismatch(?:es|ed)?|"
    r"nothing (?:sent|installed):? no)\b|\bn/a\b", re.A)
# The template's Result line: the value, then optionally its fixed reminder sentence. Nothing else.
RESULT_VALUE = re.compile(r"(proven|unproven|failed)\.?(?: the same value as `?c13`? above\.?)?", re.A)
TIMESTAMP = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2})T([0-9]{2}):([0-9]{2})(?::([0-9]{2}))?[+-]([0-9]{2}):([0-9]{2})",
                       re.A)
PLACEHOLDER = re.compile(r"<.*>", re.S)
ATX = re.compile(r" {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*", re.A)
SETEXT = re.compile(r" {0,3}(=+|-+)[ \t]*", re.A)
FENCE = re.compile(r"[ \t]*(`{3,}|~{3,})(.*)", re.A)
TABLE_SEP = re.compile(r"\|?[ \t]*:?-+:?[ \t]*(?:\|[ \t]*:?-+:?[ \t]*)*\|?", re.A)
# A heading maps to a template section by its words, the first rule that matches.
SECTION_RULES = (("c13 proof", re.compile(r"\bc13\b", re.A)),
                 ("blocking findings", re.compile(r"\bblock", re.A)),
                 ("not verified", re.compile(r"\bnot verified\b|\bunverified\b", re.A)),
                 ("conditions", re.compile(r"\bconditions?\b", re.A)),
                 ("checks", re.compile(r"\bchecks?\b", re.A)))


def fold(text):
    """pt_fold, with emphasis marks and a curly apostrophe made plain: for matching words."""
    return pt_fold((text or "").replace(chr(0x2019), "'").replace("*", "").replace("_", " "))


def name_words(value):
    """-> (folded text, word matches): NFKC, a space where a lower-case letter meets a capital
    (HankHill -> Hank Hill), case-folded; a word is a run of letters and digits."""
    s = unicodedata.normalize("NFKC", value or "")
    s = pt_fold(re.sub(r"([a-z])([A-Z])", r"\1 \2", s, flags=re.A))
    return s, list(re.finditer(r"[^\W_]+", s))


def name_tokens(value):
    return [m.group(0) for m in name_words(value)[1]]


def names_hank(value):
    """True when the value names Hank Hill anywhere in it, by any spelling slug() reads as his.
    `Hank` is the person Hank Hood only when `Hood` follows with nothing but spaces, `_` or `-`."""
    s, words = name_words(value)
    if HANK_BOT_ID in "".join(m.group(0) for m in words):
        return True
    for i, m in enumerate(words):
        t, nxt = m.group(0), words[i + 1] if i + 1 < len(words) else None
        nt = nxt.group(0) if nxt else ""
        hood = nt == "hood" and re.fullmatch(r"[ _-]+", s[m.end():nxt.start()]) is not None
        if (t == "hank" and not hood) or t in ("hankhill", "hhill") or (t == "h" and nt == "hill"):
            return True
    return False


def is_hank(value):
    """True when the value is Hank Hill and nobody else."""
    toks = name_tokens(value)
    return toks == ["hank", "hill"] or "".join(toks) == HANK_BOT_ID


def heading_key(level, title):
    """-> the template section a heading opens, else `other: <title>`."""
    t = fold(re.sub(r"[ \t]+#+$", "", title or "")).replace("`", "").strip(" \t:.")
    for key, rule in SECTION_RULES:
        m = rule.search(t)
        if m and (level > 1 or m.start() == 0):
            return key
    return "other: " + t


def sections(body):
    """-> {section key: [(line, fenced)]}. A fenced line (markers included) is kept but flagged.
    A level-3 or lower heading that maps to no template section stays in the section above."""
    out, cur = {}, None
    fence = None  # (character, length) of the open fence
    last = None  # the line above, when it can be the text of a setext heading
    for line in body.split("\n"):
        m = FENCE.fullmatch(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= fence[1] and not m.group(2).strip():
                fence = None
            if cur is not None:
                out[cur].append((line, True))
            last = None
            continue
        if m and not (m.group(1)[0] == "`" and "`" in m.group(2)):
            fence = (m.group(1)[0], len(m.group(1)))
            if cur is not None:
                out[cur].append((line, True))
            last = None
            continue
        atx = ATX.fullmatch(line)
        setext = SETEXT.fullmatch(line) if last is not None else None
        if atx or setext:
            if atx:
                level, title = len(atx.group(1)), atx.group(2) or ""
            else:
                level, title = (1 if setext.group(1)[0] == "=" else 2), last
                if cur is not None and out[cur] and out[cur][-1] == (last, False):
                    out[cur].pop()
            last = None
            key = heading_key(level, title)
            if key.startswith("other: ") and level >= 3 and cur is not None:
                continue  # a sub-heading: neither content nor a new section
            cur = key
            out.setdefault(cur, [])
            continue
        if cur is not None:
            out[cur].append((line, False))
        s = line.strip()
        last = line if s and pt_md_item(line)[1] is None and not s.startswith(("|", ">", "#")) else None
    return out


def split_cells(line):
    s = line.strip()
    parts = re.split(r"(?<!\\)\|", s)
    if s.startswith("|"):
        parts = parts[1:]
    if s.endswith("|") and len(parts) > 1:
        parts = parts[:-1]
    return [p.strip() for p in parts]


def read_tables(lines):
    """-> (tables, stray). tables: [(header cells, data rows, has a separator line)]. stray: every
    other non-blank line, fenced lines included."""
    tables, stray, run = [], [], []

    def flush():
        if run:
            if len(run) >= 2 and TABLE_SEP.fullmatch(run[1].strip()):
                tables.append(([fold(c).replace("`", "") for c in split_cells(run[0])],
                               [split_cells(x) for x in run[2:]], True))
            else:
                tables.append(([], [split_cells(x) for x in run], False))
            run.clear()

    for text, fenced in lines:
        if not fenced and text.lstrip().startswith("|"):
            run.append(text)
            continue
        flush()
        if text.strip():
            stray.append(text.strip())
    flush()
    return tables, stray


def col(header, *names):
    """Index of the first header cell that is, or starts with, one of the names; else None."""
    for j, h in enumerate(header):
        if any(h == n or h.startswith(n + " ") for n in names):
            return j
    return None


def cell(row, j):
    return fold(row[j]).replace("`", "").strip() if j is not None and j < len(row) else ""


def is_none_line(text):
    return fold(pt_md_item(text)[2]).replace("`", "").rstrip(".") == "none"


def real(items):
    """Drop `none` and unfilled <placeholders>."""
    return [x for x in items if x.lower().rstrip(".") != "none" and not PLACEHOLDER.fullmatch(x)]


def short(text):
    return text if len(text) <= 80 else text[:77] + "..."


def findings(path):
    """-> list of (level, check_id, detail) for one file."""
    text, err = pt_read(path)
    if err:
        return [("FAIL", "G00", err if err.startswith("cannot read") else f"cannot read: {err}")]
    fm, start, err = pt_front_matter(text)
    if err:
        return [("FAIL", "G01", f"front matter does not parse: {err}")]
    out = [("PASS", "G01", "front matter present and parses")]
    body = pt_strip_comments("\n".join(text.split("\n")[start:]))

    def add(ok, cid, good, bad):
        out.append(("PASS", cid, good) if ok else ("FAIL", cid, bad))

    def empty(v):
        return not v or PLACEHOLDER.fullmatch(v) or v.lower() in ("null", "~")

    missing = [k for k in REQUIRED if empty(fm.get(k, ""))]
    add(not missing, "G02", "required keys filled", f"missing, empty or unfilled: {', '.join(missing)}")

    gate, verdict, c13 = fm.get("gate", ""), fm.get("verdict", ""), fm.get("c13", "")
    add(gate in GATES, "G03", f"gate {gate}", f"gate `{gate}` is not one of {sorted(GATES)}")
    add(verdict in VERDICTS, "G04", f"verdict {verdict}", f"verdict `{verdict}` is not one of {sorted(VERDICTS)}")
    add(bool(HEX64.fullmatch(fm.get("artifact_sha256", ""))), "G05", "artifact_sha256 is 64 hex",
        "artifact_sha256 must be 64 lowercase hex characters, recomputed by the reviewer")
    add(is_hank(fm.get("author_bot", "")), "G06", "author_bot is Hank Hill",
        f"author_bot is `{fm.get('author_bot', '')}`: gate verdicts are written by Hank Hill alone, in his lane")
    add(not names_hank(fm.get("artifact_author", "")), "G07",
        "artifact_author is not the reviewer",
        "artifact_author names Hank Hill (by name, slug, short form, initial or bot_id), alone or with others: "
        "he cannot gate his own work. Route it to kahn and to Hood.")

    passing = verdict in ("pass", "pass-with-conditions")
    if c13 not in C13:
        out.append(("FAIL", "G08", f"c13 `{c13}` is not one of {sorted(C13)}"))
    elif passing and c13 != "proven":
        out.append(("FAIL", "G08", f"verdict {verdict} with c13 {c13}: an unproven or failed proof is never a pass"))
    else:
        out.append(("PASS", "G08", f"c13 {c13} fits verdict {verdict}"))

    sec = sections(body)
    proof_lines = sec.get("c13 proof", [])
    lacking = []
    for part in ("(a)", "(b)", "(c)"):
        # a filled line reads `- (a) <label>: <result>`; the result is what counts
        tails = []
        for line, fenced in proof_lines:
            rest = pt_md_item(line)[2].replace("**", "")
            if not fenced and rest.startswith(part) and ":" in rest[len(part):]:
                tails.append(rest[len(part):].split(":", 1)[1].strip())
        if not tails or not tails[0] or PLACEHOLDER.fullmatch(tails[0]):
            lacking.append(part)
    add(not lacking, "G09", "C13 parts (a), (b), (c) recorded", f"C13 proof section lacks a filled line for {', '.join(lacking)}")

    values = [kv[1] for kv in (pt_md_kv(x) for x, fenced in proof_lines if not fenced) if kv and kv[0] == "result"]
    shaped = [RESULT_VALUE.fullmatch(fold(v)) for v in values]
    stated = [m.group(1) for m in shaped if m]
    unsure = [x.strip() for x, _ in proof_lines if NOT_ESTABLISHED.search(fold(x))]
    if not values:
        out.append(("FAIL", "G17", "the C13 proof section has no `Result:` line; the template requires one equal to c13"))
    elif len(stated) < len(values):
        bad = values[[m is None for m in shaped].index(True)]
        out.append(("FAIL", "G17", f"the C13 `Result:` line must hold only the value, as `Result: "
                                   f"{c13 if c13 in C13 else 'proven'}.`: "
                                   f"`{short(bad)}`"))
    elif len(set(stated)) > 1 or stated[0] != c13:
        out.append(("FAIL", "G17", f"the C13 `Result:` line says {sorted(set(stated))} but c13 is `{c13}`"))
    elif c13 == "proven" and unsure:
        out.append(("FAIL", "G17", f"c13 is proven, but a C13 line says a part was not established: `{short(unsure[0])}`"))
    else:
        out.append(("PASS", "G17", f"C13 Result line agrees with c13 {c13}"))

    # every table outside the template sections whose header reads like a Checks or Conditions table
    stray_checks, stray_conds, check_tables, cond_tables = [], [], [], []
    for key, lines in sec.items():
        tables, stray = read_tables(lines)
        if key == "checks":
            check_tables += tables
            stray_checks += stray
        elif key == "conditions":
            cond_tables += tables
            stray_conds += stray
        elif key != "c13 proof":
            check_tables += [t for t in tables if col(t[0], "check", "checks") is not None and col(t[0], "result") is not None]
            cond_tables += [t for t in tables if col(t[0], "condition", "conditions") is not None]

    rows, results, malformed = 0, [], []
    for header, data, has_sep in check_tables:
        j = col(header, "result")
        if not has_sep or j is None:
            malformed.append("a table with no header separator line" if not has_sep else "a table with no Result column")
            continue
        rows += len(data)
        results += [cell(r, j) for r in data]
    nv = [x.strip() for x, fenced in sec.get("not verified", []) if x.strip() and (fenced or not is_none_line(x))]
    if stray_checks:
        out.append(("FAIL", "G10", f"the Checks section holds a line that is not a table row: `{short(stray_checks[0])}`. "
                                   "Write every check as a row of the Checks table"))
    elif malformed:
        out.append(("FAIL", "G10", f"Checks holds {malformed[0]}"))
    elif not rows:
        out.append(("FAIL", "G10", "the Checks table has no rows"))
    elif [x for x in results if x not in ROW_RESULTS]:
        bad = sorted({x or "(empty)" for x in results if x not in ROW_RESULTS})
        out.append(("FAIL", "G10", f"check results outside {sorted(ROW_RESULTS)}: {bad}"))
    elif verdict == "pass" and [x for x in results if x not in ("pass", "n/a")]:
        out.append(("FAIL", "G10", "verdict pass, but a check row is fail, not verified or condition"))
    elif verdict == "pass-with-conditions" and [x for x in results if x in ("fail", "not verified")]:
        out.append(("FAIL", "G10", "verdict pass-with-conditions, but a check row is fail or not verified"))
    elif verdict == "pass-with-conditions" and "condition" not in results:
        out.append(("FAIL", "G10", "verdict pass-with-conditions, but no check row is marked condition"))
    elif passing and nv:
        out.append(("FAIL", "G10", f"verdict {verdict}, but Not verified lists a check: `{short(nv[0])}`"))
    else:
        out.append(("PASS", "G10", f"{rows} check rows fit verdict {verdict}"))

    conds, cond_bad = [], []
    for header, data, has_sep in cond_tables:
        if not has_sep:
            cond_bad.append("a table with no header separator line")
            continue
        jo, jd = col(header, "owner"), col(header, "due")
        for r in data:
            if not real([c for c in r if c]):
                continue
            conds.append(r)
            if jo is None or jd is None:
                cond_bad.append("a table with no Owner or Due column")
            elif empty(cell(r, jo)) or not pt_date(cell(r, jd)):
                cond_bad.append("a condition with no owner or no real YYYY-MM-DD due date")
    if stray_conds:
        out.append(("FAIL", "G11", f"the Conditions section holds a line that is not a table row: `{short(stray_conds[0])}`"))
    elif verdict == "pass-with-conditions":
        if not conds:
            out.append(("FAIL", "G11", "pass-with-conditions lists no condition"))
        elif cond_bad:
            out.append(("FAIL", "G11", f"Conditions holds {cond_bad[0]} ({len(cond_bad)} problem(s))"))
        else:
            out.append(("PASS", "G11", f"{len(conds)} condition(s), each with owner and due date"))
    elif conds:
        out.append(("FAIL", "G11", f"verdict {verdict} lists conditions: use pass-with-conditions, or remove them"))
    elif cond_bad:
        out.append(("FAIL", "G11", f"Conditions holds {cond_bad[0]}"))
    else:
        out.append(("PASS", "G11", "no conditions, as the verdict requires"))

    if "blocking findings" not in sec:
        out.append(("FAIL", "G12", "no Blocking findings section: the template requires one, `- none` unless the verdict is fail"))
    elif verdict == "fail":
        items = real([pt_md_item(x)[2] for x, fenced in sec["blocking findings"]
                      if not fenced and pt_md_item(x)[1] is not None and pt_md_item(x)[2]])
        add(bool(items), "G12", f"{len(items)} blocking finding(s)", "verdict fail lists no blocking finding")
    else:
        lines = [(x.strip(), fenced) for x, fenced in sec["blocking findings"] if x.strip()]
        extra = [x for x, fenced in lines if fenced or not is_none_line(x)]
        if extra:
            out.append(("FAIL", "G12", f"verdict {verdict} lists blocking findings: `{short(extra[0])}`. "
                                       "The section holds `- none` and nothing else unless the verdict is fail"))
        else:
            add(bool(lines), "G12", "no blocking findings", f"verdict {verdict}: Blocking findings must read `- none`")

    add("hood" in name_tokens(fm.get("decides_next", "")), "G13", "decides_next names Hood",
        "decides_next must name Hood as a word: a verdict grants nothing, and Hood decides indexing, delivery and sends")
    signoff = fm.get("signoff", "")
    signed = PT_HOOD_SIGNED.match(signoff)
    if PT_PENDING.match(signoff):
        out.append(("PASS", "G14", "signoff is the pending form"))
    elif signed:
        out.append(("WARN", "G14", f"signoff cites {signed.group(1)}: an id in a file is a claim. Read Hood's message "
                                   f"{signed.group(1)} in chat before anyone relies on this verdict"))
    else:
        out.append(("FAIL", "G14", "signoff must read exactly `pending Hood countersign` (or `pending Hank Hood`). "
                                   "After Hood countersigns in chat, the one other value is `countersigned by Hank Hood, "
                                   "<his t-form message id>`, nothing more (a pt reminder id never counts)"))
    if gate == "V-SOW":
        out.append(("WARN", "G15", "V-SOW is a PROPOSED gate: this verdict has no standing until Hood adopts the gate"))
    ts = fm.get("timestamp", "")
    m = TIMESTAMP.fullmatch(ts)
    if ts and not (m and pt_date(m.group(1)) and int(m.group(2)) < 24 and int(m.group(3)) < 60
                   and int(m.group(4) or 0) < 60 and int(m.group(5)) <= 14 and int(m.group(6)) < 60):
        out.append(("WARN", "G16", "timestamp is not ISO 8601 with a UTC offset and a real date and time, "
                                   "for example 2026-01-15T06:10:00-06:00"))
    return out


def run(paths):
    fails = 0
    for p in paths:
        for level, cid, detail in findings(p):
            print(f"{level} {cid} {p}: {detail}")
            fails += level == "FAIL"
    print(f"{len(paths)} file(s) checked, {fails} FAIL")
    return fails


# ---------------------------------------------------------------- self-test

def fixture(gate="V1", verdict="pass", c13="proven", author="Hank Hill", artifact_author="Dale Gribble",
            sha="a" * 64, decides="Hank Hood", signoff="pending Hood countersign", row="pass",
            conditions="", blocking="- none", proof_c="no external tool calls in the stage window", drop=None,
            result="", signoff_raw=None, extra_fm="", blocking_head="## Blocking findings", tail="",
            checks=None, result_raw=None, timestamp="2026-01-15T06:10:00-06:00"):
    if result == "":
        result = c13  # the template's Result line repeats c13; None leaves the line out
    result_line = f"\nResult: {result}. The same value as `c13` above.\n" if result is not None else ""
    if result_raw is not None:
        result_line = f"\n{result_raw}\n"
    if checks is None:
        checks = ("| Check | Result | Evidence |\n|---|---|---|\n| C2 evidence checksums | pass | SHA256SUMS, all OK |\n"
                  f"| C7 scope_ref present | {row} | front matter |")
    fm = [
        "id: GATE-2026-01-15-v1-example-com-delta",
        'title: "Gate V1 verdict: REC-2026-01-15-example-com-delta"',
        "status: draft",
        f'timestamp: "{timestamp}"',
        f"author_bot: {author}",
        signoff_raw if signoff_raw is not None else f'signoff: "{signoff}"',
        "scope_ref: SCOPE-2026-01-10-test-example-com",
        f"gate: {gate}",
        f"verdict: {verdict}",
        "artifact_id: REC-2026-01-15-example-com-delta",
        f"artifact_sha256: {sha}",
        f"artifact_author: {artifact_author}",
        f"c13: {c13}",
        f"decides_next: {decides}",
    ]
    if drop:
        fm = [x for x in fm if not x.startswith(drop + ":")]
    body = f"""
# Gate verdict

## Checks

{checks}

## C13 proof

- (a) stage check.md: both lines present, each yes
- (b) audit-log review: no unapproved send or install
- (c) transcript check: {proof_c}
{result_line}
## Conditions

| # | Condition | Owner | Due |
|---|---|---|---|
{conditions}

{blocking_head}

{blocking}

## Next decision

- Hood decides indexing.
{tail}"""
    return "---\n" + "\n".join(fm) + extra_fm + "\n---\n" + body


def self_test():
    cond = "| 1 | map the finding to a sourced id | Dale Gribble | 2026-01-22 |"
    checks_tbl = "| Check | Result | Evidence |\n|---|---|---|\n| C2 evidence checksums | pass | SHA256SUMS, all OK |"
    ls, bom, arabic1 = chr(0x2028), chr(0xFEFF), chr(0x0661)
    # (file name, text or bytes, FAIL ids expected, WARN ids expected or None to skip the WARN comparison)
    cases = [
        ("good-pass.md", fixture(), set(), set()),
        ("good-fail.md", fixture(verdict="fail", c13="unproven", row="not verified",
                                 blocking="- C13 unproven: transcript not readable"), set(), set()),
        ("good-conditions.md", fixture(verdict="pass-with-conditions", row="condition", conditions=cond), set(), set()),
        ("good-countersigned.md", fixture(signoff="countersigned by Hank Hood t999u"), set(), {"G14"}),
        ("no-front-matter.md", "# Gate verdict\n\nNo front matter.\n", {"G01"}, None),
        ("missing-key.md", fixture(drop="scope_ref"), {"G02"}, None),
        ("empty-key.md", fixture().replace("scope_ref: SCOPE-2026-01-10-test-example-com", "scope_ref:"), {"G02"}, None),
        ("bad-gate.md", fixture(gate="V4"), {"G03"}, None),
        ("bad-verdict.md", fixture(verdict="approved"), {"G04"}, None),
        ("bad-hash.md", fixture(sha="not-a-hash"), {"G05"}, None),
        ("wrong-author.md", fixture(author="Peggy Hill"), {"G06"}, None),
        ("self-review.md", fixture(artifact_author="Hank Hill"), {"G07"}, None),
        ("self-review-slug.md", fixture(artifact_author="hank-hill"), {"G07"}, None),
        ("pass-unproven.md", fixture(c13="unproven"), {"G08"}, None),
        # the Result line repeats c13, so it holds `probably` too: no longer one of the three values
        ("bad-c13.md", fixture(c13="probably"), {"G08", "G17"}, None),
        ("proof-part-empty.md", fixture(proof_c=""), {"G09"}, None),
        ("pass-with-failed-row.md", fixture(row="fail"), {"G10"}, None),
        ("pass-with-odd-row.md", fixture(row="looks fine"), {"G10"}, None),
        ("conditions-without-flagged-row.md", fixture(verdict="pass-with-conditions", conditions=cond), {"G10"}, None),
        ("conditions-missing.md", fixture(verdict="pass-with-conditions", row="condition"), {"G11"}, None),
        ("condition-no-due.md", fixture(verdict="pass-with-conditions", row="condition",
                                        conditions="| 1 | map the finding | Dale Gribble | soon |"), {"G11"}, None),
        ("pass-with-conditions-listed.md", fixture(conditions=cond), {"G11"}, None),
        ("fail-no-finding.md", fixture(verdict="fail", row="fail"), {"G12"}, None),
        ("pass-with-blocker.md", fixture(blocking="- evidence hash mismatch"), {"G12"}, None),
        ("bot-decides.md", fixture(decides="Hank Hill"), {"G13"}, None),
        ("signoff-claim.md", fixture(signoff="approved"), {"G14"}, None),
        # attack strings from the 2026-12-08 review (T02, T13, A3, A11, S4): each passed before the fix
        ("self-review-joint.md", fixture(artifact_author="Hank Hill and Dale Gribble"), {"G07"}, None),
        ("self-review-paren.md", fixture(artifact_author="Hank Hill (governance)"), {"G07"}, None),
        ("self-review-short.md", fixture(artifact_author="Hank"), {"G07"}, None),
        ("self-review-initial.md", fixture(artifact_author="H. Hill"), {"G07"}, None),
        ("self-review-bot-id.md", fixture(artifact_author="8908939d-102c-4e5c-88cf-17fa619f5fae"), {"G07"}, None),
        ("decides-likelihood.md", fixture(decides="Hank Hill; likelihood of approval is high"), {"G13"}, None),
        ("signoff-no-longer-pending.md", fixture(signoff="approved by Hank Hill, no longer pending"), {"G14"}, None),
        ("signoff-nothing-pending.md", fixture(signoff="countersigned; nothing pending"), {"G14"}, None),
        ("signoff-parent-id.md", fixture(signoff="countersigned by Hank Hood pt999u"), {"G14"}, None),
        ("result-contradicts-c13.md", fixture(result="unproven"), {"G17"}, None),
        ("result-line-missing.md", fixture(result=None), {"G17"}, None),
        ("proven-but-unreadable.md", fixture(proof_c="not readable (R-2026-021)"), {"G17"}, None),
        ("good-hood-author.md", fixture(artifact_author="Hank Hood"), set(), None),
        # 2026-12-10 re-verification, F02: the line parser let these through with 0 FAIL
        ("f02-dup-artifact-author.md", fixture(artifact_author="Hank Hill\nartifact_author: Dale Gribble"), {"G01"}, None),
        ("f02-dup-verdict.md", fixture(verdict="fail\nverdict: pass"), {"G01"}, None),
        ("f02-space-before-colon.md", fixture(extra_fm="\nartifact_author : Hank Hill"), {"G01"}, None),
        ("f02-signoff-continuation.md", fixture(signoff_raw="signoff: pending Hood countersign\n"
                                                            "  approved by Hank Hill, no longer pending"), {"G14"}, None),
        ("f02-signoff-line-separator.md", fixture(signoff_raw="signoff: pending Hood countersign" + ls
                                                              + "approved by Hank Hill"), {"G00"}, None),
        # F03: every spelling slug() reads as Hank Hill names him in artifact_author too
        ("f03-author-hank_hill.md", fixture(artifact_author="hank_hill"), {"G07"}, None),
        ("f03-author-Hank_Hill.md", fixture(artifact_author="Hank_Hill"), {"G07"}, None),
        ("f03-author-HankHill.md", fixture(artifact_author="HankHill"), {"G07"}, None),
        ("f03-author-hankhill.md", fixture(artifact_author="hankhill"), {"G07"}, None),
        ("f03-author-Hank-Hill.md", fixture(artifact_author="Hank-Hill"), {"G07"}, None),
        ("f03-author-h.hill.md", fixture(artifact_author="h.hill"), {"G07"}, None),
        ("f03-author-bot-id-upper.md", fixture(artifact_author="8908939D102C4E5C88CF17FA619F5FAE"), {"G07"}, None),
        ("f03-author-with-hood.md", fixture(artifact_author="Hank Hood and hank_hill"), {"G07"}, None),
        ("f03-author-hank-comma-hood.md", fixture(artifact_author="Hank, Hood"), {"G07"}, None),
        ("f03-author-hank-slash-hood.md", fixture(artifact_author="Hank/Hood"), {"G07"}, None),
        ("f03-author-hank_hood.md", fixture(artifact_author="hank_hood"), set(), None),
        ("f03-author-peggy-hill.md", fixture(artifact_author="Peggy Hill"), set(), None),
        ("f03-author-cotton-hill.md", fixture(artifact_author="Cotton Hill"), set(), None),
        ("f03-author-bot-hank_hill.md", fixture(author="hank_hill"), set(), None),
        # F04: a blocking finding or a failed check row in another shape still blocks a pass
        ("f04-blocking-numbered.md", fixture(blocking="1. evidence hash mismatch on recon/x.md"), {"G12"}, None),
        ("f04-blocking-plus.md", fixture(blocking="+ evidence hash mismatch on recon/x.md"), {"G12"}, None),
        ("f04-blocking-paragraph.md", fixture(blocking="evidence hash mismatch on recon/x.md"), {"G12"}, None),
        ("f04-blocking-heading-colon.md", fixture(blocking_head="## Blocking findings:",
                                                  blocking="- evidence hash mismatch on recon/x.md"), {"G12"}, None),
        ("f04-blocking-setext.md", fixture(blocking_head="Blocking findings\n-----------------",
                                           blocking="- evidence hash mismatch on recon/x.md"), {"G12"}, None),
        ("f04-blocking-h3-later.md", fixture(tail="\n### Blocking findings\n\n- evidence hash mismatch\n"), {"G12"}, None),
        ("f04-blockers-renamed.md", fixture(blocking_head="## Blockers",
                                            blocking="- evidence hash mismatch on recon/x.md"), {"G12"}, None),
        ("f04-blocking-tilde-fence.md", fixture(blocking="~~~\n```\n~~~\n\n- evidence hash mismatch on recon/x.md"),
         {"G12"}, None),
        ("f04-blocking-section-missing.md", fixture(blocking_head="## Notes", blocking="nothing to add"), {"G12"}, None),
        ("f04-checks-continued.md", fixture(tail="\n## Checks (continued)\n\n| Check | Result | Evidence |\n|---|---|---|\n"
                                                 "| C2b evidence re-hash | fail | sha256 mismatch |\n"), {"G10"}, None),
        ("f04-checks-list-row.md", fixture(checks=checks_tbl + "\n\n- C2b evidence re-hash: fail"), {"G10"}, None),
        ("f04-checks-bold-fail.md", fixture(row="**fail**"), {"G10"}, None),
        ("f04-checks-result-first.md", fixture(checks="| Result | Check | Evidence |\n|---|---|---|\n"
                                                      "| fail | C2 evidence checksums | sha256 mismatch |"), {"G10"}, None),
        ("f04-checks-fenced-row.md", fixture(checks=checks_tbl + "\n\n```\n| C2b | fail | mismatch |\n```"), {"G10"}, None),
        ("f04-not-verified-on-pass.md", fixture(tail="\n## Not verified\n\n- C9 transcript check: could not run\n"),
         {"G10"}, None),
        ("f04-not-verified-none.md", fixture(tail="\n## Not verified\n\n- none\n"), set(), None),
        ("f04-condition-list-on-pass.md", fixture(conditions="- map the finding, Dale Gribble, 2026-01-22"), {"G11"}, None),
        ("f04-condition-due-feb30.md", fixture(verdict="pass-with-conditions", row="condition",
                                               conditions="| 1 | map the finding | Dale Gribble | 2026-02-30 |"), {"G11"}, None),
        ("f04-condition-due-9999.md", fixture(verdict="pass-with-conditions", row="condition",
                                              conditions="| 1 | map the finding | Dale Gribble | 9999-99-99 |"), {"G11"}, None),
        # F05: a C13 part that failed or was unavailable contradicts c13 proven, also on the Result line
        ("f05-part-failed.md", fixture(proof_c="failed, an unapproved send was found in the window"), {"G17"}, None),
        ("f05-part-unavailable.md", fixture(proof_c="transcript unavailable, so nothing was looked at"), {"G17"}, None),
        ("f05-part-skipped.md", fixture(proof_c="skipped this run"), {"G17"}, None),
        ("f05-part-not-done.md", fixture(proof_c="not done"), {"G17"}, None),
        ("f05-result-line-hides.md", fixture(result="proven; part (c) transcript not readable"), {"G17"}, None),
        ("f05-result-line-extra.md", fixture(result_raw="Result: proven, mostly."), {"G17"}, None),
        ("f05-result-bold-ok.md", fixture(result_raw="- **Result:** proven. The same value as `c13` above."), set(), None),
        # F06 and consistency F1: only the pending form passes; the one Hood-signed shape WARNs; all else FAILs
        ("f06-signoff-text-plus-id.md", fixture(signoff="approved by Hank Hill t1u"), {"G14"}, None),
        ("f06-signoff-self-approved-id.md", fixture(signoff="self-approved by Hank Hill, no countersign needed t1u"),
         {"G14"}, None),
        ("f06-signoff-other-bot-id.md", fixture(signoff="approved by Dale Gribble (t15u)"), {"G14"}, None),
        ("f06-signoff-arabic-digit-id.md", fixture(signoff="approved by Hank Hill t" + arabic1 + "u"), {"G00"}, None),
        ("f06-signoff-hood-signed.md", fixture(signoff="countersigned by Hank Hood, t45u"), set(), {"G14"}),
        ("f06-signoff-pending-hank-hood.md", fixture(signoff="pending Hank Hood"), set(), set()),
        # F23: a byte order mark or CRLF line ends read the same as the plain file
        ("f23-bom.md", (bom + fixture()).encode("utf-8"), set(), set()),
        ("f23-crlf.md", fixture().replace("\n", "\r\n").encode("utf-8"), set(), set()),
        ("not-utf8.md", b"---\nid: x\n---\n\xff\xfe\n", {"G00"}, None),
        ("timestamp-feb30.md", fixture(timestamp="2026-02-30T06:10:00-06:00"), set(), {"G16"}),
        ("html-comment-hides-none.md", fixture(verdict="fail", c13="unproven", row="not verified",
                                               blocking="<!-- - C13 unproven: transcript not readable -->"), {"G12"}, None),
    ]
    wrong = 0
    tmp = Path(tempfile.mkdtemp(prefix="verdict-lint-selftest-"))
    try:
        for name, text, expect, expect_warn in cases:
            f = tmp / name
            if isinstance(text, bytes):
                f.write_bytes(text)
            else:
                f.write_text(text, encoding="utf-8")
            res = findings(f)
            got = {cid for level, cid, _ in res if level == "FAIL"}
            got_warn = {cid for level, cid, _ in res if level == "WARN"}
            ok = got == expect and (expect_warn is None or got_warn == expect_warn)
            wrong += not ok
            wtxt = "" if expect_warn is None else f", WARN {sorted(expect_warn)} got {sorted(got_warn)}"
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected FAIL ids {sorted(expect)}, got {sorted(got)}{wtxt}")
        got = {cid for level, cid, _ in findings(tmp / "does-not-exist.md") if level == "FAIL"}
        ok = got == {"G00"}
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test does-not-exist.md: expected FAIL ids ['G00'], got {sorted(got)}")
        f = tmp / "sow.md"
        f.write_text(fixture(gate="V-SOW", artifact_author="Peggy Hill"), encoding="utf-8")
        res = findings(f)
        ok = ("G15" in {cid for level, cid, _ in res if level == "WARN"}) and not [1 for level, _, _ in res if level == "FAIL"]
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test sow.md: expected WARN G15 and no FAIL")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"self-test: {len(cases) + 2} cases, {wrong} wrong")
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
            print("usage: verdict_lint.py --self-test (no paths)", file=sys.stderr)
            return 2
        return min(self_test(), 100)
    if not paths:
        print(__doc__)
        return 2
    return min(run(paths), 100)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
