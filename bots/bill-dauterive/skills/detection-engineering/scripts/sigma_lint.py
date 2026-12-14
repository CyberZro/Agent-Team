#!/usr/bin/env python3
"""Structural lint of a Sigma-style detection rule. PROPOSED, form checks only.

    python3 -I -B scripts/sigma_lint.py RULE [RULE ...]
    python3 -I -B scripts/sigma_lint.py --self-test

RULE is a YAML rule file, or a DET record (a `.md` file). In a record, every fenced ```yaml
block outside an HTML comment is linted as one rule, and the record's front matter must parse.

What it checks is the pack's working subset of the Sigma rule format, recalled, not re-verified
against the upstream specification. No copy of the specification is pinned in the pack, and this
script was written without one. A pinned copy is needed to go further (field names per log
source, value modifiers, the log source taxonomy, tag shapes, filters and correlation rules):
Phase C. A 0 FAIL result says the rule is well formed under this subset. It does not say that a
backend accepts it, that its fields exist in the log source, or that it detects anything.

The YAML reader is minimal and strict. It reads block mappings, block lists (also a list of
mappings), plain, single-quoted and double-quoted values, `|` and `>` block values, and comments.
It refuses, rather than guesses, anything else: an anchor (&), an alias (*), a tag (!), a flow
collection ([...] or {...}, an empty `[]` too), a directive (%), a second document (a later
`---`, or `...`), a tab in the indentation, a duplicate key, a complex key (?), a key with a space
before its colon, a plain value continued on the next line, a plain value holding `: `, a quoted
value that does not close on its line, and an escape other than \\\\ and \\" in a double-quoted
value. A refused rule FAILs SG02 and is not checked further.

Files are read with the pack's shared strict reader (_tools/packtext.py, copied below): a file
that is not UTF-8, holds a hidden or line-breaking character (a zero-width space, U+2028) or a
word that mixes scripts (a Cyrillic letter in a field name) is unreadable. In a record, HTML
comments are blanked before any block is read, so a rule hidden in a comment never counts.

  SG00  FAIL  the file is readable under those rules; a record's front matter parses
  SG01  FAIL  a rule was found: a record has a ```yaml block outside HTML comments, and the
              rule is not empty. A run that checked no rule never passes.
  SG02  FAIL  the rule stays inside the reader's subset (above)
  SG03  FAIL  the top level is a mapping, and `title` is a non-empty single value
  SG04  FAIL  `id` has the UUID shape: 8-4-4-4-12 hex digits
  SG05  FAIL  `status` is one of: stable, test, experimental, deprecated, unsupported
  SG06  FAIL  `logsource` is a mapping with at least one of product, category and service
              filled; each of them, when present, is a single value
  SG07  FAIL  `detection` is a mapping with a `condition` (one value, or a list of values);
              every other key under it is a search identifier name (letters, digits, _ and -,
              not starting with a digit or -); each condition reads as names, `not`, `and`,
              `or`, parentheses and `N of X` or `all of X`, X being a name, a pattern with `*`
              or `them`. `condition` and `timeframe` are not identifiers.
        WARN  an operator not written in lower case; a `|` in a condition (an aggregation): the
              part after it is not checked
  SG08  FAIL  every name in a condition is a detection key, and every `*` pattern matches one
        WARN  a detection key that no condition uses
  SG09  FAIL  no selection is empty: each is a mapping or a list; not a single value, not an
              empty list item, not a list item that is itself a list
  SG10  FAIL  `level`, when present, is one of: informational, low, medium, high, critical
        WARN  `level` is missing
  SG11  FAIL  in a record whose front matter says `detection_status: candidate`, the rule's
              `status` is `experimental` (the record's own rule, references/detection-record.md)
  SG12  WARN  `tags` is not empty: every framework id in it must come from a sourced mapping
              (framework-mapping). This lint does not check ids.

The two closed sets (SG05, SG10) and the key list are the pack's working subset, recalled, not
re-verified. Unknown top-level keys are not checked. Operators are matched in any case.

Standard library only. No network, no subprocess. Reads only the files named on the command
line; writes nothing except inside a temporary directory during --self-test. One line per
finding, `PASS|WARN|FAIL <id> <where>: <detail>`, where `where` is the file, or `file#blockN` for
the Nth yaml block of a record. Exit code = number of FAIL lines, capped at 100
(_meta/schema.md, section 4). An unknown option, no file, or --self-test or -h beside anything
else exits 2 and reads nothing.
"""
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

STATUS = ("stable", "test", "experimental", "deprecated", "unsupported")  # recalled, not re-verified
LEVEL = ("informational", "low", "medium", "high", "critical")            # recalled, not re-verified
LOGSOURCE_KEYS = ("product", "category", "service")
RESERVED = ("condition", "timeframe")  # keys under detection that are not search identifiers
UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$", re.A)
NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*$", re.A)
PATTERN_RE = re.compile(r"^[A-Za-z0-9_*-]+$", re.A)
PLAIN_KEY = re.compile(r"^([A-Za-z0-9_$][A-Za-z0-9_.|/$-]*(?: [A-Za-z0-9_.|/$-]+)*):(?: +(.*))?$", re.A)
QUOTED_KEY = re.compile(r"""^('(?:[^']|'')*'|"[^"\\]*"):(?: +(.*))?$""", re.A)
SPACED_KEY = re.compile(r"""^(?:[A-Za-z0-9_$][^:#'"]*?|'[^']*'|"[^"]*") +:(?: |$)""", re.A)
BLOCK_HEAD = re.compile(r"^([|>])([+-]?)(?: +#.*)?$", re.A)
FENCE = re.compile(r"^( {0,3})(`{3,}|~{3,})[ \t]*([^`\s]*)[^`]*$", re.A)


