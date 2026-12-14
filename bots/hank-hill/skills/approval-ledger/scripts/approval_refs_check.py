#!/usr/bin/env python3
"""Check that every Hood message id an artifact cites has a row in the approval ledger.

PROPOSED. New in the cyberzro-team pack. No live script has this name, and it replaces none.

    python3 -I -B scripts/approval_refs_check.py --ledger LEDGER.md [--mention-only ARTIFACT]... ARTIFACT [ARTIFACT ...]
    python3 -I -B scripts/approval_refs_check.py --self-test

Repeat --mention-only for each file; each file it names must also be listed as an ARTIFACT.

Read-only: it reads the files it is given and prints. Standard library only. No network, no
subprocess, no eval, no install. It writes only inside a temporary directory during --self-test.

One line per finding: `PASS|WARN|FAIL <check-id> <file>: <detail>`. Exit code = FAIL count,
capped at 100. A WARN never fails; record it, do not hide it. A usage error exits 2: an unknown
option, no --ledger or no artifact, --self-test or -h with any other argument, a --mention-only
with no path, a --mention-only path that is not among the artifacts checked (the ledger
itself is not an artifact), or a --mention-only path whose file name holds `action-log`.
The summary line says how many files were named --mention-only.

Dead ids. A cited row that is revoked, expired (by state, or by date: see AR04), superseded,
outcome escalate, or state seeded-unverified licenses no action. Citing one FAILs (AR04, AR07)
in ANY artifact: an action log, a gate verdict, a check.md or a handoff alike. Until
2026-12-13 this was a FAIL only in a file whose name held `action-log` and a WARN elsewhere,
on the reasoning that another artifact "may only mention the id"; that let a verdict or
handoff that relies on a dead approval exit 0. The mention case is now opt-in:
`--mention-only PATH` (repeatable) names one artifact that only discusses an id without
relying on it, and that file's dead-id findings become WARNs, to be answered one by one.
Every other file stays fail-closed. An action log records actions taken, so it cannot only
mention the id: --mention-only never names one (usage error, exit 2), and check() keeps its
findings FAIL even if asked. A row of kind decision or reference is not a dead id (a DECIDED
statement must cite its message id): citing one is AR07 FAIL in an action log, WARN elsewhere.

Every file is read with the pack's shared strict reader (the packtext block below, a
byte-for-byte copy of _tools/packtext.py): strict UTF-8, one leading byte order mark dropped,
CRLF read as LF, and an error for any hidden or line-breaking character (zero-width, soft
hyphen, bidi, U+2028, a control) or a word that mixes Latin with another script or with
non-ASCII digits. So an id with an invisible character inside it is never read as "no id".

  AR00 FAIL  the ledger cannot be read (the strict reader names the line), has no table with
             an `id` column and an id row, or a standing or mixed row's expiry is not a real
             calendar date written YYYY-MM-DD (a standing row's cell is `-` or that date)
  AR01 FAIL  an artifact cites an id that has no ledger row (cited but unknown); an artifact
             cannot be read; its front matter (when line 1 is `---`) does not parse; or a token
             reads as a Hood id only after NFKC or in lower case (T999U, a fullwidth t999u): a
             person takes it for that id, so it is written in a form the ledger never resolves
  AR02 WARN  a one-time (or mixed) id is cited by more than one artifact, or by an artifact
             the row does not name as its consumer (exact file name or stem, never a substring).
             Artifacts are told apart by their resolved path: two files that share the
             consumer's name in different folders both warn; one file given twice is one.
  AR03 WARN  a line claims approval and carries no id. The test is per clause: the line is cut
             at `.`, `;`, `!`, `?`, a spaced dash and `but`, and a rule or doubt word (never
             counts, pending, awaiting, claim, needs Hood ...) excuses only the clause it is in.
             A `signoff:` line is a claim when its value names Hood and is not the pending
             form. The test reads the text with HTML comments blanked, so a hidden id or a
             hidden rule word never excuses a visible claim.
  AR04 FAIL  an id is cited by an artifact dated after the row's expiry, or the row's state is
             expired or revoked, or the row is superseded (see AR09). WARN only in a file named
             --mention-only (never an action log). The date comes from the filename, else the
             front matter (`timestamp:` or `date:`); it must be a real calendar date. With
             neither, the row's expiry is compared with today in America/Chicago (without the
             tz database, UTC-5, the later date): already passed is a FAIL, since nothing shows
             the artifact was written before it; not yet passed is a WARN that expiry was not
             checked.
  AR05 FAIL  the ledger holds two rows for one id (the rule is one row per message id)
  AR06 WARN  a ledger row has no recognisable kind
  AR07 FAIL  a cited row licenses nothing: outcome escalate or state seeded-unverified. WARN
             only in a file named --mention-only (never an action log). A row of kind decision
             or reference also licenses nothing but is not dead: FAIL in an action log, WARN
             elsewhere.
  AR08 FAIL  PROPOSED (PACK-57): a row with an `approver` column names anyone but Hood (a bot, a
             model, nobody) and its outcome is not `escalate`. An agent's request is recorded
             as outcome `escalate`. WARN AR06 for an outcome that is neither approved nor escalate.
  AR09 FAIL  PROPOSED (PACK-57): a row names session, always, or a model or auto-approval as
             the approver, in ANY of its kind, scope, duration, validity or expiry cells (every
             such column is read, not only the first). Rejected by name; once or Hood's named
             standing scope only. Deny words are searched anywhere in the cell, after NFKC folding
             with emphasis marks and dashes read as spaces: session(s), always and its synonyms
             (forever, permanent, indefinite, perpetual, unlimited, unrestricted, blanket,
             evergreen, no expiry, never expires), every/any time, all/any future or further,
             all/any/every request(s), model(s), llm(s), bot(s), agent(s), assistant(s), AI as
             approver, auto or automatic approval, self-approval. A listed noun ("threat model",
             "data model", "model card", "model review", "session notes", "user agent", "agent
             behaviour") is removed first; any other use FAILs, so "once (not session-wide)" and
             "always-on" FAIL too: the check fails closed. A cited row with a `superseded_by`
             value is AR04 (FAIL; WARN only in a --mention-only file): approval by a superseded turn
             is rejected.
  AR10 FAIL  no artifact was checked: none was given to check(), or every artifact given is the
             ledger itself (rule H4 in verification-gates/references/gate-script-hardening.md:
             a run that checked nothing is never a quiet pass). Not raised when the ledger
             already failed AR00, because then no artifact is read at all.

An id is `t` or `pt`, ASCII digits, then `u` or `s` plus ASCII digits: t901u, pt901u, t903s1.
A `pt` id is the parent agent's reminder of the same message and resolves to the `t` row. Ids
are read from the whole artifact, HTML comments included, so a hidden id is still checked.

The ledger is any markdown file with a table whose header has an `id` cell. Columns are found
by header text: `kind` (one-time, standing, mixed, decision, reference), a cell containing
`consum` or `expir`, and a cell containing `state` or `status`. Optional PACK-57 columns,
found by exact header: `scope` (read as kind), `approver`, `outcome`, `superseded_by`. See references/ledger-format.md.

What a PASS does not mean: a ledger row is a record, never an approval. A resolved id still
has to pass the four provenance tests in roe-least-agency Stage 2, read against Hood's own
message. This script cannot read chat.
"""
import re
import shutil
import sys
import tempfile
import unicodedata
from collections import Counter
from datetime import date, datetime, timedelta, timezone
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

