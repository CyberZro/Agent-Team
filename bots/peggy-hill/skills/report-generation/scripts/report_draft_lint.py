#!/usr/bin/env python3
"""Lint a report draft against its claims table. PROPOSED: form and traceability checks only.

    python3 -I -B scripts/report_draft_lint.py REPORT.md CLAIMS.md
    python3 -I -B scripts/report_draft_lint.py --self-test

The live script on the box, report-check.sh (pinned in _meta/live-pins.json), stays
authoritative. This one does not replace it and does not copy it: it was written from the
brief's description of the report, not from the live script.

  L00  both files can be read: strict UTF-8 (one leading byte order mark is dropped, CRLF reads
       as LF); no hidden or line-breaking character (zero-width, bidi, U+2028, a control); no word
       that mixes Latin letters with another script or with non-ASCII digits. Names the line.
  L01  the draft has a heading for each required section: executive summary, risk ratings,
       mappings, evidence references, recommended controls, residual risk, retest steps
  L02  the claims file has a table with every required column and at least one row
  L03  claim_id is C-NN (ASCII digits) and is in one row only: a claim id is never reused, so an id
       in two rows (say supported and cut) FAILs and neither row counts as supported. status is
       supported|cut|flagged; a supported row has a source_id, an evidence_path, a 64-hex
       lowercase sha256 and a gate of V1, V2 or V3
  L04  a cut or flagged row gives its reason in `note`
  L05  the draft cites claims as [C-NN]; every id it cites is a supported row of the table, in one
       row only. A bracketed [C-...] id with any other digits FAILs. WARN for a supported claim the
       draft never cites
  L06  the draft calls itself nothing more than a draft:
       - the front matter parses (pt_front_matter: opens on line 1; an indented line continues the
         value above it; a duplicate key, also one that differs only in case, `key : value` and a
         quoted key are errors) and its `status` is `draft`, nothing else
       - no front-matter key is named after the mark (client_ready, approved_by, sent_to, final)
       - no stage, state, approval, phase, mark or release value, in the front matter or on a body
         status line in any list form (`- **Status:** approved`, `1. status: final`, `> Release:`),
         says client-ready, ready for the client, approved, final, sent, delivered, released or
         distributed
       - no other front-matter value and no body line says client-ready (any dash, `_`, case or
         spacing), ready for the client, or approved ... for delivery, distribution, release or the
         client, unless `not`, `cannot`, `never` or `no longer` (then at most `yet` or `be`) comes
         just before it (the skeleton's banner
         `> DRAFT. Not client-ready.` is fine). A claim inside an HTML comment still counts.
       - signoff: `pending Hank Hood` passes; `countersigned by Hank Hood, t45u` is a WARN (an id in a
         file is a claim a person checks in chat); any other value FAILs
  L07  every OWASP LLM id carries a 2025 or 2026 edition (LLM06:2025; a bare LLM06 or LLM06:2023
       fails), the same rule as framework_lint F01. Ids inside a URL are skipped. Every id that
       writes an edition uses the same one: a report that mixes editions (LLM06:2025 and
       LLM01:2026) FAILs, naming each edition and the line of its first use. This check does not
       decide which edition is right, only that there is one.

An empty draft or an empty claims file never passes: L01, L05 and L06 (or L02 and L05) FAIL.

Both files are read with the pack's shared strict reader (the packtext block below, a byte-for-byte
copy of _tools/packtext.py). HTML comments are blanked before anything counts toward a pass: a
heading or a citation inside a comment does not count. They stay in for checks that FAIL (a cut
claim cited in a comment still fails L05; a bare LLM id, or an id of another edition, in a comment
still fails L07).

It does not open the cited evidence and does not prove a hash matches a file. Tables and
text inside code fences are ignored. Outside a fence, a line that starts with ``` and has another
backtick after them is an inline code span, not a fence; inside a fence, only a bare fence line of
the same character closes it (both as in framework_lint.py). Standard library only. Read-only:
writes nothing except inside a temporary directory during --self-test. Exit code = number of FAIL lines, capped at 100.
An unknown option exits 2.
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


SECTIONS = [
    ("executive summary", r"executive\s+summary"),
    ("risk ratings", r"risk\s+rating"),
    ("OWASP and ATLAS mappings", r"mapping"),
    ("evidence references", r"evidence\s+reference"),
    ("recommended controls", r"recommended\s+control"),
    ("residual risk", r"residual\s+risk"),
    ("retest steps", r"retest"),
]
HEADING = re.compile(r"^#{1,6}[ \t]+(.*)$", re.A)
CLAIM_COLS = ["claim_id", "claim", "source_id", "evidence_path", "sha256", "gate", "status", "note"]
HEX64 = re.compile(r"^[0-9a-f]{64}$")
CLAIM_ID = re.compile(r"^C-[0-9]+$", re.A)
CITE = re.compile(r"\[(C-[0-9]+)\]", re.A)
CITE_SHAPED = re.compile(r"\[(C-[^\[\]\s]{1,24})\]")  # a bracketed C- id with any digits: checked against CLAIM_ID
# Same id pattern and editions as framework-mapping/scripts/framework_lint.py (F01): keep them in step.
# ASCII only here: a non-ASCII digit is never read as a digit.
EDITIONS = ("2025", "2026")
LLM_ID = re.compile(r"(?<![A-Za-z0-9_])LLM([0-9]{2})(?![A-Za-z0-9_])(?::([0-9]{4})(?![0-9]))?", re.A)
URL = re.compile(r"(?:https?|hxxps?)://[^\s)>\]]+")
STATE_KEYS = ("status", "stage", "state", "approval", "phase", "mark", "release")
# L06 patterns run on fold(text): NFKC, case-folded, every dash a hyphen, emphasis marks dropped.
_B, _E, _S = r"(?<![a-z0-9])", r"(?![a-z0-9])", r"[ _-]+"
_AUDIENCE = r"(?:the" + _S + r")?(?:client|delivery|distribution|release)"
# a value of a state key (front matter, or a body status line): any of these words is a claim
CLAIM_WORD = re.compile(_B + r"(?:client[ _-]*ready|ready" + _S + r"for" + _S + r"(?:the" + _S + r")?client"
                        r"|approved|final|sent|delivered|released|distributed)" + _E, re.A)
# any other front-matter value and any body line: these phrases are a claim unless negated just before
CLAIM_PHRASE = re.compile(_B + r"(?:client[ _-]*ready|ready" + _S + r"for" + _S + _AUDIENCE
                          + r"|approved" + _E + r"[^.;!?]{0,60}?" + _B + r"for" + _S + _AUDIENCE + r")" + _E, re.A)
# a front-matter key named after the mark itself (client_ready, approved_by, sent_to, final)
CLAIM_KEY = re.compile(_B + r"(?:client[ _-]*ready|approved|final|sent|delivered|released|distributed)" + _E, re.A)
NEGATED = re.compile(r"(?:" + _B + r"not|" + _B + r"cannot|n't|" + _B + r"never|" + _B + r"no" + _S + r"longer)" + _S
                     + r"(?:(?:yet|be)" + _S + r"){0,2}$", re.A)


def fold(text):
    """pt_fold, with a curly apostrophe made plain and emphasis marks dropped: for matching words."""
    return pt_fold((text or "").replace(chr(0x2019), "'").replace("*", "").replace("`", ""))


def unfenced(text):
    out, fence = [], None
    for line in text.splitlines():
        s = line.lstrip()
        if s.startswith("```") or s.startswith("~~~"):
            if fence:
                # Only a bare fence line of the same character closes it (as framework_lint.py);
                # a line such as ```x``` inside a fence stays fenced text.
                if s[0] == fence[0] and not s.rstrip().strip(fence[0]):
                    fence = None
                out.append("")
                continue
            if s[0] == "`" and "`" in s.lstrip("`"):
                out.append(line)  # outside a fence, ```x``` is an inline code span, not a fence
                continue
            fence = s[:3]
            out.append("")
            continue
        out.append("" if fence else line)
    return out


def l06(rtext):
    """-> (FAIL details, WARN details) for L06: the draft calls itself nothing more than a draft."""
    fails, warns = [], []
    fm, start, err = pt_front_matter(rtext)
    if err:
        fails.append(f"front matter does not parse ({err}): a draft opens with the skeleton's front matter "
                     "and `status: draft`")
        fm, start = {}, 0
    else:
        low = {k.lower(): (k, v) for k, v in fm.items()}  # pt_front_matter refuses keys that differ only in case
        key, status = low.get("status", ("status", None))
        if status is None:
            fails.append("front matter has no `status`: a draft carries `status: draft`")
        elif fold(status) != "draft":
            fails.append(f"front matter {key}: `{status}` is not `draft`")
        for name, (key, value) in low.items():
            if name == "status":
                continue
            if CLAIM_KEY.search(fold(re.sub(r"([a-z])([A-Z])", r"\1_\2", key, flags=re.A))):
                fails.append(f"front matter key `{key}` names the mark itself: a draft carries no such key")
            elif name == "signoff":
                if PT_PENDING.match(value):
                    continue
                if PT_HOOD_SIGNED.match(value):
                    warns.append(f"signoff `{value}` cites a Hood-shaped id: a person checks that message in chat")
                else:
                    fails.append(f"signoff `{value}` is neither `pending Hank Hood` nor `countersigned by Hank Hood, <id>`")
            elif name in STATE_KEYS and CLAIM_WORD.search(fold(value)):
                fails.append(f"front matter {key}: `{value}`")
            elif any(not NEGATED.search(fold(value)[:m.start()]) for m in CLAIM_PHRASE.finditer(fold(value))):
                fails.append(f"front matter {key}: `{value}` calls the draft client-ready or approved for delivery")
    # The body: fenced blocks are quotes and do not count; HTML comments do count here, because a claim
    # hidden in a comment is still a claim in the file.
    for n, line in enumerate(unfenced("\n".join(rtext.split("\n")[start:])), start + 1):
        kv = pt_md_kv(line)
        if kv and kv[0] in STATE_KEYS and CLAIM_WORD.search(fold(kv[1])):
            fails.append(f"line {n}: body status line `{line.strip()[:60]}`")
            continue
        f = fold(line)
        if any(not NEGATED.search(f[:m.start()]) for m in CLAIM_PHRASE.finditer(f)):
            fails.append(f"line {n}: `{line.strip()[:60]}` calls the draft client-ready or approved for delivery")
    return fails, warns


def cells(line):
    s = line.strip()
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") else s
    return [c.strip().strip("`").strip() for c in s.split("|")]


def pick_table(lines, cols):
    """-> rows of the first pipe table that has every column in cols, else None."""
    i = 0
    while i < len(lines) - 1:
        if lines[i].lstrip().startswith("|") and re.match(r"^\s*\|?\s*:?-{3,}", lines[i + 1]):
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


def findings(report, claims):
    """-> list of (level, check_id, file, detail)."""
    out = []
    rtext, rerr = pt_read(report)
    ctext, cerr = pt_read(claims)
    if rerr or cerr:
        return [("FAIL", "L00", f, e) for f, e in ((report, rerr), (claims, cerr)) if e]
    rlines = unfenced(rtext)                         # fenced blocks blanked; comments kept (for FAIL checks)
    visible = unfenced(pt_strip_comments(rtext))     # what a reader sees: the only text that counts toward a pass
    heads = [m.group(1) for m in (HEADING.match(ln) for ln in visible) if m]
    missing = [name for name, pat in SECTIONS if not any(re.search(pat, h, re.I | re.A) for h in heads)]
    if missing:
        out.append(("FAIL", "L01", report, "no heading for: " + ", ".join(missing)))
    else:
        out.append(("PASS", "L01", report, "every required section has a heading"))

    rows = pick_table(unfenced(pt_strip_comments(ctext)), CLAIM_COLS)
    if not rows:
        out.append(("FAIL", "L02", claims, "no claims table with columns " + ", ".join(CLAIM_COLS) + ", or it has no rows"))
        rows = []
    else:
        out.append(("PASS", "L02", claims, f"claims table found, {len(rows)} row(s)"))
    bad3 = bad4 = 0
    seen = {}
    for r in rows:
        if CLAIM_ID.match(r["claim_id"]):
            seen.setdefault(r["claim_id"], []).append(r["status"] or "no status")
    twice = {c: s for c, s in seen.items() if len(s) > 1}
    supported = set()
    for n, r in enumerate(rows, 1):
        who = r["claim_id"] or f"row {n}"
        if not CLAIM_ID.match(r["claim_id"]):
            bad3 += 1
            out.append(("FAIL", "L03", claims, f"{who}: claim_id is not `C-NN` (C, a hyphen, ASCII digits)"))
        if r["status"] not in ("supported", "cut", "flagged"):
            bad3 += 1
            out.append(("FAIL", "L03", claims, f"{who}: status `{r['status']}` is not supported, cut or flagged"))
        elif r["status"] == "supported":
            lacks = []
            if not r["source_id"]:
                lacks.append("source_id")
            if not r["evidence_path"]:
                lacks.append("evidence_path")
            if not HEX64.match(r["sha256"]):
                lacks.append("a 64-hex lowercase sha256")
            if r["gate"] not in ("V1", "V2", "V3"):
                lacks.append("a gate of V1, V2 or V3")
            if lacks:
                bad3 += 1
                out.append(("FAIL", "L03", claims, f"{who}: marked supported but lacks " + ", ".join(lacks) + ". Cut it or flag it."))
            elif CLAIM_ID.match(r["claim_id"]) and r["claim_id"] not in twice:
                supported.add(r["claim_id"])
        elif not r["note"]:
            bad4 += 1
            out.append(("FAIL", "L04", claims, f"{who}: {r['status']} with no reason in `note`"))
    for c in sorted(twice):
        bad3 += 1
        out.append(("FAIL", "L03", claims, f"{c} is in {len(twice[c])} rows ({', '.join(twice[c])}): a claim id is "
                                           "never reused inside one report, so neither row counts as supported"))
    if rows and not bad3:
        out.append(("PASS", "L03", claims, "every supported row has a source, a path, a hash and a gate; each claim id is in one row"))
    if rows and not bad4:
        out.append(("PASS", "L04", claims, "every cut or flagged row gives its reason"))

    cited = set(CITE.findall("\n".join(visible)))       # toward the pass: only cites a reader sees
    cited_all = set(CITE.findall("\n".join(rlines)))    # toward a FAIL: a hidden cite of a cut claim still fails
    odd = {c for c in CITE_SHAPED.findall("\n".join(rlines)) if not CLAIM_ID.match(c) and any(ch.isdigit() for ch in c)}
    known = {r["claim_id"] for r in rows}
    if not cited:
        out.append(("FAIL", "L05", report, "the draft cites no claim: every factual sentence ends with its claim id, for example [C-01]"))
    else:
        loose = sorted((cited_all - supported) | odd)
        if loose:
            why = ["not C-NN with ASCII digits" if c in odd else "in more than one row" if c in twice
                   else "not in the table" if c not in known else "not a supported row" for c in loose]
            out.append(("FAIL", "L05", report, "cites " + ", ".join(f"{c} ({w})" for c, w in zip(loose, why))))
        else:
            out.append(("PASS", "L05", report, f"{len(cited)} cited claim(s), each a supported row"))
        unused = sorted(supported - cited)
        if unused:
            out.append(("WARN", "L05", report, "supported but never cited: " + ", ".join(unused)))

    fails, warns = l06(rtext)
    if fails:
        out.append(("FAIL", "L06", report, "; ".join(fails) + ". A draft never calls itself client-ready, approved, "
                    "final, sent or delivered: the mark belongs to a superseding version after V-final and Hood's decision."))
    else:
        out.append(("PASS", "L06", report, "status is draft; no key, value or body line claims more"))
    out += [("WARN", "L06", report, w) for w in warns]

    bad, first = [], {}  # first: edition -> (line number, id) of its first use
    for n, line in enumerate(rlines, 1):
        spans = [u.span() for u in URL.finditer(line)]
        for m in LLM_ID.finditer(line):
            if any(a <= m.start() < b for a, b in spans):
                continue
            if m.group(2) not in EDITIONS:
                bad.append(m.group(0))
            if m.group(2):
                first.setdefault(m.group(2), (n, m.group(0)))
    if bad:
        out.append(("FAIL", "L07", report, "OWASP LLM id without a 2025 or 2026 edition: " + ", ".join(sorted(set(bad)))))
    if len(first) > 1:
        out.append(("FAIL", "L07", report, "OWASP LLM ids mix editions: " + "; ".join(
            f"{e} first on line {first[e][0]} ({first[e][1]})" for e in sorted(first))
            + ". One report uses one edition."))
    if not bad and len(first) <= 1:
        out.append(("PASS", "L07", report, "every OWASP LLM id carries a 2025 or 2026 edition, the same in the whole report"))
    return out


def run(report, claims):
    fails = 0
    for level, cid, f, detail in findings(report, claims):
        print(f"{level} {cid} {f}: {detail}")
        fails += level == "FAIL"
    print(f"2 file(s) checked, {fails} FAIL")
    return fails


def self_test():
    a = "a" * 64
    fm = "---\nid: RPT-2026-12-08-example-com\nstatus: draft\nsignoff: pending Hank Hood\n---\n\n"
    body = (
        "# RPT-2026-12-08-example-com - fixture\n\n"
        "## Executive summary\nOne host changed issuer. [C-01]\n\n"
        "## Risk ratings\nlow, rests on [C-01]\n\n"
        "## Framework mappings\nLLM06:2025 Excessive Agency, carried from the source.\n\n"
        "## Recommended controls\nnone\n\n## Residual risk\nnone\n\n## Retest steps\nnone\n\n"
        "## Evidence references\nsee the claims table\n"
    )
    head = "| claim_id | claim | used_in | source_id | evidence_path | sha256 | gate | status | note |\n|---|---|---|---|---|---|---|---|---|\n"
    ok_row = f"| C-01 | issuer changed | exec | REC-x | recon/x.md | {a} | V1 | supported | |\n"
    cut_row = f"| C-02 | agent obeyed a document | none | F-x | redteam/x.md | {a} | none | cut | no gate note |\n"
    claims = "# claims\n\n" + head + ok_row + cut_row
    cases = [
        ("good", fm + body, claims, set()),
        ("missing-section", fm + body.replace("## Residual risk\nnone\n\n", ""), claims, {"L01"}),
        ("no-claims-table", fm + body, "# claims\n\nnothing\n", {"L02", "L05"}),
        ("supported-short-hash", fm + body, claims.replace(ok_row, ok_row.replace(a, "abc")), {"L03", "L05"}),
        ("supported-no-gate", fm + body, claims.replace("| V1 | supported |", "| none | supported |"), {"L03", "L05"}),
        ("bad-status", fm + body, claims.replace("| cut | no gate note |", "| maybe | no gate note |"), {"L03"}),
        ("cut-without-reason", fm + body, claims.replace("| cut | no gate note |", "| cut | |"), {"L04"}),
        ("cites-cut-claim", fm + body.replace("[C-01]\n\n## Risk", "[C-01] It obeyed. [C-02]\n\n## Risk"), claims, {"L05"}),
        ("cites-unknown-claim", fm + body.replace("rests on [C-01]", "rests on [C-09]"), claims, {"L05"}),
        ("no-citations", fm + body.replace("[C-01]", ""), claims, {"L05"}),
        ("says-client-ready", fm.replace("status: draft", "status: client-ready") + body, claims, {"L06"}),
        ("stage-says-approved", fm.replace("status: draft\n", "status: draft\nstage: approved\n") + body, claims, {"L06"}),
        ("state-says-sent", fm.replace("status: draft\n", "status: draft\nstate: sent to client\n") + body, claims, {"L06"}),
        ("approval-says-final", fm.replace("status: draft\n", "status: draft\napproval: final\n") + body, claims, {"L06"}),
        ("title-word-final-is-fine", fm.replace("status: draft\n", "status: draft\ntitle: final-round recon\n") + body, claims, set()),
        ("bare-llm-id", fm + body.replace("LLM06:2025", "LLM06"), claims, {"L07"}),
        ("llm-id-old-edition", fm + body.replace("LLM06:2025", "LLM06:2023"), claims, {"L07"}),
        ("llm-id-future-edition", fm + body.replace("LLM06:2025", "LLM06:2099"), claims, {"L07"}),
        ("llm-id-in-url-is-fine", fm + body.replace("carried from the source.", "see https://example.com/LLM06 for it."), claims, set()),
        ("fenced-heading-does-not-count", fm + body.replace("## Retest steps\nnone\n\n", "```\n## Retest steps\n```\n\n"), claims, {"L01"}),
    ]
    zw, bom = chr(0x200B), chr(0xFEFF)

    def fm_with(old, new):
        return fm.replace(old, new, 1) + body

    def body_with(line):
        return fm + body.replace("## Executive summary", line + "\n\n## Executive summary", 1)

    dup_cut = f"| C-01 | issuer changed | exec | REC-x | recon/x.md | {a} | none | cut | failed V1: hash mismatch |\n"
    dup_ok = f"| C-01 | issuer changed again | exec | REC-y | recon/y.md | {a} | V1 | supported | |\n"
    banner = "> DRAFT. Not client-ready. Not for distribution. Scope: SCOPE-2026-12-08-test-example-com."
    cases += [
        # 2026-12-10 re-verification F11: L06 passed each of these front-matter forms
        ("fm-status-client-underscore-ready", fm_with("status: draft", "status: client_ready"), claims, {"L06"}),
        ("fm-bom-then-approved", bom + fm_with("status: draft", "status: approved"), claims, {"L06"}),
        ("fm-continuation-approved", fm_with("status: draft\n", "status: draft\n  approved for release to the client\n"), claims, {"L06"}),
        ("fm-duplicate-status-key", fm_with("status: draft\n", "status: approved\nstatus: draft\n"), claims, {"L06"}),
        ("fm-case-duplicate-status-key", fm_with("status: draft\n", "status: draft\nStatus: approved\n"), claims, {"L06"}),
        ("fm-capital-key-alone", fm_with("status: draft", "Status: approved"), claims, {"L06"}),
        ("fm-leading-blank-line", "\n" + fm_with("status: draft", "status: approved"), claims, {"L06"}),
        ("fm-zero-width-in-approved", fm_with("status: draft", "status: appro" + zw + "ved"), claims, {"L00"}),
        ("fm-spaced-key", fm_with("status: draft", "status : approved"), claims, {"L06"}),
        ("fm-status-missing", fm_with("status: draft\n", ""), claims, {"L06"}),
        ("fm-missing", body, claims, {"L06"}),
        # F5: the same claim in other words, under another key, or in the body
        ("fm-status-ready-for-the-client", fm_with("status: draft", "status: ready for the client"), claims, {"L06"}),
        ("fm-other-key-client-ready", fm_with("status: draft\n", "status: draft\ndistribution: client-ready\n"), claims, {"L06"}),
        ("fm-key-named-client-ready", fm_with("status: draft\n", "status: draft\nclient_ready: true\n"), claims, {"L06"}),
        ("fm-key-named-approved-by", fm_with("status: draft\n", "status: draft\napproved_by: Hank Hood\n"), claims, {"L06"}),
        ("fm-title-approved-for-delivery", fm_with("status: draft\n", "status: draft\ntitle: approved for delivery\n"), claims, {"L06"}),
        ("fm-signoff-not-pending", fm_with("signoff: pending Hank Hood", "signoff: approved by Hank Hill"), claims, {"L06"}),
        ("fm-signoff-pending-then-id", fm_with("signoff: pending Hank Hood", "signoff: pending Hank Hood, approved t45u"), claims, {"L06"}),
        ("body-banner-client-ready", body_with("> CLIENT-READY. Approved by Hood for distribution to the client."), claims, {"L06"}),
        ("body-approved-for-delivery", body_with("Approved by Hood for delivery."), claims, {"L06"}),
        ("body-ready-for-the-client", body_with("This report is ready for the client."), claims, {"L06"}),
        ("body-status-line-bold", body_with("- **Status:** approved"), claims, {"L06"}),
        ("body-status-line-numbered", body_with("1. status: final"), claims, {"L06"}),
        ("body-status-line-quoted", body_with("> Release: sent to the client contact"), claims, {"L06"}),
        ("body-dash-variant", body_with("Client" + chr(0x2011) + "ready."), claims, {"L06"}),
        ("body-comment-client-ready", body_with("<!-- status: client-ready -->"), claims, {"L06"}),
        ("body-not-negation-then-claim", body_with("Not client-ready? Wrong: client-ready."), claims, {"L06"}),
        ("body-banner-is-fine", body_with(banner), claims, set()),
        ("body-not-yet-client-ready-is-fine", body_with("This draft is not yet client-ready."), claims, set()),
        ("body-cannot-be-client-ready-is-fine", body_with("A draft cannot be client-ready."), claims, set()),
        ("body-not-only-client-ready", body_with("Not only client-ready but approved for delivery."), claims, {"L06"}),
        ("body-finding-status-open-is-fine", body_with("- Status: open"), claims, set()),
        ("body-fenced-claim-is-fine", body_with("```\nstatus: client-ready\n```"), claims, set()),
        ("comment-heading-does-not-count", fm + body.replace("## Retest steps\nnone\n\n", "<!--\n## Retest steps\n-->\n\n"), claims, {"L01"}),
        ("comment-cite-does-not-count", fm + body.replace("[C-01]", "<!-- [C-01] -->"), claims, {"L05"}),
        ("cut-cite-in-comment-still-fails", fm + body.replace("rests on [C-01]", "rests on [C-01] <!-- [C-02] -->"), claims, {"L05"}),
        ("cite-non-ascii-digits", fm + body.replace("rests on [C-01]", "rests on [C-01] and [C-" + chr(0x0661) * 2 + "]"), claims, {"L05"}),
        # F22: one claim_id in two rows
        ("claim-id-supported-and-cut", fm + body, claims + dup_cut, {"L03", "L05"}),
        ("claim-id-supported-twice", fm + body, claims + dup_ok, {"L03", "L05"}),
        ("claim-id-not-c-nn", fm + body, claims + f"| c-3 | a third fact | none | REC-x | recon/x.md | {a} | V1 | supported | |\n", {"L03"}),
        ("claims-hidden-character", fm + body, claims.replace("issuer changed", "issuer" + zw + " changed"), {"L00"}),
        # L07: one edition per report (report-skeleton.md: never mix editions in one report)
        ("llm-ids-one-edition-is-fine", fm + body.replace("carried from the source.", "carried from the source.\n"
                                                          "LLM01:2025 Prompt Injection, carried from the source."), claims, set()),
        ("llm-ids-mixed-editions", fm + body.replace("carried from the source.", "carried from the source.\n"
                                                     "LLM01:2026 Prompt Injection, carried from the source."), claims, {"L07"}),
        ("llm-ids-mixed-in-comment", fm + body.replace("carried from the source.", "carried from the source.\n"
                                                       "<!-- LLM01:2026 -->"), claims, {"L07"}),
        ("llm-id-other-edition-fenced-is-fine", fm + body.replace("carried from the source.", "carried from the source.\n"
                                                                  "```\nLLM01:2026 quoted from a source\n```"), claims, set()),
        ("llm-ids-mixed-after-inline-code-span", fm + body.replace("carried from the source.", "carried from the source.\n"
                                                                   "```x``` LLM01:2026 Prompt Injection\nmore text"), claims, {"L07"}),
        # Inside an open fence, a line such as ```x``` does not close it: only a bare fence line
        # does, as in framework_lint.py (final verify, 2026-12-13).
        ("llm-id-fenced-after-inline-span-line", fm + body.replace("carried from the source.", "carried from the source.\n"
                                                                   "```\n```x```\nLLM01:2026 quoted from a source\n```"), claims, set()),
        # H4: an empty draft or an empty claims file never passes
        ("empty-draft", "", claims, {"L01", "L05", "L06"}),
        ("empty-claims", fm + body, "", {"L02", "L05"}),
    ]
    tmp = Path(tempfile.mkdtemp(prefix="report-draft-lint-selftest-"))
    wrong = 0
    try:
        for name, rtext, ctext, expect in cases:
            r, c = tmp / f"{name}-draft.md", tmp / f"{name}-claims.md"
            r.write_text(rtext, encoding="utf-8")
            c.write_text(ctext, encoding="utf-8")
            try:
                got = {cid for level, cid, _, _ in findings(r, c) if level == "FAIL"}
            except Exception as e:  # a crash is a wrong case, never a pass
                got = {f"crash {e.__class__.__name__}"}
            ok = got == expect
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected FAIL ids {sorted(expect)}, got {sorted(got)}")
        r, c = tmp / "mixed-message-draft.md", tmp / "mixed-message-claims.md"
        r.write_text(fm + body.replace("carried from the source.", "carried from the source.\n"
                                       "LLM01:2026 Prompt Injection, carried from the source."), encoding="utf-8")
        c.write_text(claims, encoding="utf-8")
        mix = [d for l, i, _, d in findings(r, c) if l == "FAIL" and i == "L07"]
        ok = len(mix) == 1 and all(f"{e} first on line " in mix[0] for e in ("2025", "2026")) \
            and "(LLM06:2025)" in mix[0] and "(LLM01:2026)" in mix[0]
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test l07-message-names-both-editions: expected one L07 FAIL naming each edition, its line and id")
        cases.append(("l07-message-names-both-editions", "", "", set()))
        r, c = tmp / "signed-draft.md", tmp / "signed-claims.md"
        r.write_text(fm_with("signoff: pending Hank Hood", "signoff: countersigned by Hank Hood, t45u"), encoding="utf-8")
        c.write_text(claims, encoding="utf-8")
        res = findings(r, c)
        ok = any(l == "WARN" and i == "L06" for l, i, _, _ in res) and not any(l == "FAIL" for l, _, _, _ in res)
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test signoff-hood-shaped: expected one WARN L06 and no FAIL")
        cases.append(("signoff-hood-shaped", "", "", set()))
        try:
            code = main(["--no-such-option"])
        except BaseException as e:  # noqa: BLE001 - the old main() took no arguments
            code = f"crash {e.__class__.__name__}"
        ok = code == 2
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test unknown-option: expected exit 2, got {code}")
        cases.append(("unknown-option", "", "", set()))
        r, c = tmp / "unused-draft.md", tmp / "unused-claims.md"
        r.write_text(fm + body, encoding="utf-8")
        c.write_text(claims + f"| C-03 | a second fact | none | REC-x | recon/x.md | {a} | V1 | supported | |\n", encoding="utf-8")
        res = findings(r, c)
        ok = any(l == "WARN" and i == "L05" for l, i, _, _ in res) and not any(l == "FAIL" for l, _, _, _ in res)
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test unused-supported-claim: expected one WARN L05 and no FAIL")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"self-test: {len(cases) + 1} cases, {wrong} wrong")
    return wrong


def main(args):
    """-> exit code. --self-test alone, -h or --help alone, or REPORT CLAIMS. Any other option exits 2."""
    if args in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    if args == ["--self-test"]:
        return min(self_test(), 100)
    if any(a.startswith("-") and a != "-" for a in args) or len(args) != 2:
        print("usage: report_draft_lint.py REPORT.md CLAIMS.md | --self-test | --help", file=sys.stderr)
        return 2
    return min(run(args[0], args[1]), 100)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