class Refused(Exception):
    """The text is outside the reader's subset. Carries the file line number."""

    def __init__(self, line, why):
        super().__init__(f"line {line}: {why}")


class Subset:
    """A minimal strict reader for the YAML a Sigma-style rule uses. Refuses what it does not read."""

    def __init__(self, numbered):
        self.L = [[n, t] for n, t in numbered]
        self.n = len(self.L)

    def line(self, i):
        return self.L[i][0]

    def indent(self, i):
        t = self.L[i][1]
        return len(t) - len(t.lstrip(" "))

    def content(self, i):
        s = self.L[i][1].strip()
        return bool(s) and not s.startswith("#")

    def skip(self, i):
        while i < self.n and not self.content(i):
            i += 1
        return i

    def is_seq(self, i):
        s = self.L[i][1].lstrip(" ")
        return s == "-" or s.startswith("- ") or s.startswith("-\t")

    def prescan(self):
        """Tabs, directives and document markers, before anything is read."""
        first = self.skip(0)
        for i in range(self.n):
            n, t = self.L[i]
            if t.strip() and "\t" in t[:len(t) - len(t.lstrip(" \t"))]:
                raise Refused(n, "a tab in the indentation: indent with spaces only")
            if t.startswith("%"):
                raise Refused(n, "a directive (%): one plain rule per file")
            marker = t.rstrip(" ")
            if marker in ("---", "...") or t.startswith("--- ") or t.startswith("... "):
                if i == first and marker == "---":
                    self.L[i][1] = ""  # one leading document marker is allowed
                    continue
                raise Refused(n, "a second document or a document marker: one rule per file, no `---` or `...` after it")

    def document(self):
        """-> (value, empty)."""
        self.prescan()
        i = self.skip(0)
        if i >= self.n:
            return None, True
        if self.indent(i) != 0:
            raise Refused(self.line(i), "the first line is indented")
        text = self.L[i][1]
        if not self.is_seq(i) and not (PLAIN_KEY.match(text) or QUOTED_KEY.match(text)) \
                and not SPACED_KEY.match(text) and ":" not in text:
            value = self.scalar(text.strip(), self.line(i))
            i += 1
        else:
            value, i = self.block(i, 0)
        i = self.skip(i)
        if i < self.n:
            raise Refused(self.line(i), "text after the end of the rule, or indented wrongly")
        return value, False

    def block(self, i, ind):
        return self.seq(i, ind) if self.is_seq(i) else self.mapping(i, ind)

    def split_key(self, i):
        text, n = self.L[i][1].strip(" "), self.line(i)
        m = QUOTED_KEY.match(text)
        if m:
            q = m.group(1)
            key = q[1:-1].replace("''", "'") if q[0] == "'" else q[1:-1]
        else:
            m = PLAIN_KEY.match(text)
            if not m:
                if text.startswith("?"):
                    raise Refused(n, "a complex key (?): write `key: value`")
                if SPACED_KEY.match(text):
                    raise Refused(n, "a space before the colon of a key: write `key: value`")
                raise Refused(n, "not a `key: value` line (a space must follow the colon)")
            key = m.group(1)
        rest = (m.group(2) or "").strip()
        if rest.startswith("#"):
            rest = ""
        return key, rest

    def after_value(self, i, ind):
        """i is the line after a single value; a deeper line under it is a continuation."""
        j = self.skip(i)
        if j < self.n and self.indent(j) > ind:
            raise Refused(self.line(j), "a line indented under a value: a plain value continued on the next"
                                        " line, or a key placed too deep. Write the value on one line, or use `|`")
        return i

    def nested(self, i, ind, same_indent_list):
        """Value of a key or list item with nothing after it on its own line."""
        j = self.skip(i + 1)
        if j < self.n and (self.indent(j) > ind or (same_indent_list and self.indent(j) == ind and self.is_seq(j))):
            return self.block(j, self.indent(j))
        return None, i + 1

    def mapping(self, i, ind):
        out = {}
        while True:
            i = self.skip(i)
            if i >= self.n or self.indent(i) < ind:
                return out, i
            if self.indent(i) > ind:
                raise Refused(self.line(i), "indented more than the key above it")
            if self.is_seq(i):
                raise Refused(self.line(i), "a list item where a key was expected")
            key, rest = self.split_key(i)
            if key in out:
                raise Refused(self.line(i), f"duplicate key `{key}`: a reader would keep only one of them")
            if not rest:
                value, i = self.nested(i, ind, True)
            elif rest[0] in "|>":
                value, i = self.block_value(i, rest, ind)
            else:
                value = self.scalar(rest, self.line(i))
                i = self.after_value(i + 1, ind)
            out[key] = value

    def seq(self, i, ind):
        out = []
        while True:
            i = self.skip(i)
            if i >= self.n or self.indent(i) < ind:
                return out, i
            if self.indent(i) > ind:
                raise Refused(self.line(i), "indented more than the list item above it")
            if not self.is_seq(i):
                return out, i
            text = self.L[i][1]
            after = text[ind + 1:]
            rest = after.strip(" ")
            if not rest or rest.startswith("#"):
                value, i = self.nested(i, ind, False)
            elif rest == "-" or rest.startswith("- "):
                raise Refused(self.line(i), "a list inside a list item on one line: write it as a nested block")
            elif PLAIN_KEY.match(rest) or QUOTED_KEY.match(rest) or SPACED_KEY.match(rest) or rest.startswith("?"):
                col = ind + 1 + len(after) - len(after.lstrip(" "))
                self.L[i][1] = " " * col + after.lstrip(" ")  # the item's mapping starts where its first key is
                value, i = self.mapping(i, col)
            elif rest[0] in "|>":
                value, i = self.block_value(i, rest, ind)
            else:
                value = self.scalar(rest, self.line(i))
                i = self.after_value(i + 1, ind)
            out.append(value)

    def block_value(self, i, head, ind):
        n = self.line(i)
        if not BLOCK_HEAD.match(head):
            raise Refused(n, "a block value header other than `|` or `>` (with an optional + or -)")
        lines, j, cind = [], i + 1, None
        while j < self.n:
            t = self.L[j][1]
            if not t.strip():
                lines.append("")
                j += 1
                continue
            k = self.indent(j)
            if cind is None:
                if k <= ind:
                    break
                cind = k
            if k < cind:
                if k > ind:
                    raise Refused(self.line(j), "a line less indented than the first line of its block value")
                break
            lines.append(t[cind:])
            j += 1
        return "\n".join(lines).strip("\n"), j

    @staticmethod
    def scalar(text, n):
        c = text[0]
        for chars, what in (("&", "an anchor (&)"), ("*", "an alias (*)"), ("!", "a tag (!)"),
                            ("[{", "a flow collection ([...] or {...}): write a block list or mapping"),
                            ("%@`", "a reserved character at the start of a value: quote the value"),
                            ("|>", "a block value header inside a list or after text")):
            if c in chars:
                raise Refused(n, what)
        if c == "?" and (len(text) == 1 or text[1] == " "):
            raise Refused(n, "a complex key (?)")
        if c in "'\"":
            return Subset.quoted(text, n)
        m = re.search(r"[ \t]#", text)
        value = (text[:m.start()] if m else text).rstrip()
        if ": " in value or value.endswith(":"):
            raise Refused(n, "`: ` inside a plain value: quote the value")
        if value in ("-",) or value.startswith("- "):
            raise Refused(n, "a list item written after a key on the same line")
        return value

    @staticmethod
    def quoted(text, n):
        q, out, i = text[0], [], 1
        while i < len(text):
            ch = text[i]
            if q == "'" and ch == "'":
                if text[i + 1:i + 2] == "'":
                    out.append("'")
                    i += 2
                    continue
                break
            if q == '"' and ch == "\\":
                nxt = text[i + 1:i + 2]
                if nxt not in ("\\", '"'):
                    raise Refused(n, f"the escape \\{nxt} in a double-quoted value: only \\\\ and \\\" are read."
                                     " Use single quotes for a backslash")
                out.append(nxt)
                i += 2
                continue
            if q == '"' and ch == '"':
                break
            out.append(ch)
            i += 1
        else:
            raise Refused(n, "a quoted value that does not close on its line")
        rest = text[i + 1:]
        if rest.strip() and not re.match(r"^[ \t]+#", rest):
            raise Refused(n, "text after the closing quote")
        return "".join(out)