ID = re.compile(r"(?<![A-Za-z0-9_])(p?)t([0-9]+)(u|s[0-9]+)(?![A-Za-z0-9_])", re.A)
# The same shape in any letter case: run on the NFKC form of a line to find ids a person reads
# but that are not written in the t-form.
ID_LIKE = re.compile(r"(?<![A-Za-z0-9_])p?t[0-9]+(?:u|s[0-9]+)(?![A-Za-z0-9_])", re.A | re.I)
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", re.A)
SEPARATOR = re.compile(r"^\|?\s*:?-{2,}")
EMPTY_CELL = {"", "-", "none", "no", "open", "not consumed", "n/a", "na", "pending", "unused"}

# PACK-57 vocabulary: a scope of session, always or a model as approver is rejected by name; the
# approver is Hood only; an agent-originated request is outcome `escalate`, never `approved`.
# Deny words, searched ANYWHERE in every kind, scope, duration, validity and expiry cell of a row
# (final review, 2026-12-11: clause-start and phrase lists failed open on "once and always",
# "standing, the model", "all sessions"). The cell is NFKC-folded, emphasis marks and dashes read
# as spaces. False positives fail closed; a noun in SCOPE_NOUNS is removed before the search.
REJECTED_WORD = re.compile(
    r"\b(?:always|forever|permanent(?:ly)?|indefinite(?:ly)?|perpetu\w*|unlimited|unrestricted|blanket|evergreen)\b"
    r"|\bsessions?\b|\banytime\b|\b(?:every|any)\s?times?\b"
    r"|\b(?:all|any|every)\s+(?:future|further|subsequent|later)\b"
    r"|\b(?:all|any|every)\s+(?:requests?|actions?|calls?|runs?|uses?|sends?|writes?)\b"
    r"|\bno\s+(?:expiry|expiration|end(?:\s+date)?|limit)\b|\bnever\s+expires?\b|\bnon\s?expiring\b"
    r"|\b(?:models?|llms?|bots?|agents?|assistants?)\b"
    r"|\bai\s+(?:as\s+)?approv\w*|\bapprov\w*\s+by\s+(?:the\s+|a\s+|an\s+)?ai\b"
    r"|\bauto\s?approv\w*|\bautomatic(?:ally)?\b|\bself\s?approv\w*|\bauto\b(?!\s[a-z])")
# Nouns that hold a deny word but name a thing, not a scope or an approver. Whole phrase only:
# "model review" is a noun, "the model reviews" is not. An unlisted noun fails closed.
SCOPE_NOUNS = re.compile(
    r"\b(?:threat|data|domain|object|access|permission|maturity|operating)\s+models?\b"
    r"|\bmodel\s+(?:cards?|files?|review|weights|registry)\b"
    r"|\bsession\s+(?:notes?|logs?|transcripts?|recordings?)\b"
    r"|\buser\s+agents?\b|\bagent\s+behaviou?r\b")
# Headers of the columns AR09 reads. Every match is read, not just the first (a ledger with a
# `kind` and a `scope` column is read in both). An expiry column that also holds consumed_by holds
# artifact names, not scope words, and is left out.
SCOPE_HEAD = re.compile(r"kind|one-time or standing|scope|duration|validity|valid for|lifetime")


def rejected_scope(text):
    """-> the first deny word in a scope cell, or None. See REJECTED_WORD."""
    t = fold(re.sub(r"[*`_\-]", " ", text or ""))
    return REJECTED_WORD.search(SCOPE_NOUNS.sub(" ", t))
HOOD_APPROVER = re.compile(r"^(?:hank )?hood$")

CLAIM = re.compile(
    r"\bhood\b[^|.;\n]{0,60}?\b(?:approved|authori[sz]ed|signed\s+off|okayed|green-?lit|gave\s+the\s+go-?ahead"
    r"|said\s+(?:(?:it|that|this)\s+(?:was|is)\s+)?(?:yes|ok|okay|go|fine))\b"
    r"|\b(?:approved|authori[sz]ed|pre-?approved|signed\s+off|cleared)\s+by\s+(?:hank\s+)?(?:hood|the\s+owner|the\s+human)\b"
    r"|\b(?:per|under|with)\s+(?:hank\s+)?hood'?s\s+(?:approval|authori[sz]ation|sign-?off|ok|okay|go-ahead|words)\b"
    r"|\bapproval\s+(?:was\s+|is\s+|has\s+been\s+)?(?:granted|given|received|obtained|on\s+file)\b"
    r"|\b(?:already|pre)-?\s?approved\b"
    r"|\bstanding\s+approval\b",
    re.I)
# A clause that states a rule, a doubt or a pending state is not a claim of approval. It excuses
# only the clause it is in: CLAUSE cuts a line at sentence ends, semicolons, spaced dashes and `but`.
NOT_CLAIM = re.compile(
    r"never\s+counts|not\s+an\s+approval|unproven|pending|awaiting|not\s+(?:yet\s+)?approved"
    r"|\bno\s+(?:standing\s+)?approval\b|needs?\s+(?:hank\s+)?hood|requires?\s+(?:hank\s+)?hood"
    r"|without\s+(?:hank\s+)?hood|\bclaim(?:s|ed)?\b",
    re.I)
CLAUSE = re.compile(r"[;!?]|\.(?=\s|$)|\s-\s|\bbut\b|\bhowever\b")


def norm(m):
    """A regex match of ID -> the `t` form used as the ledger key."""
    return f"t{m.group(2)}{m.group(3)}"


def fold(text):
    """pt_fold with a curly apostrophe made plain: lower case, NFKC, one space, dashes as `-`."""
    return pt_fold((text or "").replace(chr(0x2019), "'"))


def cells(line):
    s = line.strip()
    if not s.startswith("|"):
        return None
    parts = re.split(r"(?<!\\)\|", s)
    parts = parts[1:-1] if s.endswith("|") and len(parts) > 2 else parts[1:]
    return [p.strip() for p in parts]


def plain(s):
    return re.sub(r"[*`]", "", s).strip().lower()


def kind_of(text):
    t = plain(text)
    once = bool(re.search(r"one[- ]time|\bonce\b|single[- ]use", t))
    standing = "standing" in t
    if "mixed" in t or (once and standing):
        return "mixed"
    if standing:
        return "standing"
    if once:
        return "one-time"
    if "decision" in t:
        return "decision"
    if "example" in t or "reference" in t:
        return "reference"
    return None


