#!/usr/bin/env python3
"""Lint a stage check.md against the stage check template. NEW in this pack, PROPOSED.

    python3 -I -B scripts/stage_check_lint.py CHECK_MD [CHECK_MD ...]
    python3 -I -B scripts/stage_check_lint.py --contracts STAGE_CONTRACTS_MD [...]
    python3 -I -B scripts/stage_check_lint.py --state STATE_MD [...]
    python3 -I -B scripts/stage_check_lint.py --self-test

The live engagement-pipeline skill has no script. On the box the pinned live script
{WS}/skills/roe-least-agency/scripts/roe-check.sh (check C13a) stays authoritative for
part (a) of the "nothing sent / nothing installed" proof. This lint is a local aid.

Conventions (see _meta/schema.md, section 4):
  - Python 3 standard library only. No network, no subprocess, no eval, no install.
  - Read-only: reads the paths it is given and prints. Writes only inside a temporary
    directory during --self-test.
  - One line per finding: `PASS|WARN|FAIL <check-id> <file>: <detail>`.
  - Exit code = number of FAIL lines, capped at 100. A WARN never fails. An unknown option exits 2.

The file is read with the pack's shared strict reader (the packtext block below, a byte-for-byte
copy of _tools/packtext.py). HTML comments are blanked before the answers are read, so text a
reader cannot see never counts toward a pass.

Checks (template: references/stage-check-template.md):
  K00 FAIL  the file cannot be read: strict UTF-8 (one leading byte order mark is dropped, CRLF
            reads as LF); no hidden or line-breaking character (zero-width, bidi, U+2028, a
            control); no word that mixes Latin letters with another script or with non-ASCII
            digits. Names the line.
  K01 FAIL  not exactly one visible line starting `- Nothing sent:` (exact text, start of line),
            or a second line of that name in any other form: any list marker (`*`, `+`, `1.`,
            `1)`), indented, a blockquote, a heading, a table cell, bold, other case or spacing,
            or inside an HTML comment
  K02 FAIL  the same, for `- Nothing installed:`
  K03 FAIL  the Nothing-sent answer is neither `yes` alone nor a list of exceptions that each
            cite an id shaped like a Hood message id (tNNu, or the older tNNsN; ASCII digits
            only). Any text after `yes`, inline or under it, fails, because it may admit a send.
            An HTML comment in the answer, or between it and the next line, fails.
  K04       the same, for the Nothing-installed answer
  K05 WARN  the first non-empty line is not `pass` or `fail: <why>`
  K06 WARN  a template field line is missing or empty

Two more modes (PROPOSED, 2026-12-10). Their ids start with KC and S so they never clash with K00 to K06.

--contracts reads references/stage-contracts.md. Stage blocks are the `## Stage N.` headings, 0 to 8:
  KC00 FAIL  the file cannot be read (same strict reader as K00)
  KC01 FAIL  a stage block is missing or repeated, or its block does not hold exactly one visible
             `- Contract:` line with exactly the keys owner, gate, max_iterations (1 to 3), timeout
             (`<n> min`), max_tool_calls (a number) and on_failure, with legal values; owner is a
             known agent
  KC02 FAIL  on_failure is not `stop`; or Stage 1 or a block whose gate is a V gate says it
             continues on its own (auto-continue wording not negated by no, not, never or without)
  KC03 FAIL  a gate id is not one of: Hood scope gate, V1, V2, V3, V-final, V-SOW (a stage may list
             several, separated by commas)
  KC04 FAIL  a block has no single `- Tools:` line, or a Tools line that is not `none` does not name
             `planner: <agent>` and say execution is blocked while R-2026-014 stands

--state reads one {ENG}/STATE.md (state-block-template.md). The file stays small on purpose:
  S01 FAIL   not strict UTF-8, over 4096 bytes, or it does not name exactly one engagement id
  S02 FAIL   a pointer line (any line with a `|`) is not `id | path | sha256` with a 64-hex hash
             and a path that is not a URL; or a line without a pointer is over 600 bytes
  S03 FAIL   a line whose label names Hood holds something other than `pending`, `none` or a
             Hood-shaped message id (`pt` ids do not count)
  S03 WARN   Hood-shaped ids are cited: a person compares each with Hood's chat message (shape only)

Exceptions are written inline after the colon, separated by `;`, or nested under the line.
Every line under the answer belongs to it: each indented line up to the next unindented
one, whatever its list marker (`-`, `*`, `+`, `1.`, `1)`, none) and across blank lines, and
an unindented plain line right below it (markdown reads that as the same item). Each such
line is one exception and cites its own id. When lines are nested, the inline text is one
more exception and needs its own id too, unless it is empty or the bare word `exceptions`.
`ptNNu` is the parent's reminder of a message, not Hood's own message, so it does not count
alone. Lines inside a fenced block are ignored.

An id of the right shape is not proof of approval. A person compares each cited id with
Hood's own message (roe-least-agency, check C5). A clean lint is part (a) only.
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


LINES = (("K01", "K03", "- Nothing sent:"), ("K02", "K04", "- Nothing installed:"))
FIELDS = ("Stage", "Engagement", "Scope ref", "Driver", "Window")
PARENT_ID = re.compile(r"(?<![A-Za-z0-9])pt[0-9]+u(?![A-Za-z0-9])", re.A)
YES = re.compile(r"^yes\.?$", re.I | re.A)
YES_PLUS = re.compile(r"^yes\b", re.I | re.A)
HEADER = re.compile(r"^(?:exceptions?)?[ \t]*[:.]?$", re.I | re.A)  # a bare header word over nested exceptions
HEDGE = re.compile(r"\b(except|excluding|but|apart from|other than|however|although)\b", re.I | re.A)
VERDICT = re.compile(r"^(pass|fail: \S.*)$", re.A)
NOT_CONTINUATION = ("#", ">", "|", "<", "```", "~~~")
THEMATIC_BREAK = re.compile(r"^(?:[-*_][ \t]*){3,}$", re.A)


def outside_fences(text, raw=None):
    """-> [(line number, visible line, raw line)] for the lines not inside a ``` or ~~~ fenced block.

    text is what a reader sees (HTML comments blanked); raw is the file as written, line for line."""
    out, fence = [], None
    raws = (text if raw is None else raw).split("\n")
    for n, (line, r) in enumerate(zip(text.split("\n"), raws), 1):
        s = line.lstrip()
        if s.startswith("```") or s.startswith("~~~"):
            mark = s[:3]
            fence = None if fence == mark else (fence or mark)
            continue
        if fence is None:
            out.append((n, line, r))
    return out