def parse_rule(text, first_line):
    """-> (value, empty) or raises Refused."""
    numbered = [(first_line + k, t) for k, t in enumerate(text.split("\n"))]
    return Subset(numbered).document()


def yaml_blocks(body, first_line):
    """-> ([(line of the first rule line, text)], error or None). Fenced ```yaml blocks only."""
    lines, out, i = body.split("\n"), [], 0
    while i < len(lines):
        m = FENCE.match(lines[i])
        if not m:
            i += 1
            continue
        pad, fence, info = len(m.group(1)), m.group(2), m.group(3).lower()
        close = re.compile("^ {0,3}" + re.escape(fence[0]) + "{" + str(len(fence)) + r",}[ \t]*$")
        j = i + 1
        while j < len(lines) and not close.match(lines[j]):
            j += 1
        if info in ("yaml", "yml"):
            if j >= len(lines):
                return out, f"line {first_line + i}: a ```yaml block that never closes"
            text = "\n".join(l[pad:] if l[:pad].strip() == "" else l.lstrip(" ") for l in lines[i + 1:j])
            out.append((first_line + i + 1, text))
        i = j + 1
    return out, None


def condition_refs(cond):
    """-> (problems, warnings, names, patterns, them). Light grammar: operands and operators alternate."""
    problems, warnings, names, patterns, them = [], [], [], [], False
    text = cond
    if "|" in text:
        text = text.split("|", 1)[0]
        warnings.append("a `|` in the condition (an aggregation): the part after it is not checked")
    toks = re.findall(r"\(|\)|[^\s()]+", text)
    if not toks:
        return ["the condition is empty"], warnings, names, patterns, them
    want, depth, i = "operand", 0, 0
    while i < len(toks):
        t, low = toks[i], toks[i].lower()
        if low in ("and", "or", "not", "of", "all", "them") and t != low:
            warnings.append(f"operator `{t}` is not lower case")
        if want == "operand":
            if t == "(":
                depth += 1
            elif low == "not":
                pass
            elif low == "all" or re.fullmatch(r"[0-9]+", t, re.A):
                target = toks[i + 2] if i + 2 < len(toks) else None
                if i + 1 >= len(toks) or toks[i + 1].lower() != "of" or target is None:
                    problems.append(f"`{t}` must be followed by `of` and a name, a pattern or `them`")
                    break
                if target.lower() == "them":
                    them = True
                elif PATTERN_RE.match(target) and target.lower() not in ("and", "or", "not", "of", "all"):
                    patterns.append(target)
                else:
                    problems.append(f"`{t} of` is followed by `{target}`, not a name, a pattern or `them`")
                    break
                i += 2
                want = "operator"
            elif NAME_RE.match(t) and low not in ("and", "or", "of", "them"):
                names.append(t)
                want = "operator"
            else:
                problems.append(f"expected a name, `not`, `(` or `N of X`, found `{t}`"
                                + (" (a `*` pattern needs `1 of` or `all of` before it)" if "*" in t else ""))
                break
        else:
            if t == ")":
                depth -= 1
                if depth < 0:
                    problems.append("a `)` with no `(` before it")
                    break
            elif low in ("and", "or"):
                want = "operand"
            else:
                problems.append(f"expected `and`, `or` or `)`, found `{t}`")
                break
        i += 1
    else:
        if want == "operand":
            problems.append("the condition ends where a name was expected")
        elif depth:
            problems.append("a `(` that never closes")
    return problems, warnings, names, patterns, them