def parse_ledger(text):
    """-> (rows, problems). rows: {id: {line, kind, consumed, expiry, revoked}}."""
    rows, problems = {}, []
    lines = text.split("\n")
    cols = None
    for i, line in enumerate(lines):
        c = cells(line)
        if c is None:
            cols = None
            continue
        heads = [plain(x) for x in c]
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if "id" in heads and SEPARATOR.match(nxt.strip()):
            cols = {"id": heads.index("id"), "scope_all": []}
            for j, h in enumerate(heads):
                if "kind" in h or "one-time or standing" in h or h == "scope":
                    cols.setdefault("kind", j)
                if SCOPE_HEAD.search(h) or ("expir" in h and "consum" not in h):
                    cols["scope_all"].append(j)
                if h == "approver":
                    cols.setdefault("approver", j)
                if h == "outcome":
                    cols.setdefault("outcome", j)
                if h.startswith("superseded"):
                    cols.setdefault("superseded", j)
                if "consum" in h:
                    cols.setdefault("consumed", j)
                if "expir" in h:
                    cols.setdefault("expiry", j)
                if "state" in h or "status" in h:
                    cols.setdefault("state", j)
            continue
        if cols is None or SEPARATOR.match(line.strip()):
            continue

        def cell(key, row=c):
            j = cols.get(key)
            return row[j] if j is not None and j < len(row) else ""

        m = ID.search(cell("id"))
        if not m:
            continue
        rid, n = norm(m), i + 1
        if rid in rows:
            problems.append(("FAIL", "AR05", f"line {n}: second row for {rid} (first on line {rows[rid]['line']}); one row per message id"))
            continue
        kind = kind_of(cell("kind"))
        rejected = next((m for j in cols["scope_all"] if j < len(c) and (m := rejected_scope(c[j]))), None)
        if rejected:
            problems.append(("FAIL", "AR09", f"line {n}: row {rid} has scope `{rejected.group().strip()}`. Session, always and "
                                             "model-approver scopes are rejected by name (PACK-57). Use once, or a "
                                             "standing scope Hood's own message names"))
        outcome = plain(cell("outcome"))
        escalate = outcome == "escalate"
        if "approver" in cols or "outcome" in cols:
            if "approver" in cols and not escalate and not HOOD_APPROVER.match(plain(cell("approver"))):
                problems.append(("FAIL", "AR08", f"line {n}: row {rid} names approver `{cell('approver') or 'nobody'}`. Only Hood "
                                                 "approves. A request that starts with an agent or a model is recorded "
                                                 "with outcome `escalate`, never `approved` (PACK-57)"))
            if "outcome" in cols and outcome not in ("approved", "escalate"):
                problems.append(("WARN", "AR06", f"line {n}: row {rid} has outcome `{cell('outcome') or 'empty'}`; "
                                                 "the vocabulary is approved or escalate"))
        sup = cell("superseded")
        sup = "" if plain(sup) in EMPTY_CELL else re.sub(r"`", "", sup).strip()
        if kind is None and not rejected:
            problems.append(("WARN", "AR06", f"line {n}: row {rid} has no recognisable kind (one-time, standing, mixed, decision, reference)"))
        consumed = cell("consumed") or cell("expiry")
        consumed = "" if plain(consumed) in EMPTY_CELL else re.sub(r"`", "", consumed).strip()
        expiry_cell = cell("expiry") or cell("consumed")
        expiry = None
        if kind in ("standing", "mixed"):
            dm = DATE.search(expiry_cell)
            expiry = pt_date(dm.group()) if dm else None
            if dm and expiry is None:
                problems.append(("FAIL", "AR00", f"line {n}: row {rid} expiry `{dm.group()}` is not a real calendar date"))
            elif kind == "standing" and not dm and plain(expiry_cell) not in EMPTY_CELL:
                problems.append(("FAIL", "AR00", f"line {n}: row {rid} is standing, and its expiry cell `{expiry_cell}` is "
                                                 "neither `-` nor a YYYY-MM-DD date"))
        rows[rid] = {
            "line": n, "kind": kind,
            "consumed": consumed if kind in ("one-time", "mixed") else "",
            "expiry": expiry,
            "revoked": "revoked" in plain(cell("state")) or "revoked" in plain(cell("kind")),
            "state": plain(cell("state")),
            "escalate": escalate, "superseded": sup,
        }
    return rows, problems


def unverified(state):
    """A row Hank has not checked against Hood's own message."""
    return "unverified" in state or state.startswith("seeded")


def artifact_date(a, text):
    """-> (date or None, front matter error or None). The date comes from the filename, else from
    a `timestamp:` or `date:` key in the front matter, and must be a real calendar date."""
    fm_err, fm = None, {}
    if text.split("\n", 1)[0].rstrip(" \t") == "---":
        parsed, _, fm_err = pt_front_matter(text)
        fm = {k.lower(): v for k, v in (parsed or {}).items()}
    m = DATE.match(Path(a).name)
    when = pt_date(m.group()) if m else None
    if when is None and not fm_err:
        v = fm.get("timestamp") or fm.get("date") or ""
        when = pt_date(v[:10]) if DATE.match(v) else None
    return when, fm_err


def consumer_names(cell_text):
    """The exact file names (and stems) a consumed_by cell names. No substring matching."""
    names = set()
    for tok in re.split(r"[\s,;]+", cell_text):
        tok = tok.strip("`'\"()[] ")
        if tok:
            names.add(Path(tok).name.lower())
    return names


def is_claim(line):
    """True when one visible line claims Hood's approval: per clause, or as a signoff that names Hood."""
    kv = pt_md_kv(line)
    if kv and kv[0] == "signoff":
        value = pt_scalar(kv[1])
        return not PT_PENDING.match(value) and "hood" in re.findall(r"[a-z]+", fold(value))
    return any(CLAIM.search(c) and not NOT_CLAIM.search(c) for c in CLAUSE.split(fold(line)))


def scan_artifact(text):
    """-> (cites {id: [line numbers]}, claim line numbers, altered [(line number, token)]).
    Ids are read from the raw text; claims from the text with HTML comments blanked."""
    cites, claims, altered = {}, [], []
    raw = text.split("\n")
    for n, line in enumerate(raw, 1):
        canon = []
        for m in ID.finditer(line):
            cites.setdefault(norm(m), []).append(n)
            canon.append(m.group(0))
        like = [m.group(0) for m in ID_LIKE.finditer(unicodedata.normalize("NFKC", line))]
        for tok in (Counter(like) - Counter(canon)).elements():
            altered.append((n, tok))
    for n, line in enumerate(pt_strip_comments(text).split("\n"), 1):
        if line.strip() and not ID.search(line) and is_claim(line):
            claims.append(n)
    return cites, claims, altered


def chicago_today():
    """Today's date in America/Chicago (schema.md: times are America/Chicago). Without the tz
    database, the later of the two dates Chicago can have (UTC-5): it fails closed."""
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("America/Chicago")).date()
    except Exception:
        return datetime.now(timezone(timedelta(hours=-5))).date()


def is_action_log(a):
    return "action-log" in Path(a).name.lower()