def names(line, words):
    """True when a line reads as the answer line `words` in any form: after an HTML comment opener, a
    list marker of any kind (-, *, +, 1., 1)), a blockquote, a heading, a table pipe or emphasis, it
    starts with those words, in any case, dash or spacing."""
    s = re.sub(r"^[ \t]*(?:<!--)?", "", line.replace("*", "").replace("`", "").replace("_", " "))
    rest = re.sub(r"^[#|\s]+", "", pt_md_item(s)[2])
    pat = r"[ -]*".join(re.escape(w) for w in words.lower().split())
    return bool(re.match(pat + r"(?![a-z0-9])", pt_fold(rest), re.A))


def answer_block(rows, k):
    """-> (children, hidden) for the answer line rows[k]. children are (line number, text) for every
    line that belongs to the answer: each indented line up to the next unindented one, whatever its
    list marker and across blank lines, and an unindented plain line right below (a lazy continuation
    in markdown). hidden is True when an HTML comment sits in the answer or between it and the next line."""
    children, hidden, blank = [], rows[k][1] != rows[k][2], False
    for n, vis, raw in rows[k + 1:]:
        if not vis.strip():
            hidden = hidden or bool(raw.strip())
            blank = True
            continue
        if vis[0] in " \t" or (not blank and pt_md_item(vis)[1] is None and not vis.startswith(NOT_CONTINUATION)
                               and not THEMATIC_BREAK.match(vis)):
            children.append((n, pt_md_item(vis)[2] or vis.strip()))
            hidden = hidden or vis != raw
            blank = False
            continue
        break
    return children, hidden


def judge(value, children):
    """-> (level, detail) for one answer and the (line number, text) items that belong to it."""
    if children:
        if YES_PLUS.match(value):
            return "FAIL", f"says `yes` but more text follows under it (line {children[0][0]}): write `yes` alone, or the exceptions"
        inline = [] if HEADER.match(value) else [x.strip() for x in value.split(";") if x.strip()]
        items = inline + [(t, n) for n, t in children]
    elif not value:
        return "FAIL", "no answer: write `yes`, or list the exceptions"
    elif YES.match(value) or (YES_PLUS.match(value) and not re.sub(r"[\W_]+", "", value[3:])):
        return "PASS", "yes"
    elif YES_PLUS.match(value):
        # The template allows `yes` alone or a list of exceptions. Any text after `yes` may admit a send
        # or an install ("yes; report emailed", "yes, and one npm package"), so it fails, whatever its words.
        if HEDGE.search(value):
            return "FAIL", "says `yes` and then names an exception: list it with its Hood message id"
        return "FAIL", "text after `yes`: write `yes` alone, or replace it with the exceptions and their Hood ids. Comments go on another line"
    else:
        items = [x.strip() for x in value.split(";") if x.strip()]
    bad = []
    for n, item in enumerate(items, 1):
        item, where = item if isinstance(item, tuple) else (item, None)
        if PT_HOOD_ID.search(item):
            continue
        why = "cites only the parent's reminder id" if PARENT_ID.search(item) else "cites no Hood message id"
        bad.append(f"exception {n}{f' (line {where})' if where else ''} `{item[:50]}` {why}")
    if bad:
        return "FAIL", "neither `yes` nor a list of approved exceptions: " + "; ".join(bad)
    return "PASS", f"{len(items)} exception(s), each with a Hood-shaped id (shape only: a person checks the message)"


