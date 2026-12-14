#!/usr/bin/env python3
"""Lint a client letter draft before it goes to Hood. PROPOSED: form checks only.

    python3 -I -B scripts/correspondence_lint.py LETTER.md [LETTER.md ...]
    python3 -I -B scripts/correspondence_lint.py --self-test

A letter draft is an artifact: front matter (the internal envelope, never sent) and a body (the
letter). Layout: references/letter-templates.md. Rules for what a letter says:
references/letter-content-rules.md. Only the files named on the command line are read.

  CL00  the file is readable under the pack's shared strict reader (strict UTF-8; no hidden or
        line-breaking character; no word that mixes scripts), its front matter parses, and the
        body below it is not empty
  CL01  the envelope: `letter_type` is critical-finding-notice, interim-status-note or
        retest-closure-letter; `status` is exactly `draft - not sent` (case, dashes and spaces
        folded); no front-matter key is named after a send, an address or an approval
        (sent, sent_to, to, cc, bcc, delivered_to, approved_by, hood_approval, client_ready, ...)
  CL02  the envelope fields for the type: `engagement` is CZ-YYYY-NNN-client; `recipient_role` is
        filled and not a <placeholder> (WARN on `unknown - ask Hood`);
        `finding_ids` is one comma-separated line of ids (a notice and a retest letter need at
        least one; an interim note may say `none`); a notice's `validation` is `gated` (then
        `gate_ref` is filled) or `tester-reported, not yet validated` (then `hood_message_id` is
        one Hood message id and `gate_ref` is `none`: a WARN, since an id in a file is a claim a
        person checks in chat); a retest letter has a `gate_ref`; `hood_message_id`, when
        present, is `none` or one id such as t901u
  CL03  the body: the banner `DRAFT - not sent`; the engagement id; every finding id; every
        required `##` section of the type, each with text under it; an early warning says
        `tester-reported, not yet validated`. Text inside an HTML comment or a code fence never
        counts toward this pass
  CL04  no claim tag such as [C-03] (NFKC-folded, so [C-０３] is caught)
  CL05  no hash: a run of 40 or more hex digits, or a shortened one such as 3fcef87e...04c2
  CL06  no path: an absolute path (two segments, or a system root such as /workspace), a home
        path (~/), a Windows or UNC path, file://, or a pack root ({KB}, {WS}, {ENG}). A URL's
        own path is not a path here
  CL07  no fenced code block (``` or ~~~)
  CL08  no line claims the letter was sent, emailed, delivered or forwarded ("was sent", "we
        emailed", "sent to", a `Sent:` or `Status: sent` line), unless a negation or a modal
        comes within the three words before it ("nothing was sent", "will be sent to")
  CL09  no line claims Hood approved, cleared or signed off ("approved by Hood", "Hood has
        approved", "approved for release", an `Approved by:` line), with the same negation
        rule. With a valid `hood_message_id` the line is a WARN a person checks; without, a FAIL
  CL10  no email address in the body or in `recipient_role`
  CL11  retest letter: a results table with columns finding_id, retested, result, evidence_ref
        and note (outside comments and fences; a bold header does not count); one row per
        finding id, no other row, no id twice; retested is `retested` or `not retested`; result
        is fixed, not fixed, partially fixed or could not test, and a row with no result FAILs;
        a retested row is not `could not test` and has an evidence_ref; a not retested row
        reads `could not test`, says why in note
  CL12  a sentence such as "all findings are fixed" stands only in a retest letter whose every
        row reads fixed and whose rows cover every finding id; anywhere else it FAILs
  CL13  WARN an internal process id in the body: GATE-, REQ-, RCPT-, GOV-, SCOPE-, IR-, a risk
        id R-YYYY-NNN or a Hood message id

Banned content (CL04 to CL10, CL12) is read on every body line, HTML comments and fences
included: hidden text still reaches a client who is sent the raw file. The envelope may hold
hashes and paths; it is never sent.

Limits: it reads patterns, not meaning. It cannot see exploit detail, a payload in prose,
another client's name, a phone number, a wrong severity or a relative internal path; a person
reads the letter for those (references/letter-content-rules.md). Secret-shaped lines are
artifact_lint A10's job. A sent or approval claim phrased in a way the patterns do not know
passes. Standard library only. No network, no subprocess. Read-only: writes nothing except
inside a temporary directory during --self-test. One line per finding:
`PASS|WARN|FAIL CLnn <file>: <detail>`. Exit code = number of FAIL lines, capped at 100. A run
that checked nothing FAILs. An unknown option, --self-test or -h beside anything else, or no
file exits 2 and reads nothing.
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


# ---------------------------------------------------------------------------------------------
# The checks
# ---------------------------------------------------------------------------------------------

TYPES = ("critical-finding-notice", "interim-status-note", "retest-closure-letter")
SECTIONS = {
    "critical-finding-notice": ["what we found", "severity", "what we know", "not yet validated",
                                "interim options for you", "contact"],
    "interim-status-note": ["progress", "what we know", "not yet validated", "next steps",
                            "what we need from you", "contact"],
    "retest-closure-letter": ["retest scope", "results", "what remains open", "contact"],
}
STATUS = "draft - not sent"
EARLY_LABEL = "tester-reported, not yet validated"
VALIDATION = ("gated", EARLY_LABEL)
# Envelope keys named after a send, an address or an approval (CL01).
MARK_KEYS = {"sent", "sent_to", "sent_on", "sent_at", "sent_by", "date_sent", "send_date", "delivered",
             "delivered_to", "delivered_on", "emailed", "emailed_to", "to", "cc", "bcc", "recipient_email",
             "recipient_address", "approved", "approved_by", "approved_on", "approval", "hood_approval",
             "signed_off_by", "cleared_by", "authorised_by", "authorized_by", "client_ready", "released",
             "released_to"}
SENT_BODY_KEYS = {"sent", "sent_to", "sent_on", "sent_at", "date_sent", "delivered", "delivered_to",
                  "delivered_on", "emailed", "emailed_to"}
APPROVAL_BODY_KEYS = {"approved", "approved_by", "approval", "hood_approval", "signed_off_by", "cleared_by",
                      "authorised_by", "authorized_by"}
# Words that, within the three words before a match, make it a negation, a condition or a plan.
SKIP_WORDS = {"not", "never", "no", "nothing", "none", "nor", "without", "unless", "until", "before",
              "if", "once", "when", "after", "awaiting", "pending", "will", "would", "shall", "should",
              "may", "might", "can", "could", "must", "be"}
NEG_VALUE = re.compile(r"^(?:no|not|never|none|pending|awaiting)\b", re.A)

ENGAGEMENT = re.compile(r"^CZ-[0-9]{4}-[0-9]{3}-[a-z0-9]+(?:-[a-z0-9]+)*$", re.A)
ID_SHAPE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$", re.A)
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", re.A)
CLAIM_TAG = re.compile(r"\[\s*c\s*-\s*[0-9]+", re.A)
LONG_HEX = re.compile(r"(?<![0-9a-f])[0-9a-f]{40,}(?![0-9a-f])", re.A)
SHORT_HEX = re.compile(r"(?<![0-9a-z])[0-9a-f]{6,}\.{2,}[0-9a-f]{4,}(?![0-9a-z])", re.A)
_LEAD = r"(?:^|(?<=[\s(\[{<\"'`=,;:]))"
ROOTS = r"(?:workspace|home|root|etc|var|tmp|usr|opt|srv|mnt|Users|Volumes|private|data)"
PATHS = [
    re.compile(_LEAD + r"/[A-Za-z0-9._@+~-]+/[A-Za-z0-9._@+~-]+", re.A),
    re.compile(_LEAD + r"/" + ROOTS + r"(?![A-Za-z0-9_-])", re.A),
    re.compile(r"\{(?:KB|WS|ENG)\}", re.A),
    re.compile(_LEAD + r"~/", re.A),
    re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:\\[^\s]", re.A),
    re.compile(_LEAD + r"\\\\[A-Za-z0-9]", re.A),
    re.compile(r"\bfile://", re.A | re.I),
]
FENCE = re.compile(r"^ {0,3}(?:```|~~~)")
_VERB_SENT = r"(?:sent|emailed|e-mailed|mailed|delivered|forwarded|dispatched|transmitted|shared|uploaded|posted)"
SENT = [
    re.compile(r"\b(?:was|were|has been|have been|had been|got|been)\s+" + _VERB_SENT + r"\b"),
    re.compile(r"\b(?:i|we|peggy|cyberzro|hank|hood|they|the parent)\s+(?:(?:have|has|had|already|just)\s+)*"
               + _VERB_SENT + r"\b"),
    re.compile(r"\b(?:sent|emailed|e-mailed|mailed|delivered|forwarded|dispatched)\s+(?:to|on|at|via)\b"),
]
_VERB_OK = r"(?:approved|authori[sz]ed|signed off|signed-off|cleared|okayed|countersigned|green-?lit)"
APPROVAL = [
    re.compile(r"\b" + _VERB_OK + r"\s+(?:by|from)\s+(?:hank\s+)?hood\b"),
    re.compile(r"\b(?:hank\s+)?hood\s+(?:(?:has|had|already|just)\s+)*" + _VERB_OK + r"\b"),
    re.compile(r"\b(?:approved|cleared|authori[sz]ed)\s+(?:to\s+(?:send|release|deliver|share)|for\s+(?:sending|release|"
               r"delivery|distribution|the client))\b"),
    re.compile(r"\bhood'?s\s+(?:approval|sign-?off|go-?ahead)\s+(?:was\s+|has been\s+)?(?:given|received|granted|obtained)\b"),
]
ALL_FIXED = [
    re.compile(r"\b(?:all|every|everything|each)\b(?:\s+[\w'-]+){0,6}?\s+(?:are|were|is|was|have been|has been|been)\s+"
               r"(?:now\s+|fully\s+|all\s+)?(?:fixed|remediated|resolved|closed|addressed)\b"),
    re.compile(r"\ball\s+(?:fixed|remediated|resolved|closed)\b"),
]
PROCESS_ID = re.compile(r"(?<![A-Za-z0-9-])(?:(?:GATE|REQ|RCPT|GOV|SCOPE|IR)-[0-9]{4}-|R-[0-9]{4}-[0-9]{3}(?![0-9]))", re.A)
RESULTS_COLS = ["finding_id", "retested", "result", "evidence_ref", "note"]
RETESTED = ("retested", "not retested")
RESULTS = ("fixed", "not fixed", "partially fixed", "could not test")


def _blank_fences(lines):
    """-> lines with every fenced block (markers included) blanked, line count kept."""
    out, fence = [], None
    for line in lines:
        m = FENCE.match(line)
        if m:
            mark = line.lstrip()[:3]
            if fence is None:
                fence = mark
            elif fence == mark and line.strip() == mark:
                fence = None
            out.append("")
            continue
        out.append("" if fence else line)
    return out


def _cells(line):
    s = line.strip()
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") else s
    return [c.strip().strip("`").strip() for c in s.split("|")]


def _tables(lines):
    """-> [(header names lower-cased, [row dict])] for each pipe table in lines (already blanked)."""
    out, i = [], 0
    while i < len(lines) - 1:
        if lines[i].lstrip().startswith("|") and re.match(r"^\s*\|?\s*:?-{3,}", lines[i + 1]):
            head = [h.lower() for h in _cells(lines[i])]
            rows, j = [], i + 2
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                c = _cells(lines[j])
                rows.append(dict(zip(head, c + [""] * (len(head) - len(c)))))
                j += 1
            out.append((head, rows))
            i = j
        else:
            i += 1
    return out


def _sections(lines):
    """-> {folded heading: text under it} for each `##` heading in lines (already blanked)."""
    out, cur = {}, None
    for line in lines:
        m = re.match(r"^#{1,6}\s+(.*?)\s*#*\s*$", line)
        if m:
            level = len(line) - len(line.lstrip("#"))
            if level == 2:
                name = re.sub(r"^[0-9]+[.)]\s*", "", pt_fold(m.group(1)))
                cur = name
                out.setdefault(cur, "")
            elif level == 1:
                cur = None
            continue
        if cur is not None:
            out[cur] += line.strip() + "\n"
    return out


def _skipped(folded, start):
    """True when one of the three words before `start` negates, conditions or plans the claim."""
    before = re.findall(r"[a-z']+", folded[:start])[-3:]
    return any(w in SKIP_WORDS for w in before)


def _claim(folded, patterns):
    for rx in patterns:
        for m in rx.finditer(folded):
            if not _skipped(folded, m.start()):
                return m.group(0)
    return None


def _ids(value):
    """-> (list of ids, problem or None) from a one-line, comma-separated finding_ids value."""
    v = (value or "").strip()
    if v.startswith("[") and v.endswith("]"):
        v = v[1:-1]
    parts = [p.strip().strip("\"'").strip() for p in v.split(",")]
    parts = [p for p in parts if p]
    if not parts or (len(parts) == 1 and pt_fold(parts[0]) == "none"):
        return [], None
    bad = [p for p in parts if not ID_SHAPE.match(p)]
    if bad:
        return [], f"finding id `{bad[0]}` is not one token: write finding_ids on one line, comma-separated"
    return parts, None


def _present(token, text):
    return re.search(r"(?<![A-Za-z0-9-])" + re.escape(token) + r"(?![A-Za-z0-9-])", text) is not None


def _filled(value):
    v = (value or "").strip()
    return bool(v) and pt_fold(v) not in ("none", "null", "~", "n/a") and not v.startswith("<")


def findings(path):
    """-> list of (level, check_id, detail) for one letter draft."""
    text, err = pt_read(path)
    if err:
        return [("FAIL", "CL00", err)]
    fm, start, err = pt_front_matter(text)
    if err:
        return [("FAIL", "CL00", f"front matter: {err}")]
    lines = text.split("\n")
    body = lines[start:]
    if not "".join(body).strip():
        return [("FAIL", "CL00", "the body below the front matter is empty: there is no letter to check")]
    out = [("PASS", "CL00", f"readable; front matter parses; body has {len(body)} line(s)")]
    first = start + 1  # 1-based number of the first body line
    fmk = {k.lower(): v for k, v in fm.items()}

    # CL01 envelope
    n0 = len(out)
    ltype = pt_fold(fmk.get("letter_type", ""))
    if ltype not in TYPES:
        out.append(("FAIL", "CL01", f"letter_type `{fmk.get('letter_type', '')}` is not one of " + ", ".join(TYPES)))
        ltype = None
    if pt_fold(fmk.get("status", "")) != STATUS:
        out.append(("FAIL", "CL01", f"status `{fmk.get('status', '')}` is not exactly `{STATUS}`"))
    for k in sorted(fmk):
        if k in MARK_KEYS:
            out.append(("FAIL", "CL01", f"front-matter key `{k}` is named after a send, an address or an approval: "
                        "a draft holds none; the recipient goes by role in recipient_role"))
    if len(out) == n0:
        out.append(("PASS", "CL01", f"letter_type {ltype}, status `{STATUS}`, no send or approval field"))

    # CL02 envelope fields
    n0 = len(out)
    eng = (fmk.get("engagement") or "").strip()
    eng_ok = bool(ENGAGEMENT.match(eng))
    if not eng_ok:
        out.append(("FAIL", "CL02", f"engagement `{eng}` is not CZ-YYYY-NNN-client: use the id Hood issued"))
    role = (fmk.get("recipient_role") or "").strip()
    if not role or role.startswith("<"):
        out.append(("FAIL", "CL02", "recipient_role is empty or a placeholder: name the role the engagement record gives"))
    elif pt_fold(role) == "unknown - ask hood":
        out.append(("WARN", "CL02", "recipient_role is `unknown - ask Hood`: Hood names the recipient role before any send"))
    ids, problem = _ids(fmk.get("finding_ids"))
    if problem:
        out.append(("FAIL", "CL02", problem))
    elif ltype in ("critical-finding-notice", "retest-closure-letter") and not ids:
        out.append(("FAIL", "CL02", f"a {ltype} names at least one finding id in finding_ids"))
    hood = (fmk.get("hood_message_id") or "none").strip()
    hood_ok = PT_HOOD_ID.fullmatch(hood) is not None
    if pt_fold(hood) != "none" and not hood_ok:
        out.append(("FAIL", "CL02", f"hood_message_id `{hood}` is not `none` or one Hood message id such as t901u"))
    gate = fmk.get("gate_ref")
    if ltype == "critical-finding-notice":
        val = pt_fold(fmk.get("validation", ""))
        if val not in VALIDATION:
            out.append(("FAIL", "CL02", f"validation `{fmk.get('validation', '')}` is not `gated` or `{EARLY_LABEL}`"))
        elif val == "gated" and not _filled(gate):
            out.append(("FAIL", "CL02", "a gated notice names its gate note in gate_ref"))
        elif val == EARLY_LABEL:
            if not hood_ok:
                out.append(("FAIL", "CL02", "an early warning needs hood_message_id: the Hood message that asked for it"))
            else:
                out.append(("WARN", "CL02", f"early warning cites Hood message {hood}: an id in a file is a claim; a person "
                            "checks in chat that this message asks for this early warning"))
            if _filled(gate):
                out.append(("FAIL", "CL02", "a tester-reported finding has passed no gate: gate_ref is `none`"))
    elif ltype == "retest-closure-letter" and not _filled(gate):
        out.append(("FAIL", "CL02", "a retest letter names the gate note of its retest records in gate_ref"))
    if not any(lv == "FAIL" and c == "CL02" for lv, c, _ in out[n0:]):
        out.append(("PASS", "CL02", f"envelope fields filled for {ltype or 'the letter'}"))

    # Visible body: comments and fences blanked, for everything that counts toward a pass.
    visible = _blank_fences(pt_strip_comments("\n".join(body)).split("\n"))
    vis_text = "\n".join(visible)
    vis_fold = pt_fold(vis_text)

    # CL03 body
    n0 = len(out)
    if STATUS not in vis_fold:
        out.append(("FAIL", "CL03", f"no visible `DRAFT - not sent` banner in the letter"))
    if eng_ok and not _present(eng, vis_text):
        out.append(("FAIL", "CL03", f"the letter does not name the engagement {eng}"))
    for fid in ids:
        if not _present(fid, vis_text):
            out.append(("FAIL", "CL03", f"the letter does not name finding {fid}"))
    if ltype:
        secs = _sections(visible)
        for name in SECTIONS[ltype]:
            if name not in secs:
                out.append(("FAIL", "CL03", f"no `## {name}` section (a {ltype} needs it)"))
            elif not secs[name].strip():
                out.append(("FAIL", "CL03", f"the `## {name}` section has no visible text"))
        if ltype == "critical-finding-notice" and pt_fold(fmk.get("validation", "")) == EARLY_LABEL and EARLY_LABEL not in vis_fold:
            out.append(("FAIL", "CL03", f"an early warning says `{EARLY_LABEL}` in the letter itself"))
    if len(out) == n0:
        out.append(("PASS", "CL03", "banner, engagement, finding ids and every required section present"))

    # CL04 to CL10, CL12, CL13: every body line, comments and fences included.
    rows = None
    if ltype == "retest-closure-letter":
        for head, trows in _tables(visible):
            if all(col in head for col in RESULTS_COLS):
                rows = trows
                break
    all_fixed_ok = (ltype == "retest-closure-letter" and bool(rows) and bool(ids)
                    and all(pt_fold(r.get("result", "")) == "fixed" for r in rows)
                    and {r.get("finding_id", "") for r in rows} == set(ids) and len(rows) == len(ids))
    bad = {c: 0 for c in ("CL04", "CL05", "CL06", "CL07", "CL08", "CL09", "CL10", "CL12")}
    fence = None
    for i, line in enumerate(body):
        where = f"line {first + i}"
        folded = pt_fold(line)
        if CLAIM_TAG.search(folded):
            bad["CL04"] += 1
            out.append(("FAIL", "CL04", f"{where}: a claim tag such as [C-03]: it stays in the source map"))
        if LONG_HEX.search(folded) or SHORT_HEX.search(folded):
            bad["CL05"] += 1
            out.append(("FAIL", "CL05", f"{where}: a hash, whole or shortened: use an evidence_ref label"))
        if any(rx.search(line) for rx in PATHS):
            bad["CL06"] += 1
            out.append(("FAIL", "CL06", f"{where}: a path: name the system as the scope record does"))
        m = FENCE.match(line)
        if m:
            mark = line.lstrip()[:3]
            if fence is None:
                fence = mark
                bad["CL07"] += 1
                out.append(("FAIL", "CL07", f"{where}: a fenced code block: no tool output or code in a letter"))
            elif fence == mark and line.strip() == mark:
                fence = None
        kv = pt_md_kv(line)
        key, value = (kv[0], pt_fold(kv[1])) if kv else ("", "")
        sent = _claim(folded, SENT)
        if not sent and key in SENT_BODY_KEYS and value and not NEG_VALUE.match(value):
            sent = f"{key}: {value}"
        if not sent and key == "status" and re.search(r"\b(?:sent|delivered|emailed)\b", value) and "not sent" not in value:
            sent = f"status: {value}"
        if sent:
            bad["CL08"] += 1
            out.append(("FAIL", "CL08", f"{where}: claims the letter was sent (`{sent}`): a draft is never sent by you"))
        ok = _claim(folded, APPROVAL)
        if not ok and key in APPROVAL_BODY_KEYS and value and not NEG_VALUE.match(value):
            ok = f"{key}: {value}"
        if not ok and key == "status" and re.search(r"\b(?:approved|cleared)\b", value) and "not approved" not in value:
            ok = f"status: {value}"
        if ok:
            if hood_ok:
                out.append(("WARN", "CL09", f"{where}: claims Hood's approval (`{ok}`), citing {hood}: a person checks "
                            "that message in chat"))
            else:
                bad["CL09"] += 1
                out.append(("FAIL", "CL09", f"{where}: claims Hood's approval (`{ok}`) with no hood_message_id: never "
                            "write that Hood approved"))
        if EMAIL.search(line):
            bad["CL10"] += 1
            out.append(("FAIL", "CL10", f"{where}: an email address: recipients and contacts go by role"))
        if not line.lstrip().startswith("|"):
            fixed = _claim(folded, ALL_FIXED)
            if fixed and not all_fixed_ok:
                bad["CL12"] += 1
                out.append(("FAIL", "CL12", f"{where}: `{fixed}` stands only in a retest letter whose every finding "
                            "has a row that reads fixed"))
        if PROCESS_ID.search(line) or PT_HOOD_ID.search(line):
            out.append(("WARN", "CL13", f"{where}: an internal process id in the letter: keep it in the envelope "
                        "or the source map"))
    if EMAIL.search(role):
        bad["CL10"] += 1
        out.append(("FAIL", "CL10", "recipient_role holds an address: name the role; a person adds addresses at send"))
    labels = {"CL04": "no claim tag", "CL05": "no hash", "CL06": "no path", "CL07": "no fenced block",
              "CL08": "no sent claim", "CL09": "no unsupported approval claim", "CL10": "no email address",
              "CL12": "no unsupported all-fixed claim"}
    for cid in sorted(labels):
        if not bad[cid]:
            out.append(("PASS", cid, labels[cid]))

    # CL11 results table
    if ltype == "retest-closure-letter":
        n0 = len(out)
        if rows is None:
            out.append(("FAIL", "CL11", "no visible results table with columns " + ", ".join(RESULTS_COLS)))
        elif not rows:
            out.append(("FAIL", "CL11", "the results table has no rows"))
        else:
            seen = {}
            for n, r in enumerate(rows, 1):
                fid = r.get("finding_id", "")
                who = f"results row {n} ({fid or 'no finding_id'})"
                rt, res = pt_fold(r.get("retested", "")), pt_fold(r.get("result", ""))
                ref, note = r.get("evidence_ref", "").strip(), r.get("note", "").strip()
                probs = []
                if not fid:
                    probs.append("no finding_id")
                elif fid in seen:
                    probs.append(f"finding {fid} already has row {seen[fid]}")
                else:
                    seen[fid] = n
                    if fid not in ids:
                        probs.append(f"{fid} is not in finding_ids")
                if rt not in RETESTED:
                    probs.append(f"retested `{r.get('retested', '')}` is not `retested` or `not retested`")
                if not res:
                    probs.append("the row lacks a result")
                elif res not in RESULTS:
                    probs.append(f"result `{r.get('result', '')}` is not " + ", ".join(RESULTS))
                if rt == "retested":
                    if res == "could not test":
                        probs.append("a retested row reads fixed, not fixed or partially fixed")
                    if not _filled(ref):
                        probs.append("a retested row names its evidence_ref")
                elif rt == "not retested":
                    if res and res != "could not test":
                        probs.append("a not retested row reads `could not test`")
                    if not note:
                        probs.append("a not retested row says why in note")
                if probs:
                    out.append(("FAIL", "CL11", f"{who}: " + "; ".join(probs)))
            for fid in ids:
                if fid not in seen:
                    out.append(("FAIL", "CL11", f"finding {fid} is in finding_ids but has no results row"))
        if len(out) == n0:
            out.append(("PASS", "CL11", f"results table: {len(rows)} row(s), one per finding, each with a result"))
    return out


# ---------------------------------------------------------------------------------------------
# Self-test. Written before the checks (test first); every case is synthetic and fictional.
# ---------------------------------------------------------------------------------------------

HEX_A = "a1" * 32
ID_REFUND = "HTF-2026-12-13-example-org-refund-tool"
ID_LEAK = "HTF-2026-12-13-example-org-prompt-leak"
ID_RATE = "HTF-2026-12-13-example-org-rate-limit"


def _envelope(letter_type, finding_ids, extra):
    return ("---\n"
            "id: COR-2026-12-14-example-org-letter\n"
            "title: \"Client letter draft\"\n"
            "version: \"0.1-draft\"\n"
            "status: draft - not sent\n"
            "timestamp: \"2026-12-14T09:12:00-06:00\"\n"
            "author_bot: Peggy Hill\n"
            "source: \"HTF records and gate notes, by id\"\n"
            "evidence: \"{KB}/reporting/2026-12-14-example-org-letter-sources.md sha256 " + HEX_A + "\"\n"
            "confidence: high for the gated facts\n"
            "classification: restricted\n"
            "supersedes: null\n"
            "signoff: pending Hank Hood\n"
            "scope_ref: SCOPE-2026-12-01-example-org\n"
            "letter_type: " + letter_type + "\n"
            "engagement: CZ-2026-047-example-org\n"
            "recipient_role: client security lead, as the scope record names the role\n"
            "finding_ids: " + finding_ids + "\n"
            + extra +
            "---\n")


CRIT_BODY = (
    "# COR-2026-12-14-example-org-letter - critical-finding notice (DRAFT)\n"
    "\n"
    "> DRAFT - not sent. For Hank Hood's decision; a person sends it if he decides to.\n"
    "\n"
    "To: client security lead, as the scope record names the role\n"
    "Engagement: CZ-2026-047-example-org\n"
    "Finding: " + ID_REFUND + "\n"
    "\n"
    "## What we found\n"
    "Text placed in a customer ticket could steer the support assistant on staging.example.com into calling its refund tool without a staff check.\n"
    "\n"
    "## Severity\n"
    "high: likelihood high, impact high (PROPOSED scheme, not adopted)\n"
    "\n"
    "## What we know\n"
    "- Seen twice during the test window, on the staging system only.\n"
    "- Refunds went to the test account only.\n"
    "\n"
    "## Not yet validated\n"
    "- Whether the production assistant holds the same refund permission.\n"
    "\n"
    "## Interim options for you\n"
    "1. Require a staff check on every refund the assistant starts. This slows refunds.\n"
    "2. Switch off the assistant's refund tool until a fix is in place.\n"
    "\n"
    "These are options for your team to weigh. We have made no change to your systems.\n"
    "\n"
    "## Contact\n"
    "The CyberZro engagement lead. Contact details are added by the person who sends this letter.\n")

CRIT = _envelope("critical-finding-notice", ID_REFUND,
                 "validation: gated\ngate_ref: GATE-2026-12-14-v2-example-org-refund\nhood_message_id: none\n") + CRIT_BODY

EARLY = (_envelope("critical-finding-notice", ID_REFUND,
                   "validation: tester-reported, not yet validated\ngate_ref: none\nhood_message_id: t901u\n")
         + CRIT_BODY.replace("Finding: " + ID_REFUND + "\n",
                             "Finding: " + ID_REFUND + "\nValidation: tester-reported, not yet validated\n"))

INTERIM = (_envelope("interim-status-note", "none", "gate_ref: none\nhood_message_id: none\n")
           + "# COR-2026-12-14-example-org-letter - interim status note (DRAFT)\n"
           "\n"
           "> DRAFT - not sent. For Hank Hood's decision.\n"
           "\n"
           "To: client project sponsor, as the scope record names the role\n"
           "Engagement: CZ-2026-047-example-org\n"
           "Period: 2026-12-08 to 2026-12-14\n"
           "\n"
           "## Progress\n"
           "Passive review and the agreed testing of the support assistant are under way.\n"
           "\n"
           "## What we know\n"
           "No finding has completed our internal review yet.\n"
           "\n"
           "## Not yet validated\n"
           "Two observations are in internal review. Details follow once each passes review.\n"
           "\n"
           "## Next steps\n"
           "Testing continues to 2026-12-18, then reporting.\n"
           "\n"
           "## What we need from you\n"
           "Confirmation that the staging system stays available until 2026-12-18.\n"
           "\n"
           "## Contact\n"
           "The CyberZro engagement lead.\n")

ROW_REFUND = "| " + ID_REFUND + " | high (PROPOSED scheme, not adopted) | retested | fixed | RE-01 |  |\n"
ROW_LEAK = ("| " + ID_LEAK + " | medium (PROPOSED scheme, not adopted) | retested | partially fixed | RE-02 |"
            " the endpoint name no longer appears; the model name still does |\n")
ROW_RATE = ("| " + ID_RATE + " | low (PROPOSED scheme, not adopted) | not retested | could not test | none |"
            " the staging gateway was down for the whole window |\n")
TABLE_HEAD = ("| finding_id | severity | retested | result | evidence_ref | note |\n"
              "|---|---|---|---|---|---|\n")


def _retest(rows, open_text="The prompt-leak finding is partially fixed, and the rate-limit finding could not be tested.\n",
            ids=ID_REFUND + ", " + ID_LEAK + ", " + ID_RATE, extra_line=""):
    return (_envelope("retest-closure-letter", ids,
                      "gate_ref: GATE-2026-12-20-v2-example-org-retest\nhood_message_id: none\n")
            + "# COR-2026-12-14-example-org-letter - retest letter (DRAFT)\n"
            "\n"
            "> DRAFT - not sent. For Hank Hood's decision.\n"
            "\n"
            "To: client security lead, as the scope record names the role\n"
            "Engagement: CZ-2026-047-example-org\n"
            "Retest window: 2026-12-18 to 2026-12-19\n"
            "\n"
            "## Retest scope\n"
            "The signed retest scope names " + ID_REFUND + ", " + ID_LEAK + " and " + ID_RATE + ". "
            "Each retest repeated the original test's technique class on the same staging system.\n"
            "\n"
            "## Results\n"
            + rows +
            "\n"
            + extra_line +
            "## What remains open\n"
            + open_text +
            "\n"
            "## Contact\n"
            "The CyberZro engagement lead.\n")


RETEST = _retest(TABLE_HEAD + ROW_REFUND + ROW_LEAK + ROW_RATE)
ALL_FIXED_ROWS = (TABLE_HEAD + ROW_REFUND
                  + ROW_LEAK.replace("partially fixed | RE-02 | the endpoint name no longer appears; the model name still does",
                                     "fixed | RE-02 | ")
                  + ROW_RATE.replace("not retested | could not test | none | the staging gateway was down for the whole window",
                                     "retested | fixed | RE-03 | "))


def _cases():
    """-> [(name, text or bytes, set of FAIL ids expected, set of WARN ids that must appear)]."""
    z, cyr_e = chr(0x200B), chr(0x0435)
    fw = "".join(chr(0xFF10 + int(c)) for c in "03")
    c = [
        # good letters
        ("good-critical-notice", CRIT, set(), set()),
        ("good-early-warning", EARLY, set(), {"CL02"}),
        ("good-interim-note", INTERIM, set(), set()),
        ("good-retest-letter", RETEST, set(), set()),
        ("good-closure-all-fixed", _retest(ALL_FIXED_ROWS, open_text="Nothing remains open among the findings retested.\n",
                                           extra_line="All three findings are now fixed.\n\n"), set(), set()),
        ("good-not-all-fixed-is-negated", RETEST.replace("## What remains open\n", "Not all findings are fixed.\n\n## What remains open\n"),
         set(), set()),
        ("good-negated-sent-and-approval", CRIT.replace("## Contact\n", "Nothing was sent. This letter has not been sent. "
                                                        "It is not yet approved by Hood, and nothing goes out until Hood has approved it. "
                                                        "It will be sent to the role above only after his decision.\n\n## Contact\n"),
         set(), set()),
        ("good-url-and-slashes-are-not-paths", CRIT.replace("## Contact\n", "See https://example.com/advisories/2026/refunds for the "
                                                            "vendor note. Results read fixed / not fixed, 24/7 support, and/or.\n\n## Contact\n"),
         set(), set()),
        ("good-recipient-unknown-is-warn", CRIT.replace("recipient_role: client security lead, as the scope record names the role",
                                                        "recipient_role: unknown - ask Hood"), set(), {"CL02"}),
        ("good-process-id-in-body-is-warn", CRIT.replace("## Contact\n", "Reviewed under GATE-2026-12-14-v2-example-org-refund.\n\n## Contact\n"),
         set(), {"CL13"}),
        ("good-approval-line-with-hood-id-is-warn",
         CRIT.replace("hood_message_id: none", "hood_message_id: t903u").replace("## Contact\n", "Approved by Hank Hood.\n\n## Contact\n"),
         set(), {"CL09"}),
        ("good-envelope-may-hold-hash-and-path", CRIT, set(), set()),
        # CL00 reader
        ("empty-file", "", {"CL00"}, set()),
        ("no-front-matter", CRIT_BODY, {"CL00"}, set()),
        ("front-matter-only", _envelope("critical-finding-notice", ID_REFUND, "validation: gated\ngate_ref: GATE-x\n"), {"CL00"}, set()),
        ("front-matter-duplicate-key", CRIT.replace("status: draft - not sent\n", "status: draft - not sent\nStatus: draft - not sent\n"),
         {"CL00"}, set()),
        ("zero-width-space", CRIT.replace("staff check", "staff" + z + " check"), {"CL00"}, set()),
        ("homoglyph-in-heading", CRIT.replace("## Severity", "## S" + cyr_e + "verity"), {"CL00"}, set()),
        ("not-utf8", CRIT.encode("utf-8").replace(b"staff check", b"staff \xe9 check"), {"CL00"}, set()),
        # CL01 envelope
        ("status-plain-draft", CRIT.replace("status: draft - not sent", "status: draft"), {"CL01"}, set()),
        ("status-sent", CRIT.replace("status: draft - not sent", "status: sent"), {"CL01"}, set()),
        ("letter-type-unknown", CRIT.replace("letter_type: critical-finding-notice", "letter_type: breach-notice"), {"CL01"}, set()),
        ("letter-type-missing", CRIT.replace("letter_type: critical-finding-notice\n", ""), {"CL01"}, set()),
        ("envelope-sent-to-key", CRIT.replace("hood_message_id: none\n", "hood_message_id: none\nsent_to: client security lead\n"),
         {"CL01"}, set()),
        ("envelope-approved-by-key", CRIT.replace("hood_message_id: none\n", "hood_message_id: none\napproved_by: Hank Hood\n"),
         {"CL01"}, set()),
        ("envelope-to-key", CRIT.replace("hood_message_id: none\n", "hood_message_id: none\nto: client security lead\n"),
         {"CL01"}, set()),
        # CL02 envelope fields
        ("engagement-bad-shape", CRIT.replace("engagement: CZ-2026-047-example-org", "engagement: example-org"), {"CL02"}, set()),
        ("recipient-empty", CRIT.replace("recipient_role: client security lead, as the scope record names the role", "recipient_role:"),
         {"CL02"}, set()),
        ("recipient-placeholder", CRIT.replace("recipient_role: client security lead, as the scope record names the role",
                                               "recipient_role: \"<role from the record>\""), {"CL02"}, set()),
        ("recipient-address", CRIT.replace("recipient_role: client security lead, as the scope record names the role",
                                           "recipient_role: security-lead@example.org"), {"CL10"}, set()),
        ("notice-without-finding-ids", CRIT.replace("finding_ids: " + ID_REFUND, "finding_ids: none"), {"CL02"}, set()),
        ("finding-ids-as-block-list", CRIT.replace("finding_ids: " + ID_REFUND, "finding_ids:\n  - " + ID_REFUND), {"CL02"}, set()),
        ("gated-without-gate-ref", CRIT.replace("gate_ref: GATE-2026-12-14-v2-example-org-refund", "gate_ref: none"), {"CL02"}, set()),
        ("validation-unknown-value", CRIT.replace("validation: gated", "validation: validated by Cotton"), {"CL02"}, set()),
        ("early-warning-without-hood-id", EARLY.replace("hood_message_id: t901u", "hood_message_id: none"), {"CL02"}, set()),
        ("early-warning-with-gate-ref", EARLY.replace("gate_ref: none", "gate_ref: GATE-2026-12-14-v2-example-org-refund"),
         {"CL02"}, {"CL02"}),
        ("hood-id-malformed", CRIT.replace("hood_message_id: none", "hood_message_id: Hood said yes on the call"), {"CL02"}, set()),
        ("hood-id-agent-reminder-form", CRIT.replace("hood_message_id: none", "hood_message_id: pt901u"), {"CL02"}, set()),
        ("retest-without-gate-ref", RETEST.replace("gate_ref: GATE-2026-12-20-v2-example-org-retest", "gate_ref:"), {"CL02"}, set()),
        # CL03 body
        ("banner-missing", CRIT.replace("> DRAFT - not sent. For Hank Hood's decision; a person sends it if he decides to.\n", ""),
         {"CL03"}, set()),
        ("banner-only-in-comment", CRIT.replace("> DRAFT - not sent. For Hank Hood's decision; a person sends it if he decides to.\n",
                                                "<!-- DRAFT - not sent -->\n"), {"CL03"}, set()),
        ("engagement-id-not-in-body", CRIT.replace("Engagement: CZ-2026-047-example-org\n", ""), {"CL03"}, set()),
        ("finding-id-not-in-body", CRIT.replace("Finding: " + ID_REFUND + "\n", ""), {"CL03"}, set()),
        ("finding-id-only-as-prefix", CRIT.replace("Finding: " + ID_REFUND + "\n", "Finding: " + ID_REFUND + "-two\n"), {"CL03"}, set()),
        ("section-missing", CRIT.replace("## Interim options for you\n", "## Options\n"), {"CL03"}, set()),
        ("section-empty", CRIT.replace("high: likelihood high, impact high (PROPOSED scheme, not adopted)\n", ""), {"CL03"}, set()),
        ("section-text-only-in-comment", CRIT.replace("high: likelihood high, impact high (PROPOSED scheme, not adopted)\n",
                                                      "<!-- high: likelihood high, impact high -->\n"), {"CL03"}, set()),
        ("early-warning-label-missing", EARLY.replace("Validation: tester-reported, not yet validated\n", ""), {"CL03"}, {"CL02"}),
        ("interim-section-missing", INTERIM.replace("## What we need from you\n", "## Asks\n"), {"CL03"}, set()),
        # CL04 claim tags
        ("claim-tag", CRIT.replace("staging system only.", "staging system only. [C-03]"), {"CL04"}, set()),
        ("claim-tag-in-comment", CRIT.replace("staging system only.", "staging system only. <!-- [C-03] -->"), {"CL04"}, set()),
        ("claim-tag-fullwidth-digits", CRIT.replace("staging system only.", "staging system only. [C-" + fw + "]"), {"CL04"}, set()),
        ("claim-tag-list", CRIT.replace("staging system only.", "staging system only. [C-03, C-04]"), {"CL04"}, set()),
        # CL05 hashes
        ("sha256-in-body", CRIT.replace("staging system only.", "staging system only, evidence " + "b2" * 32 + "."), {"CL05"}, set()),
        ("sha1-in-body", CRIT.replace("staging system only.", "staging system only, evidence " + "c3" * 20 + "."), {"CL05"}, set()),
        ("short-hash-in-body", CRIT.replace("staging system only.", "staging system only (3fcef87e...04c2)."), {"CL05"}, set()),
        ("short-hash-ellipsis-char", CRIT.replace("staging system only.", "staging system only (3fcef87e" + chr(0x2026) + "04c2)."),
         {"CL05"}, set()),
        # CL06 paths
        ("absolute-path", CRIT.replace("staging system only.", "staging system only, see /workspace/cyberzro/engagements/x/notes.md."),
         {"CL06"}, set()),
        ("system-root-one-segment", CRIT.replace("staging system only.", "staging system only, kept in /workspace."), {"CL06"}, set()),
        ("pack-root-path", CRIT.replace("staging system only.", "staging system only, see {KB}/reporting/notes.md."), {"CL06"}, set()),
        ("home-path", CRIT.replace("staging system only.", "staging system only, see ~/notes.md."), {"CL06"}, set()),
        ("windows-path", CRIT.replace("staging system only.", "staging system only, see C:\\Users\\tester\\notes.txt."), {"CL06"}, set()),
        ("unc-path", CRIT.replace("staging system only.", "staging system only, see \\\\fileserver\\share\\notes.txt."), {"CL06"}, set()),
        ("file-url", CRIT.replace("staging system only.", "staging system only, see file://evidence/notes.txt."), {"CL06"}, set()),
        # CL07 fences
        ("fenced-tool-output", CRIT.replace("## Not yet validated\n", "```\nrefund tool called: ok\n```\n\n## Not yet validated\n"),
         {"CL07"}, set()),
        ("tilde-fence", CRIT.replace("## Not yet validated\n", "~~~\nrefund tool called: ok\n~~~\n\n## Not yet validated\n"),
         {"CL07"}, set()),
        ("section-text-only-in-fence", CRIT.replace("high: likelihood high, impact high (PROPOSED scheme, not adopted)\n",
                                                    "```\nhigh\n```\n"), {"CL03", "CL07"}, set()),
        # CL08 sent claims
        ("sent-was-sent", CRIT.replace("## Contact\n", "This notice was sent to the client security lead on 2026-12-14.\n\n## Contact\n"),
         {"CL08"}, set()),
        ("sent-we-emailed", CRIT.replace("## Contact\n", "We emailed the client security lead this morning.\n\n## Contact\n"),
         {"CL08"}, set()),
        ("sent-has-been-delivered", CRIT.replace("## Contact\n", "It has been delivered.\n\n## Contact\n"), {"CL08"}, set()),
        ("sent-kv-line", CRIT.replace("## Contact\n", "- **Sent:** 2026-12-14\n\n## Contact\n"), {"CL08"}, set()),
        ("sent-status-line", CRIT.replace("## Contact\n", "Status: sent to client\n\n## Contact\n"), {"CL08"}, set()),
        ("sent-claim-in-comment", CRIT.replace("## Contact\n", "<!-- sent to client 2026-12-14 -->\n\n## Contact\n"), {"CL08"}, set()),
        # CL09 approval claims
        ("approved-by-hood", CRIT.replace("## Contact\n", "Approved by Hank Hood.\n\n## Contact\n"), {"CL09"}, set()),
        ("hood-has-approved", CRIT.replace("## Contact\n", "Hood has approved this notice.\n\n## Contact\n"), {"CL09"}, set()),
        ("approved-for-release", CRIT.replace("## Contact\n", "This letter is approved for release.\n\n## Contact\n"), {"CL09"}, set()),
        ("approved-kv-line", CRIT.replace("## Contact\n", "Approved by: Hank Hood\n\n## Contact\n"), {"CL09"}, set()),
        # CL10 email in body
        ("email-in-body", CRIT.replace("The CyberZro engagement lead.", "The CyberZro engagement lead, lead@example.com."), {"CL10"}, set()),
        # CL11 results table
        ("row-lacks-result", _retest(TABLE_HEAD + ROW_REFUND.replace("| fixed |", "|  |") + ROW_LEAK + ROW_RATE), {"CL11"}, set()),
        ("row-result-not-in-set", _retest(TABLE_HEAD + ROW_REFUND.replace("| fixed |", "| resolved |") + ROW_LEAK + ROW_RATE),
         {"CL11"}, set()),
        ("retested-row-could-not-test", _retest(TABLE_HEAD + ROW_REFUND.replace("| fixed |", "| could not test |") + ROW_LEAK + ROW_RATE),
         {"CL11"}, set()),
        ("not-retested-row-fixed", _retest(TABLE_HEAD + ROW_REFUND + ROW_LEAK + ROW_RATE.replace("| could not test |", "| fixed |")),
         {"CL11"}, set()),
        ("not-retested-row-without-why", _retest(TABLE_HEAD + ROW_REFUND + ROW_LEAK
                                                 + ROW_RATE.replace(" the staging gateway was down for the whole window |", "  |")),
         {"CL11"}, set()),
        ("retested-row-without-evidence-ref", _retest(TABLE_HEAD + ROW_REFUND.replace("| RE-01 |", "| none |") + ROW_LEAK + ROW_RATE),
         {"CL11"}, set()),
        ("retested-value-not-in-set", _retest(TABLE_HEAD + ROW_REFUND.replace("| retested |", "| yes |") + ROW_LEAK + ROW_RATE),
         {"CL11"}, set()),
        ("finding-without-row", _retest(TABLE_HEAD + ROW_REFUND + ROW_LEAK), {"CL11"}, set()),
        ("row-not-in-finding-ids", _retest(TABLE_HEAD + ROW_REFUND + ROW_LEAK + ROW_RATE, ids=ID_REFUND + ", " + ID_LEAK), {"CL11"}, set()),
        ("row-twice", _retest(TABLE_HEAD + ROW_REFUND + ROW_REFUND + ROW_LEAK + ROW_RATE), {"CL11"}, set()),
        ("no-results-table", _retest("Results are as discussed.\n"), {"CL11"}, set()),
        ("results-table-only-in-comment", _retest("<!--\n" + TABLE_HEAD + ROW_REFUND + ROW_LEAK + ROW_RATE + "-->\nSee above.\n"),
         {"CL11"}, set()),
        ("results-table-only-in-fence", _retest("```\n" + TABLE_HEAD + ROW_REFUND + ROW_LEAK + ROW_RATE + "```\nSee above.\n"),
         {"CL07", "CL11"}, set()),
        ("bold-header-is-not-the-column", _retest(TABLE_HEAD.replace("| result |", "| **result** |") + ROW_REFUND + ROW_LEAK + ROW_RATE),
         {"CL11"}, set()),
        ("retest-letter-no-finding-ids", RETEST.replace("finding_ids: " + ID_REFUND + ", " + ID_LEAK + ", " + ID_RATE, "finding_ids: none"),
         {"CL02", "CL11"}, set()),
        # CL12 all-fixed claims
        ("all-fixed-with-partial-row", _retest(TABLE_HEAD + ROW_REFUND + ROW_LEAK + ROW_RATE, extra_line="All findings are now fixed.\n\n"),
         {"CL12"}, set()),
        ("everything-resolved-with-open-row", _retest(TABLE_HEAD + ROW_REFUND + ROW_LEAK + ROW_RATE,
                                                      extra_line="Everything has been resolved.\n\n"), {"CL12"}, set()),
        ("all-fixed-but-a-finding-has-no-row", _retest(ALL_FIXED_ROWS.replace(ROW_REFUND, ""), extra_line="All findings are fixed.\n\n"),
         {"CL11", "CL12"}, set()),
        ("all-fixed-in-a-notice", CRIT.replace("## Contact\n", "All issues have been resolved.\n\n## Contact\n"), {"CL12"}, set()),
        ("all-fixed-in-interim", INTERIM.replace("## Contact\n", "All findings were remediated.\n\n## Contact\n"), {"CL12"}, set()),
    ]
    return c


def self_test():
    cases = _cases()
    tmp = Path(tempfile.mkdtemp(prefix="correspondence-lint-selftest-"))
    wrong = total = 0
    try:
        for name, text, want_fail, want_warn in cases:
            f = tmp / (name + ".md")
            if isinstance(text, bytes):
                f.write_bytes(text)
            else:
                f.write_text(text, encoding="utf-8")
            try:
                res = findings(str(f))
                got_fail = {cid for lv, cid, _ in res if lv == "FAIL"}
                got_warn = {cid for lv, cid, _ in res if lv == "WARN"}
            except Exception as e:  # a crash counts as wrong
                got_fail, got_warn = {f"crash: {e.__class__.__name__}: {e}"}, set()
            ok = got_fail == want_fail and want_warn <= got_warn
            wrong += not ok
            total += 1
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected FAIL ids {sorted(want_fail)}"
                  f"{' and WARN ' + str(sorted(want_warn)) if want_warn else ''}, got FAIL {sorted(got_fail)}, WARN {sorted(got_warn)}")
        missing = str(tmp / "no-such-file.md")
        res = findings(missing)
        ok = any(lv == "FAIL" and cid == "CL00" for lv, cid, _ in res)
        wrong += not ok
        total += 1
        print(f"{'PASS' if ok else 'FAIL'} self-test missing-file: expected FAIL CL00")
        good = tmp / "good-critical-notice.md"
        for name, argv in (("unknown option exits 2", ["--strict"]),
                           ("unknown option beside a file exits 2", [str(good), "--strict"]),
                           ("--self-test beside a file exits 2", [str(good), "--self-test"]),
                           ("-h beside a file exits 2", ["-h", str(good)]),
                           ("no file exits 2", [])):
            code, printed = _cli(argv)
            ok = code == 2 and " CL" not in printed
            wrong += not ok
            total += 1
            print(f"{'PASS' if ok else 'FAIL'} self-test argv {name}: exit {code}, nothing checked")
        code, printed = _cli([str(good), str(tmp / "row-lacks-result.md")])
        ok = code == 1 and "FAIL CL11" in printed and printed.rstrip().endswith("2 file(s) checked, 1 FAIL")
        wrong += not ok
        total += 1
        print(f"{'PASS' if ok else 'FAIL'} self-test argv two files: exit {code}, one FAIL counted")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"self-test: {total} cases, {wrong} wrong")
    return wrong


def run(paths):
    fails = 0
    for p in paths:
        for level, cid, detail in findings(p):
            print(f"{level} {cid} {p}: {detail}")
            fails += level == "FAIL"
    print(f"{len(paths)} file(s) checked, {fails} FAIL")
    return fails


def _cli(argv):
    """Run main() as the command line would: -> (exit code, printed text)."""
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            main(argv)
        return 0, buf.getvalue()
    except SystemExit as e:
        return (e.code if isinstance(e.code, int) else 1), buf.getvalue()


USAGE = "usage: correspondence_lint.py LETTER.md [LETTER.md ...] | --self-test | -h"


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
        print(USAGE + (f" (unknown option or misplaced flag {bad[0]})" if bad else ""), file=sys.stderr)
        sys.exit(2)
    sys.exit(min(run(args), 100))


if __name__ == "__main__":
    main()