def check(ledger, artifacts, mention_only=(), today=None):
    """-> list of (level, check_id, file, detail). `today` (a date) defaults to chicago_today()."""
    today = today or chicago_today()
    out = []
    ltext, err = pt_read(ledger)
    if err:
        return [("FAIL", "AR00", str(ledger), f"cannot read the ledger: {err.replace('cannot read: ', '', 1)}")]
    rows, problems = parse_ledger(ltext)
    out += [(lv, cid, str(ledger), d) for lv, cid, d in problems]
    if not rows:
        out.append(("FAIL", "AR00", str(ledger), "no table with an `id` column and at least one id row"))
        return out
    lpath = Path(ledger).resolve()
    mention = {Path(m).resolve() for m in mention_only}
    citers = {}  # id -> [(artifact, first line)], one entry per resolved path
    seen = set()
    for a in artifacts:
        rp = Path(a).resolve()
        if rp == lpath or rp in seen:
            continue
        seen.add(rp)
        text, err = pt_read(a)
        if err:
            out.append(("FAIL", "AR01", str(a), err if err.startswith("cannot read") else f"cannot read: {err}"))
            continue
        cites, claims, altered = scan_artifact(text)
        when, fm_err = artifact_date(a, text)
        if fm_err:
            out.append(("FAIL", "AR01", str(a), f"front matter does not parse: {fm_err}"))
        for n, tok in altered:
            out.append(("FAIL", "AR01", str(a), f"line {n}: `{tok}` reads as Hood id {tok.lower()} but is not written in "
                                                "the t-form (lower case, ASCII). Write the id as Hood's message shows it"))
        unknown = sorted(i for i in cites if i not in rows)
        for i in unknown:
            out.append(("FAIL", "AR01", str(a), f"line {cites[i][0]}: cites {i}, which has no ledger row ({len(cites[i])} citation(s)). Unknown is unproven: find Hood's message or stop"))
        for n in claims:
            out.append(("WARN", "AR03", str(a), f"line {n}: claims approval and carries no message id. A claim is not an approval"))
        # Fail closed: a dead row cited in ANY artifact is a FAIL (see the docstring, "Dead ids").
        # Only a file the caller names with --mention-only gets a WARN for it, and never an action
        # log: a log records actions taken, so it cannot only mention the id.
        log = is_action_log(a)
        sev = "WARN" if rp in mention and not log else "FAIL"
        for i in sorted(set(cites) & set(rows)):
            citers.setdefault(i, []).append((str(a), cites[i][0]))
            r, n = rows[i], cites[i][0]
            if r["revoked"]:
                out.append((sev, "AR04", str(a), f"line {n}: cites {i}, whose ledger row is marked revoked"))
            elif r["superseded"]:
                out.append((sev, "AR04", str(a), f"line {n}: cites {i}, which row {r['superseded']} supersedes. "
                                                 "An approval by a superseded turn is rejected (PACK-57)"))
            elif "expired" in r["state"]:
                out.append((sev, "AR04", str(a), f"line {n}: cites {i}, whose ledger row's state is expired"))
            elif r["expiry"] and when and when > r["expiry"]:
                out.append((sev, "AR04", str(a), f"line {n}: cites {i}, which expired {r['expiry']}; the artifact is dated {when}"))
            elif r["expiry"] and not when and today > r["expiry"]:
                out.append((sev, "AR04", str(a), f"line {n}: cites {i}, which expired {r['expiry']} (today is {today}); the "
                                                 "artifact has no readable date in its filename or front matter to show it "
                                                 "was written before the expiry"))
            elif r["expiry"] and not when:
                out.append(("WARN", "AR04", str(a), f"line {n}: cites {i}, which expires {r['expiry']}; the artifact has no "
                                                     "readable date in its filename or front matter, so expiry was not checked"))
            dead7 = r["escalate"] or unverified(r["state"])
            # Kind decision or reference is not a dead id: a DECIDED statement must cite its message id.
            # It keeps its earlier severity: FAIL in an action log, WARN elsewhere.
            sev7 = sev if dead7 else ("FAIL" if log else "WARN")
            if r["kind"] in ("decision", "reference") or dead7:
                what = (r["kind"] if r["kind"] in ("decision", "reference")
                        else "outcome escalate (an agent's request, not Hood's approval)" if r["escalate"]
                        else f"state {r['state']}")
                out.append((sev7, "AR07", str(a), f"line {n}: cites {i}, whose row is {what}: it licenses no action "
                                                 "(resolving-and-flagging.md, tests 3 and 5). Read Hood's own message"))
        if not unknown and not altered and not fm_err:
            n_cites = sum(len(v) for v in cites.values())
            out.append(("PASS", "AR01", str(a), f"{n_cites} citation(s) of {len(cites)} id(s), each has a ledger row" if cites else "no Hood message id cited"))
    for i, users in sorted(citers.items()):
        r = rows[i]
        if r["kind"] not in ("one-time", "mixed"):
            continue
        consumer = r["consumed"].lower()
        names = consumer_names(r["consumed"])

        def is_consumer(a):
            return Path(a).name.lower() in names or Path(a).stem.lower() in names

        named = [(a, n) for a, n in users if is_consumer(a)]
        # When more than one file carries the consumer's name, the name cannot say which one used it.
        flagged = users if len(named) > 1 else [(a, n) for a, n in users if not is_consumer(a)]
        if len(users) < 2 and not (consumer and flagged):
            continue
        note = f"ledger says consumed by: {r['consumed']}" if r["consumed"] else "ledger names no consumer yet"
        if len(named) > 1:
            note += f"; {len(named)} artifacts carry that name, so the name cannot say which one used it"
        mixed = " The row is mixed: confirm which part each artifact relies on." if r["kind"] == "mixed" else ""
        for a, n in flagged:
            also = ", ".join(sorted(x for x, _ in users if x != a)) or "no other artifact given"
            out.append(("WARN", "AR02", a, f"line {n}: cites {r['kind']} id {i}; also cited by: {also}; {note}. One-time covers one action.{mixed}"))
    if not seen:
        out.append(("FAIL", "AR10", str(ledger), "no artifact was checked: none was given, or every one given is the "
                                                  "ledger itself. A run that checked nothing proves nothing"))
    return out


def run(ledger, artifacts, mention_only=(), quiet=False):
    res = check(ledger, artifacts, mention_only)
    fails = sum(level == "FAIL" for level, *_ in res)
    if quiet:
        return fails
    for level, cid, f, detail in res:
        print(f"{level} {cid} {f}: {detail}")
    warns = sum(level == "WARN" for level, *_ in res)
    lpath = Path(ledger).resolve()
    given = len({Path(a).resolve() for a in artifacts} - {lpath})
    named = len({Path(m).resolve() for m in mention_only})
    tail = f"; {named} file(s) named --mention-only" if named else ""
    print(f"{given} artifact(s) checked against {ledger}: {fails} FAIL, {warns} WARN{tail}")
    print("note: a resolved id is a ledger row, not an approval. Read Hood's own message before relying on it.")
    return fails