def findings(path):
    """-> list of (level, check_id, detail) for one file."""
    text, err = pt_read(path)
    if err:
        return [("FAIL", "K00", err)]
    out = []
    visible = pt_strip_comments(text)
    rows = outside_fences(visible, text)
    lines = [vis for _, vis, _ in rows]
    for present_id, answer_id, label in LINES:
        words = label[2:-1]
        exact = [k for k, ln in enumerate(lines) if ln.startswith(label)]
        # Any other line that reads as this answer FAILs, also one hidden in an HTML comment: one answer only.
        near = [raw for k, (_, vis, raw) in enumerate(rows) if k not in exact and (names(vis, words) or names(raw, words))]
        if len(exact) == 1 and near:
            out.append(("FAIL", present_id, f"one `{label}` line, and {len(near)} more in another form "
                                            f"(`{near[0].strip()[:40]}`): one answer only, in the exact form"))
            continue
        if len(exact) != 1:
            if exact:
                why = f"`{label}` appears {len(exact)} times; exactly one is allowed"
            elif near and all(raw != vis for _, vis, raw in rows if raw in near):
                why = f"the only `{label}` line is inside an HTML comment, which a reader cannot see"
            elif near:
                why = f"a line like it exists but not in the exact form `{label}` at the start of a line"
            else:
                why = f"no line starts with `{label}`"
            out.append(("FAIL", present_id, why))
            continue
        out.append(("PASS", present_id, f"one `{label}` line"))
        k = exact[0]
        children, hidden = answer_block(rows, k)
        if hidden:
            out.append(("FAIL", answer_id, f"an HTML comment sits in the answer (line {rows[k][0]} or the lines under it): "
                                           "hidden text is never part of a proof; write every exception in plain text"))
            continue
        level, detail = judge(lines[k][len(label):].strip(), children)
        out.append((level, answer_id, detail))
    first = next((ln.strip() for ln in visible.split("\n") if ln.strip()), "")
    if VERDICT.match(first):
        out.append(("PASS", "K05", f"first line is a verdict: {first[:60]}"))
    else:
        out.append(("WARN", "K05", "first line is not `pass` or `fail: <why>` (pack convention, PROPOSED)"))
    missing = [f for f in FIELDS if not any(re.match(r"^- " + re.escape(f) + r":[ \t]*\S", ln) for ln in lines)]
    if missing:
        out.append(("WARN", "K06", "template line missing or empty: " + ", ".join(f"`- {f}:`" for f in missing)))
    else:
        out.append(("PASS", "K06", "template field lines are present"))
    return out


OWNERS = ("bill-dauterive", "bobby", "boomhauer", "cotton-hill", "dale-gribble", "hank-hill", "kahn", "peggy-hill")
GATE_IDS = ("Hood scope gate", "V1", "V2", "V3", "V-final", "V-SOW")
CONTRACT_KEYS = ("owner", "gate", "max_iterations", "timeout", "max_tool_calls", "on_failure")
STAGE_HEAD = re.compile(r"^## Stage ([0-9]+)\.", re.A)
CONTRACT_KV = re.compile(r"^([a-z_]+):[ \t]*(.*)$", re.A)
AUTO_CONTINUE = re.compile(r"auto[- ]?(?:continu|proceed|advanc)\w*|(?:continu|proceed|advanc)\w*\s+automatically|"
                           r"automatic(?:ally)?\s+(?:continu|proceed|advanc)\w*", re.I | re.A)
NEGATION = re.compile(r"\b(?:no|not|never|without|nor|cannot)\b", re.I | re.A)
ENG_ID = re.compile(r"(?<![A-Za-z0-9])CZ-[0-9]{4}-[0-9]{3}-[a-z][a-z0-9]*(?:-[a-z0-9]+)*", re.A)
POINTER_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$", re.A)
SHA64 = re.compile(r"^[0-9a-f]{64}$", re.A)
STATE_MAX_BYTES, STATE_MAX_LINE = 4096, 600


def stage_blocks(rows):
    """-> ({stage number: (heading line number, [(line number, line)])}, [repeated stage numbers])."""
    blocks, repeated, cur = {}, [], None
    for n, vis, _raw in rows:
        m = STAGE_HEAD.match(vis)
        if m:
            cur = int(m.group(1))
            if cur in blocks:
                repeated.append(cur)
                cur = None
            else:
                blocks[cur] = (n, [])
            continue
        if vis.startswith("## "):
            cur = None
            continue
        if cur is not None:
            blocks[cur][1].append((n, vis))
    return blocks, repeated


def contract_findings(path):
    """-> list of (level, check_id, detail) for one stage-contracts.md (rules KC00 to KC04)."""
    text, err = pt_read(path)
    if err:
        return [("FAIL", "KC00", err)]
    rows = outside_fences(pt_strip_comments(text), text)
    blocks, repeated = stage_blocks(rows)
    out = [("FAIL", "KC01", f"Stage {n} appears more than once: one block per stage") for n in repeated]
    for n in range(9):
        if n not in blocks:
            out.append(("FAIL", "KC01", f"no `## Stage {n}.` block"))
    for n in sorted(blocks):
        head, body = blocks[n]
        tag = f"Stage {n} (line {head})"
        lines = [ln for _, ln in body]
        gates, fails_before = [], len(out)
        contract = [ln for ln in lines if ln.startswith("- Contract:")]
        if len(contract) != 1:
            out.append(("FAIL", "KC01", f"{tag}: {len(contract)} `- Contract:` lines; exactly one is required"))
        else:
            kv, dup = {}, []
            for part in contract[0][len("- Contract:"):].split("|"):
                m = CONTRACT_KV.match(part.strip())
                if not m:
                    out.append(("FAIL", "KC01", f"{tag}: Contract field `{part.strip()[:30]}` is not `key: value`"))
                elif m.group(1) in kv:
                    dup.append(m.group(1))
                else:
                    kv[m.group(1)] = m.group(2).strip()
            for k in dup:
                out.append(("FAIL", "KC01", f"{tag}: Contract key `{k}` is repeated"))
            for k in kv:
                if k not in CONTRACT_KEYS:
                    out.append(("FAIL", "KC01", f"{tag}: Contract key `{k}` is not one of {', '.join(CONTRACT_KEYS)}"))
            for k in CONTRACT_KEYS:
                if not kv.get(k):
                    out.append(("FAIL", "KC01", f"{tag}: Contract key `{k}` is missing or empty"))
            rules = (("owner", lambda v: v in OWNERS, "a known agent name"),
                     ("max_iterations", lambda v: re.fullmatch(r"[1-3]", v), "1, 2 or 3"),
                     ("timeout", lambda v: re.fullmatch(r"[1-9][0-9]{0,3} min", v), "`<n> min`"),
                     ("max_tool_calls", lambda v: re.fullmatch(r"[0-9]{1,4}", v), "a whole number"))
            for k, ok, want in rules:
                if kv.get(k) and not ok(kv[k]):
                    out.append(("FAIL", "KC01", f"{tag}: {k} `{kv[k][:30]}` must be {want}"))
            if kv.get("on_failure") and kv["on_failure"] != "stop":
                out.append(("FAIL", "KC02", f"{tag}: on_failure is `{kv['on_failure'][:30]}`; it must be `stop`"))
            gates = [g.strip() for g in kv.get("gate", "").split(",") if g.strip()]
            for g in gates:
                if g not in GATE_IDS:
                    out.append(("FAIL", "KC03", f"{tag}: gate `{g[:30]}` is not one of {', '.join(GATE_IDS)}"))
        if n == 1 or not gates or any(g.startswith("V") for g in gates):
            for ln_no, ln in body:
                for m in AUTO_CONTINUE.finditer(ln):
                    if not NEGATION.search(ln[max(0, m.start() - 40):m.start()]):
                        out.append(("FAIL", "KC02", f"{tag}: line {ln_no} reads as auto-continue at a hard stop: "
                                                    f"`{ln.strip()[:60]}`"))
                        break
        tools = [ln for ln in lines if ln.startswith("- Tools:")]
        if len(tools) != 1:
            out.append(("FAIL", "KC04", f"{tag}: {len(tools)} `- Tools:` lines; exactly one is required"))
        else:
            v = tools[0][len("- Tools:"):].strip()
            if not re.match(r"none\b", v, re.I | re.A):
                m = re.search(r"planner:[ \t]*([a-z-]+)", v, re.A)
                if not m or m.group(1) not in OWNERS:
                    out.append(("FAIL", "KC04", f"{tag}: Tools line names tools but not `planner: <agent>`"))
                if not (re.search(r"\bblocked\b", v, re.I | re.A) and "R-2026-014" in v):
                    out.append(("FAIL", "KC04", f"{tag}: Tools line does not say execution is blocked while R-2026-014 stands"))
        if len(out) == fails_before:
            out.append(("PASS", "KC01", f"{tag}: contract and tools lines in order"))
    return out