def single(v):
    return isinstance(v, str)


def checks(rule, where, front):
    """-> list of (level, id, where, detail) for one parsed rule."""
    out = []

    def add(level, cid, detail):
        out.append((level, cid, where, detail))

    if not isinstance(rule, dict):
        add("FAIL", "SG03", "the rule is not a mapping of keys at the top level")
        return out
    title = rule.get("title")
    if single(title) and title.strip():
        add("PASS", "SG03", "title present")
    else:
        add("FAIL", "SG03", "`title` is missing" if title is None else "`title` is empty or not a single value")
    rid = rule.get("id")
    if single(rid) and UUID_RE.match(rid):
        add("PASS", "SG04", "id has the UUID shape")
    else:
        add("FAIL", "SG04", "`id` is missing" if rid is None else f"`id` `{rid}` is not a UUID (8-4-4-4-12 hex)")
    status = rule.get("status")
    if single(status) and status in STATUS:
        add("PASS", "SG05", f"status `{status}`")
    else:
        add("FAIL", "SG05", ("`status` is missing" if status is None else f"`status` `{status}` is not one of")
            + " " + ", ".join(STATUS))
    ls = rule.get("logsource")
    if not isinstance(ls, dict):
        add("FAIL", "SG06", "`logsource` is missing or not a mapping")
    else:
        bad = [k for k in LOGSOURCE_KEYS if k in ls and not single(ls[k])]
        filled = [k for k in LOGSOURCE_KEYS if single(ls.get(k)) and ls[k].strip()]
        if bad:
            add("FAIL", "SG06", "logsource " + ", ".join(f"`{k}`" for k in bad) + " must be a single value")
        elif not filled:
            add("FAIL", "SG06", "logsource names none of product, category, service")
        else:
            add("PASS", "SG06", "logsource " + ", ".join(f"{k}={ls[k]}" for k in filled))
    det = rule.get("detection")
    if not isinstance(det, dict):
        add("FAIL", "SG07", "`detection` is missing or not a mapping")
    else:
        out.extend(detection_checks(det, where))
    level = rule.get("level")
    if level is None:
        add("WARN", "SG10", "`level` is missing: the record's Priority section sets it")
    elif single(level) and level in LEVEL:
        add("PASS", "SG10", f"level `{level}`")
    else:
        add("FAIL", "SG10", f"`level` `{level}` is not one of " + ", ".join(LEVEL))
    tags = rule.get("tags")
    if tags not in (None, ""):
        add("WARN", "SG12", "`tags` is not empty: each framework id must come from a sourced mapping"
                            " (framework-mapping); this lint does not check ids")
    if front is not None and front.get("detection_status") == "candidate":
        if status == "experimental":
            add("PASS", "SG11", "candidate record, rule status experimental")
        else:
            add("FAIL", "SG11", f"the record says `detection_status: candidate`, so the rule status must be"
                                f" `experimental`, not `{status}`")
    return out


def detection_checks(det, where):
    out = []

    def add(level, cid, detail):
        out.append((level, cid, where, detail))

    keys = [k for k in det if k not in RESERVED]
    sels = [k for k in keys if NAME_RE.match(k)]
    bad = False
    for k in keys:
        if not NAME_RE.match(k):
            bad = True
            add("FAIL", "SG07", f"`{k}` under detection is not a search identifier name: a field goes inside a"
                                " named selection")
    cond = det.get("condition")
    conds = [cond] if single(cond) else cond if isinstance(cond, list) and cond and all(map(single, cond)) else None
    if conds is None:
        add("FAIL", "SG07", "`condition` is missing" if cond is None else "`condition` is not a value or a list of values")
        out.extend(selection_checks(det, sels, where))
        return out
    names, patterns, them, cond_bad = [], [], False, False
    for c in conds:
        problems, warnings, n, p, t = condition_refs(c)
        for w in dict.fromkeys(warnings):
            add("WARN", "SG07", f"condition `{c}`: {w}")
        for pr in problems:
            cond_bad = True
            add("FAIL", "SG07", f"condition `{c}`: {pr}")
        names += n
        patterns += p
        them = them or t
    if not bad and not cond_bad:
        add("PASS", "SG07", f"detection has {len(sels)} identifier(s) and {len(conds)} condition(s)")
    missing = False
    used = set(sels) if them else set()
    for nm in dict.fromkeys(names):
        if nm in det and nm not in RESERVED:
            used.add(nm)
        else:
            missing = True
            add("FAIL", "SG08", f"the condition names `{nm}`, which is not a detection key")
    for pat in dict.fromkeys(patterns):
        rx = re.compile("^" + ".*".join(re.escape(part) for part in pat.split("*")) + "$")
        hit = [k for k in sels if rx.match(k)]
        if not hit:
            missing = True
            add("FAIL", "SG08", f"the pattern `{pat}` matches no detection key")
        used.update(hit)
    if not missing and not cond_bad:
        add("PASS", "SG08", "every name in the condition is a detection key")
    for k in sels:
        if k not in used and not cond_bad:  # a condition that did not read gives no fair count of what it uses
            add("WARN", "SG08", f"`{k}` is never used by a condition")
    out.extend(selection_checks(det, sels, where))
    return out