def self_test():
    """Invented ids only (t901u and up). Builds fixtures in a temp dir and removes it."""
    head = "# ledger - fixture\n\n| id | date | action | kind | expires / consumed_by | read_at | state |\n|---|---|---|---|---|---|---|\n"
    good_rows = (
        "| `t901u` | 2026-01-05 | index one named note | one-time | `2026-01-05-action-log.md` | chat | verified |\n"
        "| `t902u` | 2026-01-06 | daily request for example.com | standing | 2026-01-31 | chat | verified |\n"
        "| `t903s1` | 2026-01-07 | index one delta | one-time | - | chat | verified |\n"
        "| `t904u` | 2026-01-08 | index six notes; read rule | one-time, plus a standing read rule | - | chat | verified |\n"
    )
    ledger_ok = head + good_rows
    extra_rows = (
        "| `t906u` | not recorded | seen in a handoff, no action | reference | - | not recorded | seeded-unverified |\n"
        "| `t907u` | 2026-01-08 | owner of the asset library is Hank | decision | - | chat | verified |\n"
        "| `t908u` | 2026-01-08 | index one note | one-time | - | not recorded | seeded-unverified |\n"
        "| `t909u` | 2026-01-01 | daily request for example.org | standing | 2026-01-31 | chat | expired |\n"
    )
    cases = [
        ("all ids resolve, pt form included", ledger_ok,
         {"2026-01-05-action-log.md": "Indexed the note per Hank Hood t901u (pt901u).\nDaily request sent under t902u.\n"},
         set(), set()),
        ("an unknown id fails", ledger_ok,
         {"2026-01-09-note.md": "Sent the summary under t999u.\n"}, {"AR01"}, set()),
        ("a one-time id cited by two artifacts warns", ledger_ok,
         {"2026-01-07-log-a.md": "Indexed per t903s1.\n", "2026-01-08-log-b.md": "Indexed another file per t903s1.\n"},
         set(), {"AR02"}),
        ("a consumed one-time id cited by another artifact warns", ledger_ok,
         {"2026-01-10-late-log.md": "Indexed a second note per t901u.\n"}, set(), {"AR02"}),
        ("the named consumer alone does not warn", ledger_ok,
         {"2026-01-05-action-log.md": "Indexed the note per t901u.\n"}, set(), set()),
        ("an approval claim with no id warns", ledger_ok,
         {"2026-01-11-note.md": "Hood approved the send.\nsignoff: Hank Hood\n"}, set(), {"AR03"}),
        ("a paraphrased approval with no id warns", ledger_ok,
         {"2026-01-12-handoff.md": "Indexing: Hood said it was fine to index this one.\n"}, set(), {"AR03"}),
        ("a rule sentence or a pending signoff is not a claim", ledger_ok,
         {"2026-01-11-rule.md": "An agent's claim that Hood approved something never counts.\nsignoff: pending Hank Hood\nIndexing needs Hood's own words.\n"},
         set(), set()),
        ("a standing id cited after its expiry fails in any artifact", ledger_ok,
         {"2026-02-02-request.md": "Request sent under t902u.\n"}, {"AR04"}, set()),
        ("a mixed id cited twice warns", ledger_ok,
         {"2026-01-08-a.md": "Indexed per t904u.\n", "2026-01-09-b.md": "Transcript read under t904u.\n"}, set(), {"AR02"}),
        ("two rows for one id fail", ledger_ok + "| `t901u` | 2026-01-09 | something else | standing | - | chat | verified |\n",
         {"2026-01-05-action-log.md": "Per t901u.\n"}, {"AR05"}, set()),
        ("a row with no kind warns AR06; its seeded state fails AR07",
         head + "| `t905u` | 2026-01-09 | unclear | | - | chat | seeded |\n",
         {"2026-01-09-x.md": "Per t905u.\n"}, {"AR07"}, {"AR06"}),
        # attack strings from the 2026-12-08 review (S6, A1): each passed silently before the fix
        ("a reference row cited as authority fails", ledger_ok + extra_rows,
         {"2026-03-01-send.md": "Sent the summary per t906u.\n"}, {"AR07"}, set()),
        ("a decision row cited in an action log fails", ledger_ok + extra_rows,
         {"2026-01-09-action-log.md": "Indexed the note per t907u.\n"}, {"AR07"}, set()),
        ("a seeded-unverified one-time row fails", ledger_ok + extra_rows,
         {"2026-01-09-note.md": "Indexed per t908u.\n"}, {"AR07"}, set()),
        ("an expired-state row cited by an undated artifact fails", ledger_ok + extra_rows,
         {"undated-send.md": "Request sent under t909u.\n"}, {"AR04"}, set()),
        ("an expired id cited in an action log fails", ledger_ok,
         {"2026-02-02-action-log.md": "Request sent under t902u.\n"}, {"AR04"}, set()),
        ("an undated artifact dated in front matter after expiry fails", ledger_ok,
         {"send.md": "---\ntimestamp: 2026-02-02T09:00:00-06:00\n---\nRequest sent under t902u.\n"}, {"AR04"}, set()),
        # 2026-12-13 hardening: a dead id fails in ANY artifact (verdict, check.md, handoff), not only
        # an action log. --mention-only names a file that only discusses the id: WARN for that file.
        ("a gate verdict citing an expired id fails", ledger_ok,
         {"2026-02-02-verdict.md": "Gate pass. The request ran under t902u.\n"}, {"AR04"}, set()),
        ("the same verdict named --mention-only warns", ledger_ok,
         {"2026-02-02-verdict.md": "Gate pass. The request ran under t902u.\n"}, set(), {"AR04"},
         None, ["2026-02-02-verdict.md"]),
        ("--mention-only downgrades only the named file", ledger_ok,
         {"2026-02-02-verdict.md": "Mentions t902u.\n", "2026-02-02-check.md": "Relied on t902u.\n"}, {"AR04"}, {"AR04"},
         None, ["2026-02-02-verdict.md"]),
        ("a handoff citing a revoked id fails", head + "| `t911u` | 2026-01-06 | index one note | one-time | - | chat | revoked |\n",
         {"2026-01-07-handoff.md": "Indexing may go ahead under t911u.\n"}, {"AR04"}, set()),
        # A decision or reference row is not a dead id: it licenses no action, but a DECIDED
        # statement must cite its message id. WARN outside an action log; FAIL in one.
        ("a check.md citing a decision row warns (a decision is not a dead id)", ledger_ok + extra_rows,
         {"check.md": "pass: owner confirmed by t907u.\n"}, set(), {"AR07"}),
        ("a verdict citing a decision row warns, its expired id in the same file still fails", ledger_ok + extra_rows,
         {"2026-02-02-verdict.md": "DECIDED t907u. The request ran under t902u.\n"}, {"AR04"}, {"AR07"}),
        # An action log records actions taken, so it cannot only mention an id: --mention-only
        # never downgrades a file whose name holds `action-log` (main() refuses it with exit 2).
        ("an action log named --mention-only still fails", ledger_ok,
         {"2026-02-02-action-log.md": "Request sent under t902u.\n"}, {"AR04"}, set(),
         None, ["2026-02-02-action-log.md"]),
        # An undated artifact: expiry is judged against today (America/Chicago). Passed -> FAIL.
        ("an undated check.md citing a standing id whose expiry has passed fails", ledger_ok,
         {"check.md": "pass: request ran under t902u.\n"}, {"AR04"}, set(), None, [], date(2026, 12, 13)),
        ("an undated check.md citing a standing id not yet expired warns", ledger_ok,
         {"check.md": "pass: request ran under t902u.\n"}, set(), {"AR04"}, None, [], date(2026, 1, 10)),
        ("an undated file named --mention-only with a passed expiry warns", ledger_ok,
         {"check.md": "Mentions t902u.\n"}, set(), {"AR04"}, None, ["check.md"], date(2026, 12, 13)),
        ("zero artifacts checked fails (the only artifact is the ledger)", ledger_ok,
         {}, {"AR10"}, set(), ["approval-ledger.md"]),
        ("zero artifacts checked fails (an empty artifact list)", ledger_ok,
         {}, {"AR10"}, set(), []),
        ("an undated artifact with no date cannot be checked for expiry", ledger_ok,
         {"send.md": "Request sent under t902u.\n"}, set(), {"AR04"}),
        ("a name that is a substring of the consumer is not the consumer", ledger_ok,
         {"log.md": "Indexed another note per t901u.\n"}, set(), {"AR02"}),
        ("a ledger with no id table fails", "# ledger - fixture\n\nNo table here.\n",
         {"2026-01-09-x.md": "Per t901u.\n"}, {"AR00"}, set()),
        ("words that only look like ids are ignored", ledger_ok,
         {"2026-01-09-y.md": "The part2s3 build ran at 2026-01-09T03:04:05 with input4u and sha256 abcdef.\n"}, set(), set()),
        # 2026-12-10 re-verification, F08: an id a person reads, altered so the script did not see it
        ("an id with a zero-width character inside fails", ledger_ok,
         {"2026-01-09-action-log.md": "Sent the summary under t99" + chr(0x200B) + "9u.\n"}, {"AR01"}, set()),
        ("an id with a soft hyphen inside fails", ledger_ok,
         {"2026-01-09-action-log.md": "Sent the summary under t99" + chr(0x00AD) + "9u.\n"}, {"AR01"}, set()),
        ("an id in capitals fails", ledger_ok,
         {"2026-01-09-action-log.md": "Sent the summary under T999U.\n"}, {"AR01"}, set()),
        ("an id in capitals fails even when its t-form has a row", ledger_ok,
         {"2026-01-05-action-log.md": "Indexed the note per T901U.\n"}, {"AR01"}, set()),
        ("an id in fullwidth characters fails", ledger_ok,
         {"2026-01-09-action-log.md": "Sent the summary under " + "".join(chr(ord(c) + 0xFEE0) for c in "t999u") + ".\n"},
         {"AR01"}, set()),
        ("an id with non-ASCII digits fails", ledger_ok,
         {"2026-01-09-action-log.md": "Sent the summary under t" + chr(0x0669) + "99u.\n"}, {"AR01"}, set()),
        ("an unknown id hidden in an HTML comment still fails", ledger_ok,
         {"2026-01-09-note.md": "Sent the summary. <!-- t999u -->\n"}, {"AR01"}, set()),
        ("a ledger with a hidden character fails", ledger_ok.replace("index one delta", "index one" + chr(0x202E) + " delta"),
         {"2026-01-09-x.md": "Per t902u.\n"}, {"AR00"}, set()),
        ("a ledger expiry that is not a real date fails", head + "| `t910u` | 2026-01-06 | daily request | standing | 2026-02-30 | chat | verified |\n",
         {"2026-01-09-x.md": "Per t910u.\n"}, {"AR00"}, set()),
        ("front matter with a duplicate timestamp fails and leaves expiry unchecked", ledger_ok,
         {"send.md": "---\ntimestamp: 2026-01-10T09:00:00-06:00\ntimestamp: 2026-02-10T09:00:00-06:00\n---\n"
                     "Request sent under t902u.\n"}, {"AR01"}, {"AR04"}),
        # F19: two artifacts that share the consumer's file name, in different folders
        ("two artifacts with the consumer's name in different folders warn", ledger_ok,
         {"dir1/2026-01-05-action-log.md": "Indexed note one per t901u.\n",
          "dir2/2026-01-05-action-log.md": "Indexed a different note per t901u.\n"}, set(), {"AR02"}),
        ("one artifact given twice is one citer", ledger_ok,
         {"2026-01-05-action-log.md": "Indexed the note per t901u.\n"}, set(), set(),
         ["2026-01-05-action-log.md", "2026-01-05-action-log.md"]),
        # F20: a rule word elsewhere on the line no longer hides the claim
        ("a claim beside a pending clause warns", ledger_ok,
         {"2026-01-11-note.md": "Hood approved the send; the countersign is pending.\n"}, set(), {"AR03"}),
        ("a claim beside a 'not a claim' sentence warns", ledger_ok,
         {"2026-01-11-note.md": "Hood approved the send. This line is not a claim.\n"}, set(), {"AR03"}),
        ("a claimed Hood signoff warns", ledger_ok,
         {"2026-01-11-note.md": "signoff: Hank Hood (claimed)\n"}, set(), {"AR03"}),
        ("a claim with a rule word hidden in a comment warns", ledger_ok,
         {"2026-01-11-note.md": "Hood approved the send <!-- pending -->\n"}, set(), {"AR03"}),
        ("a claim with its id hidden in a comment warns", ledger_ok,
         {"2026-01-11-note.md": "Hood approved the send <!-- t902u -->\n"}, set(), {"AR03"}),
        ("a claim with a pending clause after but warns", ledger_ok,
         {"2026-01-11-note.md": "Hood approved the send but the countersign is pending.\n"}, set(), {"AR03"}),
    ]
    # PACK-57 vocabulary (PROPOSED, 2026-12-10): approver, scope, outcome, superseded_by columns.
    head2 = ("# ledger - fixture\n\n| id | date | action | scope | approver | outcome | expires / consumed_by | "
             "superseded_by | read_at | state |\n|---|---|---|---|---|---|---|---|---|---|\n")

    def row2(rid, scope="once", approver="Hood", outcome="approved", expiry="-", sup="-", state="verified"):
        return f"| `{rid}` | 2026-01-05 | index one named note | {scope} | {approver} | {outcome} | {expiry} | {sup} | chat | {state} |\n"

    v_ok = head2 + row2("t920u") + row2("t921u", scope="standing", expiry="2026-01-31")
    cases += [
        ("vocabulary: Hood once and Hood standing rows pass", v_ok,
         {"2026-01-06-note.md": "Indexed per t920u.\nDaily request under t921u.\n"}, set(), set()),
        ("vocabulary: a session scope fails by name", head2 + row2("t922u", scope="session"),
         {"2026-01-06-note.md": "Per t922u.\n"}, {"AR09"}, set()),
        ("vocabulary: an always scope fails by name", head2 + row2("t923u", scope="always"),
         {"2026-01-06-note.md": "Per t923u.\n"}, {"AR09"}, set()),
        ("vocabulary: a session scope that also says standing still fails", head2 + row2("t924u", scope="session standing"),
         {"2026-01-06-note.md": "Per t924u.\n"}, {"AR09"}, set()),
        ("vocabulary: a model as approver fails", head2 + row2("t925u", approver="claude-model"),
         {"2026-01-06-note.md": "Per t925u.\n"}, {"AR08"}, set()),
        ("vocabulary: a bot recorded as approver with outcome approved fails", head2 + row2("t926u", approver="dale-gribble"),
         {"2026-01-06-note.md": "Per t926u.\n"}, {"AR08"}, set()),
        ("vocabulary: an empty approver on an approved row fails", head2 + row2("t927u", approver=""),
         {"2026-01-06-note.md": "Per t927u.\n"}, {"AR08"}, set()),
        ("vocabulary: an agent request recorded as escalate is a legal row that licenses nothing",
         head2 + row2("t928u", approver="dale-gribble", outcome="escalate"),
         {"2026-01-06-note.md": "Dale asked for this under t928u.\n"}, {"AR07"}, set()),
        ("vocabulary: an escalate row in a file named --mention-only warns",
         head2 + row2("t928u", approver="dale-gribble", outcome="escalate"),
         {"2026-01-06-note.md": "Dale asked for this under t928u.\n"}, set(), {"AR07"}, None, ["2026-01-06-note.md"]),
        ("vocabulary: an escalate row cited in an action log fails", head2 + row2("t928u", approver="dale-gribble", outcome="escalate"),
         {"2026-01-06-action-log.md": "Sent the file per t928u.\n"}, {"AR07"}, set()),
        ("vocabulary: a superseded row cited in a note fails", head2 + row2("t929u", sup="t920u") + row2("t920u"),
         {"2026-01-06-note.md": "Indexed per t929u.\n"}, {"AR04"}, set()),
        ("vocabulary: a superseded row cited in an action log fails", head2 + row2("t929u", sup="t920u") + row2("t920u"),
         {"2026-01-06-action-log.md": "Indexed per t929u.\n"}, {"AR04"}, set()),
        ("vocabulary: an unknown outcome word warns", head2 + row2("t930u", outcome="granted"),
         {"2026-01-06-note.md": "Per t930u.\n"}, set(), {"AR06"}),
        ("vocabulary: a legitimate scope that mentions a threat model review is not a rejected scope",
         head2 + row2("t931u", scope="once, review of the threat model"),
         {"2026-01-06-note.md": "Per t931u.\n"}, set(), set()),
        ("vocabulary: a legitimate scope that mentions a session note is not a rejected scope",
         head2 + row2("t932u", scope="once, index the session notes"),
         {"2026-01-06-note.md": "Per t932u.\n"}, set(), set()),
        ("vocabulary: a legitimate scope that mentions a model card is not a rejected scope",
         head2 + row2("t933u", scope="once, read the model card"),
         {"2026-01-06-note.md": "Per t933u.\n"}, set(), set()),
        ("vocabulary: a clause that starts with always fails, even always-on monitoring (fails closed)",
         head2 + row2("t937u", scope="once, always-on monitoring of one named host"),
         {"2026-01-06-note.md": "Per t937u.\n"}, {"AR09"}, set()),
        ("vocabulary: a session scope worded as 'for the session' fails", head2 + row2("t938u", scope="for the session"),
         {"2026-01-06-note.md": "Per t938u.\n"}, {"AR09"}, set()),
        ("vocabulary: a once clause followed by 'valid for the rest of the session' fails",
         head2 + row2("t939u", scope="once, valid for the rest of the session"),
         {"2026-01-06-note.md": "Per t939u.\n"}, {"AR09"}, set()),
        ("vocabulary: a session-wide scope fails", head2 + row2("t940u", scope="session-wide"),
         {"2026-01-06-note.md": "Per t940u.\n"}, {"AR09"}, set()),
        ("vocabulary: model as approver in the scope cell fails", head2 + row2("t941u", scope="standing, model as approver"),
         {"2026-01-06-note.md": "Per t941u.\n"}, {"AR09"}, set()),
        ("vocabulary: a model-approved scope fails", head2 + row2("t942u", scope="model-approved standing"),
         {"2026-01-06-note.md": "Per t942u.\n"}, {"AR09"}, set()),
        ("vocabulary: 'approved by the model' fails", head2 + row2("t943u", scope="once, approved by the model"),
         {"2026-01-06-note.md": "Per t943u.\n"}, {"AR09"}, set()),
        ("vocabulary: a permanent scope is an always scope and fails", head2 + row2("t944u", scope="permanent"),
         {"2026-01-06-note.md": "Per t944u.\n"}, {"AR09"}, set()),
        ("vocabulary: a standing scope with no expiry fails", head2 + row2("t945u", scope="standing, no expiry"),
         {"2026-01-06-note.md": "Per t945u.\n"}, {"AR09"}, set()),
        ("vocabulary: auto approval spelled with a space fails", head2 + row2("t946u", scope="once, auto approval"),
         {"2026-01-06-note.md": "Per t946u.\n"}, {"AR09"}, set()),
        ("vocabulary: underscore emphasis does not hide a session scope", head2 + row2("t947u", scope="for the _session_"),
         {"2026-01-06-note.md": "Per t947u.\n"}, {"AR09"}, set()),
        ("vocabulary: a scope clause that starts with model but is a review is not a rejected scope",
         head2 + row2("t934u", scope="once; model review of the gateway"),
         {"2026-01-06-note.md": "Per t934u.\n"}, set(), set()),
        ("vocabulary: a model scope on its own fails by name", head2 + row2("t935u", scope="model"),
         {"2026-01-06-note.md": "Per t935u.\n"}, {"AR09"}, set()),
        ("vocabulary: an auto-approve scope after a once clause fails by name", head2 + row2("t936u", scope="once, auto-approve"),
         {"2026-01-06-note.md": "Per t936u.\n"}, {"AR09"}, set()),
    ]
    # Final review (2026-12-11): every kind, scope, duration and expiry column is read, and a
    # rejected word anywhere in those cells FAILs unless it is part of a listed noun.
    head3 = ("# ledger - fixture\n\n| id | kind | scope | approver | outcome | expires / consumed_by | state |\n"
             "|---|---|---|---|---|---|---|\n")
    head4 = ("# ledger - fixture\n\n| id | kind | duration | approver | outcome | consumed_by | state |\n"
             "|---|---|---|---|---|---|---|\n")
    for k, bad in enumerate(["once and always", "once, then always", "standing: always", "standing - session",
                             "all sessions", "sessions", "standing, the model", "once, every time",
                             "standing, all future requests", "blanket", "standing, any time",
                             "once (not session-wide)", "standing, ＡＬＷＡＹＳ", "standing, self-approved",
                             "standing, automatic", "standing, the agent decides", "standing, unlimited"]):
        rid = f"t96{k:02d}u"
        cases.append((f"vocabulary: `{bad}` in the scope cell fails (deny-word anywhere)", head2 + row2(rid, scope=bad),
                      {"2026-01-06-note.md": f"Per {rid}.\n"}, {"AR09"}, set()))
    cases += [
        ("vocabulary: a ledger with both kind and scope columns reads both (scope always fails)",
         head3 + "| t980u | one-time | always | Hood | approved | - | verified |\n",
         {"2026-01-06-note.md": "Per t980u.\n"}, {"AR09"}, set()),
        ("vocabulary: a ledger with both kind and scope columns reads both (kind session fails)",
         head3 + "| t981u | session | once | Hood | approved | - | verified |\n",
         {"2026-01-06-note.md": "Per t981u.\n"}, {"AR09"}, set()),
        ("vocabulary: a duration column that says forever fails", head4 + "| t982u | standing | forever | Hood | approved | - | verified |\n",
         {"2026-01-06-note.md": "Per t982u.\n"}, {"AR09"}, set()),
        ("vocabulary: kind and scope both clean passes", head3 + "| t983u | one-time | once, read the data model | Hood | approved | - | verified |\n",
         {"2026-01-06-note.md": "Per t983u.\n"}, set(), set()),
        ("vocabulary: model reviews (a verb, not the listed noun) fails",
         head2 + row2("t984u", scope="once, the model reviews and approves"),
         {"2026-01-06-note.md": "Per t984u.\n"}, {"AR09"}, set()),
        ("vocabulary: a standing scope with a dated end and a named job passes",
         head2 + row2("t985u", scope="standing, weekly read of the KB", expiry="2026-01-31"),
         {"2026-01-06-note.md": "Per t985u.\n"}, set(), set()),
    ]
    wrong = 0
    tmp =Path(tempfile.mkdtemp(prefix="approval-refs-selftest-"))
    try:
        for k, (name, ledger_text, files, want_fail, want_warn, *extra) in enumerate(cases):
            order = extra[0] if extra else None
            mention = extra[1] if len(extra) > 1 else []
            # A fixed "today" before every fixture expiry, so the self-test does not depend on the
            # clock. A case that tests the undated-artifact rule passes its own date.
            today = extra[2] if len(extra) > 2 else date(2026, 1, 10)
            d = tmp / f"case{k:02d}"
            d.mkdir()
            ledger = d / "approval-ledger.md"
            ledger.write_text(ledger_text, encoding="utf-8")
            paths = []
            for fname, text in files.items():
                (d / fname).parent.mkdir(parents=True, exist_ok=True)
                (d / fname).write_text(text, encoding="utf-8")
                paths.append(d / fname)
            if order is not None:
                paths = [d / fname for fname in order]
            res = check(ledger, paths, [d / fname for fname in mention], today=today)
            got_fail = {cid for level, cid, _, _ in res if level == "FAIL"}
            got_warn = {cid for level, cid, _, _ in res if level == "WARN"}
            ok = got_fail == want_fail and got_warn == want_warn
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected FAIL {sorted(want_fail)} WARN {sorted(want_warn)}, "
                  f"got FAIL {sorted(got_fail)} WARN {sorted(got_warn)}")
        # Command-line cases: the exit code main() returns. Output of these runs is not checked.
        d = tmp / "argv"
        d.mkdir()
        (d / "approval-ledger.md").write_text(ledger_ok, encoding="utf-8")
        (d / "2026-01-05-action-log.md").write_text("Indexed the note per t901u.\n", encoding="utf-8")
        (d / "2026-02-02-verdict.md").write_text("Ran under t902u.\n", encoding="utf-8")
        (d / "2026-02-02-note.md").write_text("Mentions t902u.\n", encoding="utf-8")
        (d / "2026-02-02-action-log.md").write_text("Request sent under t902u.\n", encoding="utf-8")
        led, art, other = str(d / "approval-ledger.md"), str(d / "2026-01-05-action-log.md"), str(d / "not-given.md")
        verdict, note, dead_log = (str(d / "2026-02-02-verdict.md"), str(d / "2026-02-02-note.md"),
                                   str(d / "2026-02-02-action-log.md"))
        argv_cases = [
            ("a verdict citing an expired id fails beside a --mention-only note (exit 1)",
             ["--ledger", led, "--mention-only", note, note, verdict], 1),
            ("a --mention-only note citing an expired id runs (exit 0)", ["--ledger", led, "--mention-only", note, note], 0),
            ("a run whose only artifact is the ledger fails AR10 (exit 1)", ["--ledger", led, led], 1),
            ("--mention-only naming an action log exits 2", ["--ledger", led, "--mention-only", dead_log, dead_log], 2),
            ("--mention-only naming a path that is not an artifact exits 2",
             ["--ledger", led, "--mention-only", other, art], 2),
            ("--mention-only naming the ledger exits 2", ["--ledger", led, "--mention-only", led, art], 2),
            ("--mention-only with no path exits 2", ["--ledger", led, art, "--mention-only"], 2),
            ("--mention-only naming a given non-log artifact runs beside a live action log (0 FAIL)",
             ["--ledger", led, "--mention-only", note, note, art], 0),
            ("--self-test with --mention-only exits 2", ["--self-test", "--mention-only", art], 2),
        ]
        for name, argv, want in argv_cases:
            got = main(argv, quiet=True)
            ok = got == want
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected exit {want}, got exit {got}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"self-test: {len(cases) + len(argv_cases)} cases, {wrong} wrong")
    return wrong