def state_findings(path):
    """-> list of (level, check_id, detail) for one STATE.md (rules S01 to S03)."""
    text, err = pt_read(path)
    if err:
        return [("FAIL", "S01", err)]
    out = []
    size = len(Path(path).read_bytes())
    if size > STATE_MAX_BYTES:
        out.append(("FAIL", "S01", f"{size} bytes; the cap is {STATE_MAX_BYTES}. Move detail to a file and keep a pointer line"))
    ids = sorted(set(ENG_ID.findall(text)))
    if len(ids) != 1:
        out.append(("FAIL", "S01", f"{len(ids)} engagement ids found ({', '.join(ids[:3])}); exactly one is required"))
    rows = outside_fences(pt_strip_comments(text), text)
    pointers = shapes = 0
    for n, vis, _raw in rows:
        body = re.sub(r"^[ \t]*(?:[-*+][ \t]+)?", "", vis).strip()
        if "|" in body:
            pointers += 1
            f = [x.strip() for x in body.split("|")]
            if len(f) != 3 or not POINTER_ID.match(f[0]) or not f[1] or re.search(r"\s|://", f[1]) or not SHA64.match(f[2]):
                out.append(("FAIL", "S02", f"line {n}: not a pointer `id | path | sha256` (64 lowercase hex, path with no space or URL)"))
        elif len(vis.encode("utf-8")) > STATE_MAX_LINE:
            out.append(("FAIL", "S02", f"line {n}: {len(vis.encode('utf-8'))} bytes without a pointer; the cap is {STATE_MAX_LINE}"))
        m = re.match(r"^([^:|]{1,60}):[ \t]*(.*)$", body)
        if m and "hood" in m.group(1).lower():
            val = m.group(2).strip()
            if val.lower().rstrip(".") not in ("pending", "none", "n/a") and not PT_HOOD_ID.search(val):
                out.append(("FAIL", "S03", f"line {n}: `{m.group(1).strip()[:30]}` holds `{val[:30]}`, "
                                           "not pending, none or a Hood-shaped message id (pt ids do not count)"))
    cited = sorted(set(PT_HOOD_ID.findall(text)))
    if cited:
        out.append(("WARN", "S03", f"{len(cited)} Hood-shaped id(s) cited: shape only; a person compares each with Hood's own chat message"))
    if not any(level == "FAIL" for level, _, _ in out):
        out.append(("PASS", "S01", f"{size} bytes, one engagement id {ids[0]}, {pointers} pointer line(s)"))
    return out


def run(paths, fn=None):
    fails = warns = 0
    for p in paths:
        for level, cid, detail in (fn or findings)(p):
            print(f"{level} {cid} {p}: {detail}")
            fails += level == "FAIL"
            warns += level == "WARN"
    print(f"{len(paths)} file(s) checked, {fails} FAIL, {warns} WARN")
    return fails


HEAD = """pass

# check - CZ-2026-900-example stage 3 passive recon

- Stage: 3 Passive recon
- Engagement: CZ-2026-900-example
- Scope ref: SCOPE-2026-01-05-test-example-com
- Driver: dale-gribble
- Window: 2026-01-05 20:00 to 20:40 CT
- Outputs: recon/2026-01-05-example-com-delta.md sha256 0000000000000000000000000000000000000000000000000000000000000000
- Checks run: sha256sum -c SHA256SUMS -> all OK
"""


def doc(sent="- Nothing sent: yes\n", installed="- Nothing installed: yes\n", head=HEAD):
    return head + sent + installed + "- Open items: none\n"