def selection_checks(det, sels, where):
    out = []
    for k in sels:
        v, why = det[k], None
        if v is None:
            why = "is empty"
        elif single(v):
            why = "is a single value: write a mapping of fields or a list"
        elif isinstance(v, list):
            if any(item is None for item in v):
                why = "has an empty list item"
            elif any(isinstance(item, list) for item in v):
                why = "has a list item that is itself a list"
        if why:
            out.append(("FAIL", "SG09", where, f"selection `{k}` {why}"))
    if not any(lvl == "FAIL" for lvl, *_ in out):
        out.append(("PASS", "SG09", where, f"{len(sels)} selection(s), none empty"))
    return out


def lint_rule(text, where, first_line, front):
    try:
        rule, empty = parse_rule(text, first_line)
    except Refused as e:
        return [("FAIL", "SG02", where, f"{e}; the reader refuses rather than guess")]
    if empty:
        return [("FAIL", "SG01", where, "the rule is empty: nothing was checked")]
    return [("PASS", "SG02", where, "YAML inside the reader's subset")] + checks(rule, where, front)


def findings(path):
    """-> list of (level, id, where, detail) for one file."""
    where = str(path)
    text, err = pt_read(path)
    if err:
        return [("FAIL", "SG00", where, err if err.startswith("cannot read") else f"cannot read: {err}")]
    if where.lower().endswith((".md", ".markdown")):
        lines, front, start = text.split("\n"), None, 0
        if lines[0].rstrip(" \t") == "---":
            front, start, ferr = pt_front_matter(text)
            if ferr:
                return [("FAIL", "SG00", where, f"front matter does not parse: {ferr}")]
        body = pt_strip_comments("\n".join(lines[start:]))
        blocks, berr = yaml_blocks(body, start + 1)
        if berr:
            return [("FAIL", "SG02", where, berr)]
        if not blocks:
            return [("FAIL", "SG01", where, "no ```yaml block outside HTML comments: no rule was checked")]
        out = []
        for k, (line, block) in enumerate(blocks, 1):
            out += lint_rule(block, f"{where}#block{k}", line, front)
        return out
    return lint_rule(text, where, 1, None)


def run(paths):
    fails = warns = 0
    for p in paths:
        for level, cid, where, detail in findings(p):
            print(f"{level} {cid} {where}: {detail}")
            fails += level == "FAIL"
            warns += level == "WARN"
    print(f"{len(paths)} file(s) checked, {fails} FAIL, {warns} WARN")
    return fails


def parse_args(args):
    """-> ("self-test" | "help" | "run", files), or None for a usage error (exit 2)."""
    if args == ["--self-test"]:
        return ("self-test", [])
    if args in (["-h"], ["--help"]):
        return ("help", [])
    if not args or any(a.startswith("-") for a in args):
        return None
    return ("run", list(args))


# ---------------------------------------------------------------------------------------------
# Self-test. Written before the checks (test first); every fixture is fictional.

GOOD = """title: Unlisted process reads the memory of the example credential service
id: 6f1c2a9e-3b4d-4e5f-8a7b-0c1d2e3f4a5b
status: experimental
description: Candidate rule for DET-2026-12-13-example; untested.
references:
  - DET-2026-12-13-example
author: Bill Dauterive (candidate, untested)
date: 2026-12-13
logsource:
  category: process_access
  product: windows
detection:
  selection:
    TargetImage|endswith: '\\examplecred.exe'
    AccessKind:
      - 'read-memory'
      - 'read-and-query'
  filter_backup:
    SourceImage: 'C:\\Program Files\\ExampleBackup\\agent.exe'
    SourceUser: 'EXAMPLE\\svc-backup'
  condition: selection and not filter_backup
falsepositives:
  - the example backup agent, filtered by path and account
level: high
"""

COND = "  condition: selection and not filter_backup\n"


def _md(rule, front="---\nid: DET-2026-12-13-example\nstatus: draft\ndetection_status: candidate\n---\n"):
    return front + "\n# DET-2026-12-13-example - unlisted process reads the credential service\n\n" \
        "## 10. Rule (Sigma)\n\n```yaml\n" + rule + "```\n\n## 11. Other formats\n\nnone\n"


def _without(text, line_start):
    return "".join(l for l in text.splitlines(True) if not l.startswith(line_start))