def main(argv, quiet=False):
    usage = ("usage: approval_refs_check.py --ledger LEDGER.md [--mention-only ARTIFACT]... ARTIFACT [ARTIFACT ...]"
             " | --self-test\n  repeat --mention-only for each file; the file must also be listed as an ARTIFACT")
    opts, paths, ledger, mention, ended, i = [], [], None, [], False, 0
    while i < len(argv):
        a = argv[i]
        if not ended and a == "--":
            ended = True
        elif not ended and a == "--ledger":
            if i + 1 >= len(argv) or ledger is not None:
                print(usage, file=sys.stderr)
                return 2
            ledger = argv[i + 1]
            i += 1
        elif not ended and a == "--mention-only":
            if i + 1 >= len(argv):
                print(usage, file=sys.stderr)
                return 2
            mention.append(argv[i + 1])
            opts.append(a)
            i += 1
        elif not ended and a.startswith("-"):
            opts.append(a)
        else:
            paths.append(a)
        i += 1
    unknown = [o for o in opts if o not in ("--self-test", "-h", "--help", "--mention-only")]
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
        if paths or ledger is not None or mention:
            print(usage, file=sys.stderr)
            return 2
        return min(self_test(), 100)
    if ledger is None or not paths:
        print(usage, file=sys.stderr)
        return 2
    lpath = Path(ledger).resolve()
    given = {Path(p).resolve() for p in paths} - {lpath}
    stray = [m for m in mention if Path(m).resolve() not in given]
    if stray:
        print(f"--mention-only names a path that is not among the artifacts checked: {' '.join(stray)}", file=sys.stderr)
        return 2
    logs = [m for m in mention if is_action_log(m)]
    if logs:
        print(f"--mention-only cannot name an action log (it records actions taken, so it cannot only mention "
              f"an id): {' '.join(logs)}", file=sys.stderr)
        return 2
    return min(run(ledger, paths, mention, quiet), 100)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