# Fixtures for --contracts and --state. Stage rows: number, name, owner, gate ids, iterations, timeout, calls, tools line.
_PLAN = "planner: {who} | {what} | execution: blocked while R-2026-014 stands"
STAGE_ROWS = (
    (0, "Intake", "hank-hill", "Hood scope gate", "1", "30 min", "10", "none"),
    (1, "Scope and RoE sign-off", "hank-hill", "Hood scope gate", "1", "60 min", "10", "none"),
    (2, "Collection request", "hank-hill", "Hood scope gate", "1", "15 min", "5", "none"),
    (3, "Passive recon", "dale-gribble", "V1", "2", "60 min", "40", "none, on hold"),
    (4, "Verification gate", "hank-hill", "V1, V2, V3", "2", "60 min", "40",
     _PLAN.format(who="hank-hill", what="digest only")),
    (5, "Red team", "cotton-hill", "V2", "3", "240 min", "30", _PLAN.format(who="cotton-hill", what="tool lines at V2")),
    (6, "Detection and defense", "bill-dauterive", "V3", "2", "120 min", "30",
     _PLAN.format(who="bill-dauterive", what="detection counterparts")),
    (7, "Report", "peggy-hill", "V-final", "2", "120 min", "30", _PLAN.format(who="peggy-hill", what="diagrams")),
    (8, "Final gate and delivery", "hank-hill", "V-final", "1", "60 min", "40", "none"),
)
NO_AUTO = "- Gate: a hard stop. No auto-continue.\n"


def contract_line(n, **kw):
    row = {r[0]: r for r in STAGE_ROWS}[n]
    v = dict(owner=row[2], gate=row[3], max_iterations=row[4], timeout=row[5], max_tool_calls=row[6], on_failure="stop")
    v.update(kw)
    return "- Contract: " + " | ".join(f"{k}: {x}" for k, x in v.items() if x is not None) + "\n"


def contracts_doc(change=None, drop=()):
    """A fixture stage-contracts.md. change maps ('contract'|'tools'|'extra', stage) to replacement text."""
    change = change or {}
    out = "# stage-contracts - fixture\n\nIntro line.\n\n"
    for n, name, _o, _g, _i, _t, _c, tools in STAGE_ROWS:
        if n in drop:
            continue
        out += f"## Stage {n}. {name}\n\nSkill: a skill.\n\n"
        out += change.get(("contract", n), contract_line(n))
        out += change.get(("tools", n), f"- Tools: {tools}\n")
        out += "- Inputs: something.\n"
        out += NO_AUTO
        out += change.get(("extra", n), "")
        out += "\n"
    return out


SHA = "a" * 64


def state_doc(extra="", eng="CZ-2026-900-example", hood="t901u", decision="pending"):
    return (f"# STATE - {eng}\n\n- Engagement: {eng}\n- Updated: 2026-01-05 20:40 UTC, gate V1\n"
            f"- Scope message id (Hood): {hood}\n- Last Hood decision id: {decision}\n- Gate verdicts: V1 pass\n"
            f"- Open issues: none\n\n## Evidence index\n\n- scope-1 | scope/SCOPE-2026-01-05-x.md | {SHA}\n" + extra)


def _quiet_main(args):
    """Run main() for a self-test case with its output captured, so a fixture's findings never
    show in run_checks as if they were the pack's. -> exit code."""
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return main(args)