def _fixture_cases():
    """-> [(name, suffix, content or None for a missing file, expected FAIL ids)]."""
    g = GOOD
    z, cyr_e = chr(0x200B), chr(0x0435)
    two = g.replace("  selection:\n", "  selection_a:\n").replace(
        "  filter_backup:\n", "  selection_b:\n    SourceImage|endswith: '\\\\example.exe'\n  filter_backup:\n")
    return [
        # a good rule, as a YAML file and as a DET record
        ("good-yaml", ".yml", g, set()),
        ("good-det-record", ".md", _md(g), set()),
        ("good-with-leading-document-marker", ".yml", "---\n" + g, set()),
        ("good-crlf", ".yml", g.replace("\n", "\r\n"), set()),
        # SG00: unreadable
        ("missing-file", ".yml", None, {"SG00"}),
        ("not-utf8", ".yml", g.encode("utf-8").replace(b"Candidate rule", b"Candid\xe9 rule"), {"SG00"}),
        ("zero-width-space", ".yml", g.replace("Candidate rule", "Candidate" + z + " rule"), {"SG00"}),
        ("line-separator", ".yml", g.replace("Candidate rule", "Candidate" + chr(0x2028) + "rule"), {"SG00"}),
        ("homoglyph-in-key", ".yml", g.replace("  selection:\n", "  s" + cyr_e + "lection:\n"), {"SG00"}),
        ("record-front-matter-duplicate-key", ".md", _md(g, "---\nid: a\nid: b\n---\n"), {"SG00"}),
        # SG01: nothing to check (H4)
        ("record-without-yaml-block", ".md", "---\nid: DET-x\n---\n# DET-x\n\nNo rule yet.\n", {"SG01"}),
        ("record-with-kql-block-only", ".md", "# DET-x\n\n```kusto\nExampleTable\n| take 1\n```\n", {"SG01"}),
        ("record-rule-only-in-html-comment", ".md", "# DET-x\n\n<!--\n```yaml\n" + g + "```\n-->\n", {"SG01"}),
        ("empty-yaml-file", ".yml", "", {"SG01"}),
        ("comments-only-yaml", ".yml", "# nothing here\n\n   # nor here\n", {"SG01"}),
        ("empty-yaml-block-in-record", ".md", "# DET-x\n\n```yaml\n```\n", {"SG01"}),
        # SG02: outside the reader's subset, refused rather than guessed
        ("anchor", ".yml", g.replace("  selection:\n", "  selection: &sel\n"), {"SG02"}),
        ("alias", ".yml", g.replace("  - the example backup agent, filtered by path and account\n", "  - *fp\n"),
         {"SG02"}),
        ("tag", ".yml", g.replace("level: high", "level: !!str high"), {"SG02"}),
        ("empty-flow-sequence", ".yml", g + "tags: []\n", {"SG02"}),
        ("flow-mapping", ".yml", g.replace("logsource:\n  category: process_access\n  product: windows\n",
                                          "logsource: {category: process_access, product: windows}\n"), {"SG02"}),
        ("second-document", ".yml", g + "---\n" + g, {"SG02"}),
        ("document-end-marker", ".yml", g + "...\n", {"SG02"}),
        ("directive", ".yml", "%YAML 1.2\n---\n" + g, {"SG02"}),
        ("tab-in-indentation", ".yml", g.replace("  category:", "\tcategory:"), {"SG02"}),
        ("duplicate-condition-key", ".yml", g.replace(COND, COND + "  condition: selection\n"), {"SG02"}),
        ("duplicate-top-level-key", ".yml", g + "level: low\n", {"SG02"}),
        ("duplicate-quoted-and-plain-key", ".yml", g.replace("level: high", "level: high\n'level': low"), {"SG02"}),
        ("plain-value-continued", ".yml", g.replace("description: Candidate rule for DET-2026-12-13-example; untested.\n",
                                                    "description: Candidate rule\n  continued on a second line\n"),
         {"SG02"}),
        ("double-quoted-escape", ".yml", g.replace("'\\examplecred.exe'", '"\\x41examplecred.exe"'), {"SG02"}),
        ("unclosed-quote", ".yml", g.replace("'\\examplecred.exe'", "'\\examplecred.exe"), {"SG02"}),
        ("space-before-colon", ".yml", g.replace("level: high", "level : high"), {"SG02"}),
        ("colon-space-in-plain-value", ".yml", g.replace("Candidate rule for DET-2026-12-13-example; untested.",
                                                         "Candidate rule: untested"), {"SG02"}),
        ("complex-key", ".yml", g.replace("level: high", "? level\n: high"), {"SG02"}),
        ("key-without-space-after-colon", ".yml", g.replace("level: high", "level:high"), {"SG02"}),
        ("indent-between-levels", ".yml", g.replace("    AccessKind:\n", "   AccessKind:\n"), {"SG02"}),
        ("first-line-indented", ".yml", "  " + g.replace("\n", "\n  "), {"SG02"}),
        ("block-value-with-indent-number", ".yml", g.replace(
            "description: Candidate rule for DET-2026-12-13-example; untested.\n",
            "description: |2\n  Candidate rule\n"), {"SG02"}),
        ("unclosed-yaml-fence-in-record", ".md", "# DET-x\n\n```yaml\n" + g, {"SG02"}),
        ("list-in-list-on-one-line", ".yml", g.replace("  - DET-2026-12-13-example\n", "  - - DET-2026-12-13-example\n"),
         {"SG02"}),
        # SG03: top level and title
        ("top-level-list", ".yml", "- title: example\n", {"SG03"}),
        ("top-level-single-value", ".yml", "just one line of text\n", {"SG03"}),
        ("missing-title", ".yml", _without(g, "title:"), {"SG03"}),
        ("empty-title", ".yml", g.replace("title: Unlisted process reads the memory of the example credential service",
                                          "title: ''"), {"SG03"}),
        ("title-is-a-list", ".yml", g.replace("title: Unlisted process reads the memory of the example credential service",
                                              "title:\n  - a\n  - b"), {"SG03"}),
        # SG04: id
        ("short-uuid", ".yml", g.replace("0c1d2e3f4a5b", "0c1d2e3f4a5"), {"SG04"}),
        ("det-id-in-place-of-uuid", ".yml", g.replace("6f1c2a9e-3b4d-4e5f-8a7b-0c1d2e3f4a5b", "DET-2026-12-13-example"),
         {"SG04"}),
        ("missing-id", ".yml", _without(g, "id:"), {"SG04"}),
        # SG05: status
        ("status-not-in-set", ".yml", g.replace("status: experimental", "status: production"), {"SG05"}),
        ("status-wrong-case", ".yml", g.replace("status: experimental", "status: Experimental"), {"SG05"}),
        ("missing-status", ".yml", _without(g, "status:"), {"SG05"}),
        # SG06: logsource
        ("logsource-definition-only", ".yml", g.replace("  category: process_access\n  product: windows\n",
                                                        "  definition: a sensor on every host\n"), {"SG06"}),
        ("logsource-empty-product", ".yml", g.replace("  category: process_access\n  product: windows\n",
                                                      "  product: ''\n"), {"SG06"}),
        ("logsource-product-is-a-list", ".yml", g.replace("  product: windows\n", "  product:\n    - windows\n"),
         {"SG06"}),
        ("missing-logsource", ".yml", g.replace("logsource:\n  category: process_access\n  product: windows\n", ""),
         {"SG06"}),
        # SG07: detection and condition grammar
        ("missing-detection", ".yml", g.split("detection:\n")[0] + "level: high\n", {"SG07"}),
        ("missing-condition", ".yml", g.replace(COND, ""), {"SG07"}),
        ("empty-condition", ".yml", g.replace(COND, "  condition: ''\n"), {"SG07"}),
        ("field-directly-under-detection", ".yml", g.replace("  selection:\n    TargetImage|endswith:",
                                                             "  TargetImage|endswith:").replace(
            "    AccessKind:\n      - 'read-memory'\n      - 'read-and-query'\n", ""), {"SG07", "SG08"}),
        ("condition-dangling-operator", ".yml", g.replace(COND, "  condition: selection and\n"), {"SG07"}),
        ("condition-unbalanced-parenthesis", ".yml", g.replace(COND, "  condition: (selection and not filter_backup\n"),
         {"SG07"}),
        ("condition-wildcard-without-of", ".yml", g.replace(COND, "  condition: selection* and not filter_backup\n"),
         {"SG07"}),
        ("condition-of-without-target", ".yml", g.replace(COND, "  condition: selection and 1 of\n"), {"SG07"}),
        ("condition-two-names-no-operator", ".yml", g.replace(COND, "  condition: selection filter_backup\n"), {"SG07"}),
        # SG08: names in the condition
        ("condition-unknown-name", ".yml", g.replace(COND, "  condition: selection and not filter_backups\n"), {"SG08"}),
        ("condition-pattern-matches-nothing", ".yml", g.replace(COND, "  condition: 1 of sel_* and not filter_backup\n"),
         {"SG08"}),
        ("condition-list-one-unknown", ".yml", g.replace(COND, "  condition:\n    - selection and not filter_backup\n"
                                                         "    - selection and not filter_other\n"), {"SG08"}),
        # SG09: empty selections
        ("empty-selection", ".yml", g.replace("  filter_backup:\n    SourceImage: 'C:\\Program Files\\ExampleBackup\\agent.exe'\n"
                                              "    SourceUser: 'EXAMPLE\\svc-backup'\n", "  filter_backup:\n"), {"SG09"}),
        ("single-value-selection", ".yml", g.replace("  filter_backup:\n    SourceImage: 'C:\\Program Files\\ExampleBackup\\agent.exe'\n"
                                                     "    SourceUser: 'EXAMPLE\\svc-backup'\n",
                                                     "  filter_backup: agent.exe\n"), {"SG09"}),
        ("selection-list-empty-item", ".yml", g.replace(COND, "  keywords:\n    - 'example text'\n    -\n"
                                                        "  condition: selection and not filter_backup and not keywords\n"),
         {"SG09"}),
        ("list-item-comment-then-nested-list", ".yml", g.replace(COND, "  keywords:\n    - # an item that is a list\n"
                                                                 "      - 'a'\n"
                                                                 "  condition: selection and not filter_backup and not keywords\n"),
         {"SG09"}),
        ("selection-list-of-lists", ".yml", g.replace(COND, "  keywords:\n    -\n      - 'a'\n"
                                                      "  condition: selection and not filter_backup and not keywords\n"),
         {"SG09"}),
        # SG10: level
        ("level-not-in-set", ".yml", g.replace("level: high", "level: severe"), {"SG10"}),
        # SG11: the record's own rule
        ("candidate-record-with-stable-rule", ".md", _md(g.replace("status: experimental", "status: stable")), {"SG11"}),
        ("tested-record-with-test-rule", ".md", _md(g.replace("status: experimental", "status: test"),
                                                     "---\nid: DET-x\ndetection_status: tested\n---\n"), set()),
        ("yaml-file-has-no-record-status", ".yml", g.replace("status: experimental", "status: stable"), set()),
        # well formed variants that must pass
        ("one-of-them", ".yml", two.replace(COND, "  condition: 1 of them\n"), set()),
        ("wildcard-pattern", ".yml", two.replace(COND, "  condition: 1 of selection_* and not filter_backup\n"), set()),
        ("parentheses", ".yml", g.replace(COND, "  condition: (selection) and not (filter_backup)\n"), set()),
        ("condition-as-list", ".yml", g.replace(COND, "  condition:\n    - selection and not filter_backup\n"), set()),
        ("list-of-mappings-selection", ".yml", g.replace(
            "  selection:\n    TargetImage|endswith: '\\examplecred.exe'\n    AccessKind:\n      - 'read-memory'\n"
            "      - 'read-and-query'\n",
            "  selection:\n    - TargetImage|endswith: '\\examplecred.exe'\n      AccessKind: 'read-memory'\n"
            "    - TargetImage|endswith: '\\examplecred2.exe'\n"), set()),
        ("keyword-list-selection", ".yml", g.replace(COND, "  keywords:\n    - 'example text'\n"
                                                     "  condition: selection and not filter_backup and not keywords\n"),
         set()),
        ("literal-block-value", ".yml", g.replace("description: Candidate rule for DET-2026-12-13-example; untested.\n",
                                                  "description: |\n  Candidate rule.\n\n  # this line is text, not a comment\n"),
         set()),
        ("folded-block-value-in-list", ".yml", g.replace("  - the example backup agent, filtered by path and account\n",
                                                         "  - >-\n    the example backup agent,\n    filtered by path\n"),
         set()),
        ("inline-comment", ".yml", g.replace("level: high", "level: high  # reviewed by a person"), set()),
        ("quoted-key", ".yml", g.replace("    SourceUser:", "    'Source User':"), set()),
        ("double-quoted-allowed-escapes", ".yml", g.replace("'\\examplecred.exe'", '"\\\\examplecred \\"x\\".exe"'), set()),
        ("list-at-key-indent", ".yml", g.replace("references:\n  - DET-2026-12-13-example\n",
                                                 "references:\n- DET-2026-12-13-example\n"), set()),
        ("comment-lines-anywhere", ".yml", g.replace("detection:\n", "# the rule\ndetection:\n      # an odd comment\n"),
         set()),
        # records with more than one block, and a rule hidden in a comment beside a visible one
        ("record-two-blocks-one-bad", ".md", _md(g) + "\n```yaml\n" + g.replace("0c1d2e3f4a5b", "0c1d") + "```\n",
         {"SG04"}),
        ("record-hidden-good-visible-bad", ".md", "# DET-x\n\n<!--\n```yaml\n" + g + "```\n-->\n\n```yaml\n"
         + g.replace("status: experimental", "status: production") + "```\n", {"SG05"}),
    ]