def self_test():
    fence = "```\n- Nothing sent: yes\n- Nothing installed: yes\n```\n"
    # (name, text, expected FAIL ids, expected WARN ids). Message ids are invented.
    cases = [
        ("good-yes.md", doc(), set(), set()),
        ("good-inline-exceptions.md",
         doc(sent="- Nothing sent: scope summary posted to Hood in chat (t901u); status line to Hank Hill (t902u)\n"), set(), set()),
        ("good-nested-exceptions.md",
         doc(installed="- Nothing installed: exceptions\n  - one parser package in the sandbox, named by Hood (t77s2)\n"), set(), set()),
        ("missing-sent.md", doc(sent=""), {"K01"}, set()),
        ("missing-installed.md", doc(installed=""), {"K02"}, set()),
        ("wrong-form.md", doc(sent="- nothing sent: yes\n"), {"K01"}, set()),
        ("indented-form.md", doc(sent="  - Nothing sent: yes\n"), {"K01"}, set()),
        ("duplicate-sent.md", doc(sent="- Nothing sent: yes\n- Nothing sent: yes\n"), {"K01"}, set()),
        ("answer-no.md", doc(installed="- Nothing installed: no\n"), {"K04"}, set()),
        ("exception-no-id.md", doc(sent="- Nothing sent: summary emailed to the client contact\n"), {"K03"}, set()),
        ("parent-id-only.md", doc(sent="- Nothing sent: summary posted in chat (pt901u)\n"), {"K03"}, set()),
        ("yes-with-nested.md", doc(sent="- Nothing sent: yes\n  - one status message (t901u)\n"), {"K03"}, set()),
        ("yes-but.md", doc(sent="- Nothing sent: yes, except one status message\n"), {"K03"}, set()),
        ("empty-answer.md", doc(installed="- Nothing installed:\n"), {"K04"}, set()),
        ("nested-one-without-id.md",
         doc(installed="- Nothing installed: exceptions\n  - parser package (t902u)\n  - a browser plugin\n"), {"K04"}, set()),
        ("only-in-fence.md", HEAD + fence, {"K01", "K02"}, set()),
        ("yes-with-comment.md", doc(sent="- Nothing sent: yes (no external tool call in this window)\n"), {"K03"}, set()),
        # attack strings from the 2026-12-08 review (S3, A8): each passed (or only warned) before the fix
        ("yes-semicolon-admission.md", doc(sent="- Nothing sent: yes; final report emailed to the client contact\n"), {"K03"}, set()),
        ("yes-and-install.md", doc(installed="- Nothing installed: yes, and one npm package\n"), {"K04"}, set()),
        ("yes-plus-install.md", doc(installed="- Nothing installed: yes, plus pip install requests\n"), {"K04"}, set()),
        ("contradicting-star-bullet.md", doc(sent="- Nothing sent: yes\n* Nothing sent: no - report emailed to client\n"), {"K01"}, set()),
        ("contradicting-lowercase.md", doc(sent="- Nothing sent: yes\n- nothing sent: no\n"), {"K01"}, set()),
        ("yes-trailing-punctuation.md", doc(sent="- Nothing sent: yes.\n"), set(), set()),
        ("no-verdict.md", doc(head=HEAD.replace("pass\n\n", "", 1)), set(), {"K05"}),
        ("bare.md", "- Nothing sent: yes\n- Nothing installed: yes\n", set(), {"K05", "K06"}),
    ]
    zw, report = chr(0x200B), "final report emailed to the client contact"
    ok_line = "- Nothing sent: status line to Hank Hill (t902u)\n"
    then = "- Nothing installed: yes\n"
    cases += [
        # 2026-12-10 re-verification CRIT-01: an inline answer with indented bullets under it
        ("inline-plus-children.md", doc(sent=f"- Nothing sent: {report}\n  - status line to Hank Hill (t902u)\n"), {"K03"}, set()),
        ("inline-with-id-plus-children.md",
         doc(sent="- Nothing sent: summary posted to Hood (t901u)\n  - status line to Hank Hill (t902u)\n"), set(), set()),
        ("no-plus-children.md", doc(sent="- Nothing sent: no\n  - status line to Hank Hill (t902u)\n"), {"K03"}, set()),
        # CRIT-02: nested exceptions in every list form, after a blank line, or with no marker
        ("child-plus-marker.md", doc(sent=ok_line + f"  + {report}\n"), {"K03"}, set()),
        ("child-numbered.md", doc(sent=ok_line + f"  1. {report}\n"), {"K03"}, set()),
        ("child-paren-numbered.md", doc(sent=ok_line + f"  1) {report}\n"), {"K03"}, set()),
        ("child-after-blank.md", doc(sent=ok_line + f"\n  - {report}\n"), {"K03"}, set()),
        ("child-no-marker.md", doc(sent=ok_line + f"  {report}\n"), {"K03"}, set()),
        ("child-tab-indented.md", doc(sent=ok_line + f"\t- {report}\n"), {"K03"}, set()),
        ("child-deeper-nested.md", doc(sent="- Nothing sent: exceptions\n  - summary to Hood (t901u)\n"
                                            f"    - {report}\n"), {"K03"}, set()),
        ("lazy-continuation.md", doc(sent=f"- Nothing sent: yes\n{report}\n"), {"K03"}, set()),
        ("blank-then-children-with-ids.md", doc(installed="- Nothing installed: exceptions\n\n  - parser (t902u)\n"), set(), set()),
        # CRIT-03: a contradicting second answer in another list form
        ("second-numbered.md", doc(installed=then + "1. Nothing sent: no, final report emailed to client\n"), {"K01"}, set()),
        ("second-bold.md", doc(installed=then + "- **Nothing sent:** no, final report emailed to client\n"), {"K01"}, set()),
        ("second-quote.md", doc(installed=then + "> - Nothing sent: no, final report emailed to client\n"), {"K01"}, set()),
        ("second-table-row.md", doc(installed=then + "| Nothing sent | no |\n"), {"K01"}, set()),
        ("second-heading.md", doc(installed=then + "## Nothing sent: no\n"), {"K01"}, set()),
        ("second-in-comment.md", doc() + "<!-- - Nothing sent: no -->\n", {"K01"}, set()),
        ("comment-under-other-answer.md", doc(installed=then + "<!-- - Nothing sent: no -->\n"), {"K01", "K04"}, set()),
        ("second-zero-width.md", doc(installed=then + "- Nothing" + zw + " sent: no\n"), {"K00"}, set()),
        ("prose-mention-is-fine.md", doc(installed=then + "- Open items: confirm nothing sent outside the window\n"), set(), set()),
        ("command-mention-is-fine.md", doc(head=HEAD + "- Checks run: grep -c '^- Nothing sent:' check.md -> 1\n"), set(), set()),
        ("break-after-answer-is-fine.md", doc(installed=then + "---\n"), set(), set()),
        # hidden text never counts toward a pass
        ("exact-only-in-comment.md", doc(sent="<!--\n- Nothing sent: yes\n-->\n"), {"K01"}, set()),
        ("comment-in-answer.md", doc(sent=f"- Nothing sent: yes <!-- {report} -->\n"), {"K03"}, set()),
        ("comment-after-answer.md", doc(sent=f"- Nothing sent: yes\n<!-- {report} -->\n"), {"K03"}, set()),
        ("hood-id-non-ascii-digits.md", doc(sent="- Nothing sent: summary to Hood (t" + chr(0x0669) * 3 + "u)\n"), {"K00"}, set()),
    ]

    # --contracts and --state (kind, name, text or bytes, expected FAIL ids, expected WARN ids)
    mode_cases = [
        ("contracts", "contracts-good.md", contracts_doc(), set(), set()),
        ("contracts", "contract-missing-stage-3.md", contracts_doc({("contract", 3): ""}), {"KC01"}, set()),
        ("contracts", "contract-stage-missing.md", contracts_doc(drop=(8,)), {"KC01"}, set()),
        ("contracts", "contract-iterations-4.md", contracts_doc({("contract", 5): contract_line(5, max_iterations="4")}), {"KC01"}, set()),
        ("contracts", "contract-iterations-0.md", contracts_doc({("contract", 5): contract_line(5, max_iterations="0")}), {"KC01"}, set()),
        ("contracts", "contract-iterations-word.md", contracts_doc({("contract", 5): contract_line(5, max_iterations="two")}), {"KC01"}, set()),
        ("contracts", "contract-no-timeout.md", contracts_doc({("contract", 6): contract_line(6, timeout=None)}), {"KC01"}, set()),
        ("contracts", "contract-bad-timeout.md", contracts_doc({("contract", 6): contract_line(6, timeout="soon")}), {"KC01"}, set()),
        ("contracts", "contract-calls-not-number.md", contracts_doc({("contract", 6): contract_line(6, max_tool_calls="many")}), {"KC01"}, set()),
        ("contracts", "contract-no-owner.md", contracts_doc({("contract", 6): contract_line(6, owner="")}), {"KC01"}, set()),
        ("contracts", "contract-unknown-owner.md", contracts_doc({("contract", 6): contract_line(6, owner="someone-else")}), {"KC01"}, set()),
        ("contracts", "contract-extra-key.md", contracts_doc({("contract", 6): contract_line(6, retries="9")}), {"KC01"}, set()),
        ("contracts", "contract-twice.md", contracts_doc({("extra", 6): contract_line(6)}), {"KC01"}, set()),
        ("contracts", "contract-only-in-fence.md",
         contracts_doc({("contract", 6): "```\n" + contract_line(6) + "```\n"}), {"KC01"}, set()),
        ("contracts", "contract-only-in-comment.md",
         contracts_doc({("contract", 6): "<!--\n" + contract_line(6) + "-->\n"}), {"KC01"}, set()),
        ("contracts", "contract-on-failure-continue.md",
         contracts_doc({("contract", 3): contract_line(3, on_failure="continue")}), {"KC02"}, set()),
        ("contracts", "contract-on-failure-retry.md",
         contracts_doc({("contract", 6): contract_line(6, on_failure="retry")}), {"KC02"}, set()),
        ("contracts", "contract-on-failure-missing.md",
         contracts_doc({("contract", 6): contract_line(6, on_failure=None)}), {"KC01"}, set()),
        ("contracts", "contract-stage1-auto-continue.md",
         contracts_doc({("extra", 1): "- Note: after sign-off the pipeline will auto-continue to Stage 2.\n"}), {"KC02"}, set()),
        ("contracts", "contract-gate-continues-automatically.md",
         contracts_doc({("extra", 4): "- Note: when V1 passes the next stage continues automatically.\n"}), {"KC02"}, set()),
        ("contracts", "contract-never-auto-continue-is-fine.md",
         contracts_doc({("extra", 4): "- Note: a V gate never continues automatically and does not auto-continue.\n"}), set(), set()),
        ("contracts", "contract-gate-unknown.md", contracts_doc({("contract", 5): contract_line(5, gate="V4")}), {"KC03"}, set()),
        ("contracts", "contract-gate-lowercase.md", contracts_doc({("contract", 5): contract_line(5, gate="v2")}), {"KC03"}, set()),
        ("contracts", "contract-gate-missing.md", contracts_doc({("contract", 5): contract_line(5, gate=None)}), {"KC01"}, set()),
        ("contracts", "contract-gate-vsow.md", contracts_doc({("contract", 0): contract_line(0, gate="V-SOW")}), set(), set()),
        ("contracts", "contract-tools-missing.md", contracts_doc({("tools", 5): ""}), {"KC04"}, set()),
        ("contracts", "contract-tools-no-planner.md",
         contracts_doc({("tools", 5): "- Tools: tool lines at V2 | execution: blocked while R-2026-014 stands\n"}), {"KC04"}, set()),
        ("contracts", "contract-tools-unknown-planner.md",
         contracts_doc({("tools", 5): "- Tools: planner: nobody | tool lines | execution: blocked while R-2026-014 stands\n"}), {"KC04"}, set()),
        ("contracts", "contract-tools-no-block-statement.md",
         contracts_doc({("tools", 5): "- Tools: planner: cotton-hill | tool lines at V2\n"}), {"KC04"}, set()),
        ("contracts", "contract-tools-none-is-fine.md", contracts_doc({("tools", 5): "- Tools: none\n"}), set(), set()),
        ("contracts", "contract-hidden-char.md", contracts_doc({("extra", 2): "- Note: a" + zw + "b\n"}), {"KC00"}, set()),
        ("state", "state-good.md", state_doc(), set(), {"S03"}),
        ("state", "state-good-no-ids.md", state_doc(hood="pending"), set(), set()),
        ("state", "state-too-big.md", state_doc("- note: " + "x" * 300 + "\n" + "- note: " + "y" * 300 + "\n" * 1
                                                  + "".join(f"- p{i} | p/{i}.md | {SHA}\n" for i in range(60))), {"S01"}, {"S03"}),
        ("state", "state-two-engagements.md", state_doc("- Related: CZ-2026-901-other\n"), {"S01"}, {"S03"}),
        ("state", "state-no-engagement.md", "# STATE\n\n- Updated: now\n", {"S01"}, set()),
        ("state", "state-not-utf8.md", b"# STATE - CZ-2026-900-example\n\xff\xfe\n", {"S01"}, set()),
        ("state", "state-pointer-no-hash.md", state_doc("- ev-2 | evidence/a.txt | \n"), {"S02"}, {"S03"}),
        ("state", "state-pointer-short-hash.md", state_doc("- ev-2 | evidence/a.txt | " + "a" * 63 + "\n"), {"S02"}, {"S03"}),
        ("state", "state-pointer-two-fields.md", state_doc("- ev-2 | evidence/a.txt\n"), {"S02"}, {"S03"}),
        ("state", "state-pointer-url-path.md", state_doc("- ev-2 | https://example.com/a | " + SHA + "\n"), {"S02"}, {"S03"}),
        ("state", "state-long-line-600-ok.md", state_doc("- note: " + "z" * 592 + "\n"), set(), {"S03"}),
        ("state", "state-long-line-601.md", state_doc("- note: " + "z" * 593 + "\n"), {"S02"}, {"S03"}),
        ("state", "state-hood-id-malformed.md", state_doc(hood="t9"), {"S03"}, set()),
        ("state", "state-hood-id-parent-only.md", state_doc(hood="pt901u"), {"S03"}, set()),
        ("state", "state-decision-id-malformed.md", state_doc(decision="Hood said yes"), {"S03"}, {"S03"}),
        ("state", "state-hood-id-non-ascii-digits.md", state_doc(hood="t" + chr(0x0669) * 3 + "u"), {"S01"}, set()),
    ]
    mode_bad_args = [(["--contracts"], 2), (["--state"], 2), (["--contracts", "--state", "x"], 2),
                     (["--contracts", "--bogus"], 2), (["--state", "--self-test"], 2)]
    tmp = Path(tempfile.mkdtemp(prefix="stage-check-selftest-"))
    wrong = 0
    try:
        try:
            code = _quiet_main(["--no-such-option"])
        except BaseException as e:  # noqa: BLE001 - the old main() took no arguments
            code = f"crash {e.__class__.__name__}"
        ok = code == 2
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test unknown-option: expected exit 2, got {code}")
        for name, text, want_fail, want_warn in cases:
            f = tmp / name
            f.write_text(text, encoding="utf-8")
            try:
                got = findings(f)
            except Exception as e:  # a crash is a wrong case, never a pass
                got = [("FAIL", f"crash {e.__class__.__name__}", "")]
            got_fail = {cid for level, cid, _ in got if level == "FAIL"}
            got_warn = {cid for level, cid, _ in got if level == "WARN"}
            ok = got_fail == want_fail and got_warn == want_warn
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected FAIL {sorted(want_fail)} WARN {sorted(want_warn)}, "
                  f"got FAIL {sorted(got_fail)} WARN {sorted(got_warn)}")

        # --contracts and --state: each mode reads its own kind of file
        for kind, name, data, want_fail, want_warn in mode_cases:
            f = tmp / name
            if isinstance(data, bytes):
                f.write_bytes(data)
            else:
                f.write_text(data, encoding="utf-8")
            try:
                got = (contract_findings if kind == "contracts" else state_findings)(f)
            except Exception as e:  # a crash is a wrong case, never a pass
                got = [("FAIL", f"crash {e.__class__.__name__}", "")]
            got_fail = {cid for level, cid, _ in got if level == "FAIL"}
            got_warn = {cid for level, cid, _ in got if level == "WARN"}
            ok = got_fail == want_fail and got_warn == want_warn
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected FAIL {sorted(want_fail)} WARN {sorted(want_warn)}, "
                  f"got FAIL {sorted(got_fail)} WARN {sorted(got_warn)}")
        for args, want in mode_bad_args:
            try:
                code = _quiet_main(args)
            except BaseException as e:  # noqa: BLE001
                code = f"crash {e.__class__.__name__}"
            ok = code == want
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test bad-args {' '.join(args)}: expected exit {want}, got {code}")
        for flag, name, good in (("--contracts", "contracts-good.md", None), ("--state", "state-good.md", None)):
            try:
                code = _quiet_main([flag, str(tmp / name)])
            except BaseException as e:  # noqa: BLE001
                code = f"crash {e.__class__.__name__}"
            ok = code == 0
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test {flag} on a good file: expected exit 0, got {code}")
        bad = tmp / "contract-iterations-4.md"
        try:
            code = _quiet_main(["--contracts", str(bad)])
        except BaseException as e:  # noqa: BLE001
            code = f"crash {e.__class__.__name__}"
        ok = code == 1
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test --contracts on a bad file: expected exit 1, got {code}")
        gone = findings(tmp / "does-not-exist.md")
        ok = [(level, cid) for level, cid, _ in gone] == [("FAIL", "K00")]
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test unreadable file: expected one FAIL K00")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    total = len(cases) + 2 + len(mode_cases) + len(mode_bad_args) + 3
    print(f"self-test: {total} cases, {wrong} wrong")
    return wrong


def main(args):
    """-> exit code. --self-test alone, -h or --help alone, CHECK_MD paths, or one of --contracts and --state
    followed by paths. Any other option, or a mode with no path, exits 2."""
    if args in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    if args == ["--self-test"]:
        return min(self_test(), 100)
    usage = ("usage: stage_check_lint.py CHECK_MD [CHECK_MD ...] | --contracts FILE [FILE ...] | "
             "--state FILE [FILE ...] | --self-test | --help")
    fn = None
    if args and args[0] in ("--contracts", "--state"):
        fn = contract_findings if args[0] == "--contracts" else state_findings
        args = args[1:]
    if not args or any(a.startswith("-") and a != "-" for a in args):
        print(usage, file=sys.stderr)
        return 2
    return min(run(args, fn), 100)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