def _warn_cases():
    """-> [(name, content, expected WARN ids)]. Each must have no FAIL."""
    g = GOOD
    return [
        ("good-has-no-warn", g, set()),
        ("unused-selection", g.replace(COND, "  filter_other:\n    SourceImage: 'x.exe'\n" + COND), {"SG08"}),
        ("missing-level", _without(g, "level:"), {"SG10"}),
        ("tags-present", g + "tags:\n  - example.tag\n", {"SG12"}),
        ("upper-case-operator", g.replace(COND, "  condition: selection AND NOT filter_backup\n"), {"SG07"}),
        ("aggregation-pipe", g.replace(COND, "  condition: selection | count() by SourceImage > 5\n"), {"SG07", "SG08"}),
    ]


def _argv_cases():
    return [
        ("unknown-option", ["--bogus", "r.yml"], None),
        ("unknown-option-after-file", ["r.yml", "--strict"], None),
        ("self-test-takes-nothing-else", ["--self-test", "r.yml"], None),
        ("help-takes-nothing-else", ["-h", "r.yml"], None),
        ("no-file", [], None),
        ("self-test-alone", ["--self-test"], ("self-test", [])),
        ("two-files", ["a.yml", "b.md"], ("run", ["a.yml", "b.md"])),
    ]


def self_test():
    tmp = Path(tempfile.mkdtemp(prefix="sigma-lint-selftest-"))
    wrong = total = 0
    try:
        for name, args, want in _argv_cases():
            try:
                got = parse_args(args)
            except Exception as e:  # a crash counts as wrong
                got = f"crash: {e.__class__.__name__}: {e}"
            ok = got == want
            wrong += not ok
            total += 1
            print(f"{'PASS' if ok else 'FAIL'} self-test argv {name}: expected {want!r}, got {got!r}")
        for name, suffix, content, expect in _fixture_cases():
            f = tmp / f"{name}{suffix}"
            if isinstance(content, bytes):
                f.write_bytes(content)
            elif content is not None:
                f.write_text(content, encoding="utf-8", newline="")
            try:
                got = {cid for level, cid, _, _ in findings(f) if level == "FAIL"}
            except Exception as e:  # a crash counts as wrong
                got = {f"crash: {e.__class__.__name__}: {e}"}
            ok = got == expect
            wrong += not ok
            total += 1
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected FAIL ids {sorted(expect)}, got {sorted(got)}")
        for name, content, expect in _warn_cases():
            f = tmp / f"warn-{name}.yml"
            f.write_text(content, encoding="utf-8")
            try:
                res = findings(f)
                fails = {cid for level, cid, _, _ in res if level == "FAIL"}
                warns = {cid for level, cid, _, _ in res if level == "WARN"}
            except Exception as e:  # a crash counts as wrong
                fails, warns = {f"crash: {e.__class__.__name__}"}, set()
            ok = not fails and warns == expect
            wrong += not ok
            total += 1
            print(f"{'PASS' if ok else 'FAIL'} self-test warn {name}: expected WARN ids {sorted(expect)} and no FAIL,"
                  f" got WARN {sorted(warns)}, FAIL {sorted(fails)}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"self-test: {total} cases, {wrong} wrong")
    return wrong


def main():
    parsed = parse_args(sys.argv[1:])
    if parsed is None:
        print("usage: sigma_lint.py RULE [RULE ...] | --self-test | --help", file=sys.stderr)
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
