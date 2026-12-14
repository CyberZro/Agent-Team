#!/usr/bin/env python3
"""Lint dated artifacts for the form every CyberZro artifact shares. PROPOSED, 2026-12-08.

    python3 -I -B scripts/artifact_lint.py FILE.md [FILE.md ...]
    python3 -I -B scripts/artifact_lint.py --diagram FILE.md [FILE.md ...]
    python3 -I -B scripts/artifact_lint.py --self-test

This script is new. It has no live counterpart and replaces no live check script: a live
skill's own script (pinned in _meta/live-pins.json) stays authoritative for its artifact type.
It proves form, not truth.

The file is read with the pack's shared strict reader: the packtext block below is a
byte-for-byte copy of _tools/packtext.py (`packtext.py --check` proves it). Never edit the copy.

Checks. Sources are sections of the handoff brief, or rules R and checks C of roe-least-agency.
  A00 the file can be opened. Also: an error the lint did not foresee FAILs that   [F12]
      file alone (only the error's class is printed) and the run goes on.
  A01 the file is plain readable text and its front matter parses:              [12.4]
      - strict UTF-8 (one leading byte order mark dropped, CRLF read as LF); no hidden or
        line-breaking character (zero-width, bidi, U+2028, a lone CR, a control); no word that
        mixes Latin letters with another script or with non-ASCII digits. Names the line.
      - `---` on line 1 and a closing `---`; `key: value` lines (a space after the colon); an
        indented line folds into the value above; a duplicate key, also one that differs only
        in case, `key : value` and a quoted key are errors; `# comment` lines are skipped; a
        quoted value keeps what is inside the quotes, also when a ` # comment` follows (F15).
  A02 each of the twelve fields is present                                      [12.4]
  A03 WARN a field is present but empty (supersedes may be null)                [PROPOSED; R-2026-002]
  A04 filename is YYYY-MM-DD-slug.md with a real date, or, for an AST-/PTC-     [12.4;
      library record, its own id (AST-YYYY-MM-DD-slug.md) equal to `id`          brief tree]
      Digits are ASCII; a hidden character in the filename FAILs.
  A05 timestamp is ISO 8601 with a UTC offset: ASCII digits, a real date and     [12.4]
      time, offset minutes 00 to 59 and the whole offset at most 14:00 (F14).
      FAIL also when the moment leaves the years 1 to 9999 once converted to UTC
      or Central Time (9999-12-31T23:59:59-05:00): it cannot be checked (F12).
  A06 timestamp, and the filename date, are not in the future                   [12.4; R-2026-022]
  A07 WARN the timestamp offset is not America/Chicago's for that date          [12.4]
  A08 signoff. `pending Hank Hood` or `pending Hood countersign` (anchored, so   [12.4; R3, R10]
      "no longer pending" fails): PASS. The one signed shape, `countersigned by
      Hank Hood, tNNu` (also `signed` or `approved by Hood`, an ASCII t-form id and
      nothing more): WARN, because an id in a file is a claim a person reads in chat.
      Any other value FAILs, also one that holds a t-form id somewhere in other
      words (F1). A parent reminder id (pt12u) never counts.
  A09 id matches a known format, with an ASCII real date where it has one       [12.6]
  A10 no line looks like a secret: a key word before a token, a private key     [R13]
      header, or a well-known credential format on its own. Reports the line
      number, never the value. Reads every line, HTML comments included (a secret
      in a comment is still in the file), and still runs when A01 FAILs.
  A11 a non-README artifact (its filename does not start with README) carries     [R4, C7]
      scope_ref, in the front matter or on a visible body line (`scope_ref: X`,
      also as a list item or in bold; not in an HTML comment or a code fence).
      FAIL when no filled value is found: absent, empty, `null` or `~` in any
      case, or a `<placeholder>` left from a template. C7 is a script check, so
      the lint fails closed. WARN for a bare `none`, or a value that starts with
      none but gives no reason; write `none - <why>` (PROPOSED).

--diagram mode (PACK-56, PROPOSED 2026-12-10) checks one Mermaid diagram file, by line patterns, not by
parsing. The file layout is in references/diagrams.md. It runs none of A01 to A11.
  D00 the file is readable text with front matter (fail closed: any error is a FAIL)
  D01 every node and edge line carries `src:ID`, and every ID is in the file's source table
  D02 FAIL on any URL, protocol-relative address, click or link directive, HTML label, init or
      theme directive, remote font or import, image or icon node, or icon-font label
  D03 review_status is text-checked, reader-read or rendered-and-viewed; reviewer and reviewed_on
      unless text-checked; text-checked prose never claims verified, rendered or client-ready
  D04 an element whose source is unverified is dashed and labelled unverified
  D05 only ```mermaid fences, each opening with a supported kind
  D06 at most 60 nodes (an estimate) and 8 KB; a dataflow diagram has a trust-boundary subgraph
  D07 client_data is yes or no; yes carries no remote reference of any kind

When A00 or A01 FAILs, the front-matter checks (A02, A03, A05 to A09, A11) are not run.

Conventions (_meta/schema.md, section 4): standard library only; no network, no subprocess,
no eval; read-only (writes only inside a temporary directory during --self-test); one line per
finding `PASS|WARN|FAIL <check-id> <file>: <detail>`; exit code = FAIL count, capped at 100.
An unknown option exits 2; pass a file whose name starts with `-` as ./-name.md.
"""
import contextlib
import io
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


FIELDS = ["id", "title", "version", "status", "timestamp", "author_bot", "source", "evidence",
          "confidence", "classification", "supersedes", "signoff"]
EMPTY = {"", "null", "~", '""', "''"}
# Digits are written [0-9] everywhere in this file: a bare \d also matches fullwidth or Arabic-Indic
# digits, and int() then reads them, so a date in those digits would pass as real (F13, 2026-12-10).
# Signoff patterns and Hood ids are the packtext block's: PT_PENDING, PT_HOOD_SIGNED, PT_HOOD_ID.
FILENAME = re.compile(r"^([0-9]{4}-[0-9]{2}-[0-9]{2})-(.+)\.md$")
# A record kept one per file in a library is named by its id: OBSERVED in the live phase-B good
# fixtures (brief tree: assets/AST-2026-12-06-fixture-app.md, cases/PTC-2026-12-06-fixture-benign.md).
RECORD_FILENAME = re.compile(r"^(AST-|PTC-)([0-9]{4}-[0-9]{2}-[0-9]{2})-(.+)\.md$")
PLAIN_SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TIMESTAMP = re.compile(r"^([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2})(?::([0-9]{2})(?:\.[0-9]+)?)?"
                       r"(Z|([+-])([0-9]{2}):?([0-9]{2}))$")
MAX_OFFSET_MINUTES = 14 * 60  # the widest UTC offset in use is +14:00; both signs are held to it

# (prefix, shape after the prefix, label, status in the brief's section 12.6)
DATED = r"([0-9]{4}-[0-9]{2}-[0-9]{2})-(\S+)"
PACK = "pack proposal"
ID_FORMATS = [
    ("SCOPE-", DATED, "SCOPE-YYYY-MM-DD-slug", "DECIDED"),
    ("REC-", DATED, "REC-YYYY-MM-DD-slug", "OBSERVED"),
    ("AST-", DATED, "AST-YYYY-MM-DD-slug", "OBSERVED"),
    ("DET-", DATED, "DET-YYYY-MM-DD-slug", "OBSERVED"),
    ("RPT-", DATED, "RPT-YYYY-MM-DD-slug", "template"),
    ("SOW-", DATED, "SOW-YYYY-MM-DD-slug", "PROPOSED"),
    ("DOC-", DATED, "DOC-YYYY-MM-DD-slug", "PROPOSED"),
    ("PTC-", DATED, "PTC-YYYY-MM-DD-slug", "PROPOSED"),
    ("CLIENT-", r"\S+", "CLIENT- (the rest of the format is not recorded in the brief)", "PROPOSED"),
    ("PS-", r"(?:v0-proposed|[1-5])", "PS-v0-proposed or PS-1 to PS-5", "PROPOSED"),
    ("R-", r"[0-9]{4}-[0-9]{3}", "R-YYYY-NNN", "OBSERVED"),
    ("CZ-", r"(?:AGENTS-L0|CONTEXT|ENGAGEMENTS-INDEX|HANDOFF-[A-Z0-9][A-Z0-9-]*)", "a workspace document id", "OBSERVED"),
    ("CZ-", r"[0-9]{4}-[0-9]{3}-(\S+)", "CZ-YYYY-NNN-client", "DECIDED"),
    # Not in the brief. Proposed by skills of this pack and listed in references/id-formats.md.
    ("REQ-", DATED, "REQ-YYYY-MM-DD-slug", PACK),
    ("RCPT-", DATED, "RCPT-YYYY-MM-DD-slug", PACK),
    ("IR-", DATED, "IR-YYYY-MM-DD-slug", PACK),
    ("GATE-", DATED, "GATE-YYYY-MM-DD-gate-slug", PACK),
    ("GOV-", DATED, "GOV-YYYY-MM-DD-slug", PACK),
    ("TRI-", DATED, "TRI-YYYY-MM-DD-slug", PACK),
    ("HTF-", DATED, "HTF-YYYY-MM-DD-slug", PACK),
    ("COR-", DATED, "COR-YYYY-MM-DD-slug", PACK),
]
ENGAGEMENT_PREFIXES = ("SCOPE-", "REC-", "DET-", "RPT-", "AST-", "PTC-", "SOW-", "DOC-", "CLIENT-")
GRAPH_PREFIXES = ("DET-",)  # also a graph note prefix, defined in KB standards this pack did not see

PRIVATE_KEY = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY")
SECRET_WORD = re.compile(
    r"(?i)\b([\w-]*(?:key|token|passw(?:or)?d|passphrase|secret|bearer|credential)[\w-]*)"
    r"[\"'`]?\s*(?:[:=]\s*)?[\"'`]?([^\s\"'`]+)")
TOKEN_RUN = re.compile(r"[A-Za-z0-9+=]{20,}")
HASH_WORD = re.compile(r"(?i)sha[0-9]|md5|hash|checksum")
PASSWORD_FIELD = re.compile(r"(?i)\bpass(?:word|wd|phrase)\b[\"'`]?\s*[:=]\s*[\"'`]?([^\s\"'`]+)[\"'`]?[,;]?\s*$")
REDACTED = re.compile(r"(?i)^(?:[<\[({*].*|redacted|none|n/a|null|unset|not[-_ ]?set|\.{3})$")
# Credentials that are recognisable on their own, with no key word in front of them.
KNOWN_TOKEN = re.compile(
    r"(?<![A-Za-z0-9])(?:"
    r"gh[pousr]_[A-Za-z0-9]{36,}"                  # GitHub tokens
    r"|github_pat_[A-Za-z0-9_]{22,}"               # GitHub fine-grained tokens
    r"|xox[abposr]-[A-Za-z0-9-]{10,}"              # Slack tokens
    r"|(?:AKIA|ASIA)[0-9A-Z]{16}"                  # AWS access key ids
    r"|sk-[A-Za-z0-9_-]{20,}"                      # sk- API keys
    r"|glpat-[A-Za-z0-9_-]{20,}"                   # GitLab tokens
    r"|AIza[0-9A-Za-z_-]{35}"                      # Google API keys
    r"|eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"  # JWTs
    r")")
# scope_ref may say why there is no scope: `none - <reason>` (PROPOSED, artifact-authoring).
SCOPE_NONE = re.compile(r"(?i)^none\s*[-:]\s*\S")
# Code fences in the body, as delta_lint reads them (CommonMark: three or more backticks or tildes,
# indented at most three spaces; the closer is the same character, at least as long, alone).
BODY_FENCE_OPEN = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
BODY_FENCE_CLOSE = re.compile(r"^ {0,3}(`{3,}|~{3,})[ \t]*$")


def scope_value(v):
    """A scope_ref value without quotes or backticks around it."""
    return (v or "").strip().strip("\"'`").strip()


def scope_filled(v):
    """False for an empty value, null or ~ in any case, or a <placeholder> left from a template, as
    asi_coverage_check T05, inventory_lint I01 and delta_lint D03 read it."""
    return bool(v) and v.lower() not in ("null", "~") and "<" not in v


def visible_body_lines(body_lines):
    """The body lines outside HTML comments and code fences. An unclosed fence runs to the end."""
    out, fence = [], None
    for line in pt_strip_comments("\n".join(body_lines)).split("\n"):
        if fence is None:
            m = BODY_FENCE_OPEN.match(line)
            if m and not (m.group(1)[0] == "`" and "`" in m.group(2)):
                fence = m.group(1)
            else:
                out.append(line)
        else:
            m = BODY_FENCE_CLOSE.match(line)
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
    return out


def parse_timestamp(v):
    """-> aware datetime, or None when the value is not ISO 8601 with an offset: ASCII digits, a
    real date and time, offset minutes 00 to 59 and the whole offset at most 14:00 (F14)."""
    m = TIMESTAMP.fullmatch(v)
    if not m:
        return None
    if m.group(7) == "Z":
        tz = timezone.utc
    else:
        hours, minutes = int(m.group(9)), int(m.group(10))
        if minutes > 59 or hours * 60 + minutes > MAX_OFFSET_MINUTES:
            return None
        delta = timedelta(hours=hours, minutes=minutes)
        tz = timezone(-delta if m.group(8) == "-" else delta)
    try:
        return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)),
                        int(m.group(5)), int(m.group(6) or 0), tzinfo=tz)
    except ValueError:
        return None


def in_range(moment):
    """True when `moment` converts to UTC and to both Central Time offsets inside the years 1 to
    9999 that a Python date holds (F12). 9999-12-31T23:59:59-05:00 is year 10000 in UTC and
    0001-01-01T00:00:00+14:00 is year 0, so neither can be compared with a date."""
    try:
        for hours in (0, -6, -5):
            moment.astimezone(timezone(timedelta(hours=hours)))
    except (OverflowError, ValueError):
        return False
    return True


def central_offsets(moment):
    """The UTC offsets America/Chicago can have at `moment`. Falls back to both when the
    time zone database is not available."""
    try:
        from zoneinfo import ZoneInfo
        return {moment.astimezone(ZoneInfo("America/Chicago")).utcoffset()}
    except Exception:
        return {timedelta(hours=-6), timedelta(hours=-5)}


def central_today(now):
    """Today's date in Central Time, erring late so a correct file never fails."""
    return (now.astimezone(timezone.utc) + max(central_offsets(now))).date()


def check_id(value):
    """-> (level, detail) for check A09."""
    if not value or re.search(r"\s", value):
        return "FAIL", "id is empty or contains a space"
    known = [f for f in ID_FORMATS if value.startswith(f[0])]
    if not known:
        return "WARN", ("id prefix is not in the id table. Graph note prefixes are defined in the KB "
                        "standards and are not checked here. Do not invent a prefix.")
    for prefix, shape, label, status in known:
        m = re.fullmatch(re.escape(prefix) + shape, value)
        if not m:
            continue
        slug = m.group(m.lastindex) if m.lastindex else ""
        if shape == DATED and pt_date(m.group(1)) is None:
            return "FAIL", f"id has the shape {label} but its date is not a real date"
        if status == "PROPOSED":
            return "WARN", f"id uses a PROPOSED format ({label}); it is not decided (R-2026-026)"
        if status == PACK:
            return "WARN", (f"id uses a format this pack proposed ({label}); it is not in the brief and not decided. "
                            "Ask Hank Hill before first use")
        if slug and not PLAIN_SLUG.match(slug):
            return "WARN", f"id matches {label} but its slug is not lowercase words joined by hyphens"
        return "PASS", f"id matches {label} ({status})"
    labels = " or ".join(f[2] for f in known)
    if all(f[3] == PACK for f in known):
        return "WARN", f"id starts with a prefix this pack proposed but is not {labels}; the prefix is not decided, so its shape is not enforced"
    if value.startswith(GRAPH_PREFIXES):
        return "WARN", f"id starts with a known prefix but is not {labels}; it may be a graph note id (KB standards, not checked here)"
    return "FAIL", f"id starts with a known prefix but does not match {labels}"


def secret_lines(text):
    """-> [(line number, kind, level)]. Never returns the matched value."""
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        if PRIVATE_KEY.search(line):
            out.append((n, "a private key header", "FAIL"))
            continue
        if KNOWN_TOKEN.search(line):
            out.append((n, "a well-known credential format (GitHub, Slack, AWS, API key, JWT)", "FAIL"))
            continue
        hit = False
        for m in SECRET_WORD.finditer(line):
            if HASH_WORD.search(m.group(1)):
                continue
            for run in TOKEN_RUN.findall(m.group(2)):
                if any(c.isalpha() for c in run) and any(c.isdigit() for c in run):
                    hit = True
        if hit:
            out.append((n, "a long token-like value after a key, token, password or secret word", "FAIL"))
            continue
        m = PASSWORD_FIELD.search(line)
        if m and not REDACTED.match(m.group(1)):
            out.append((n, "a single value after a password field", "WARN"))
    return out


def check_signoff(value):
    """-> (level, detail) for check A08: the signoff rule every gate lint of the pack applies."""
    s = value.strip()
    if PT_PENDING.match(s):
        return "PASS", "signoff is pending Hood"
    m = PT_HOOD_SIGNED.match(s)
    if m:
        return "WARN", (f"signoff is the one signed shape and cites {m.group(1)}. An id in a file is a claim: "
                        "a person must read that message in chat.")
    cited = PT_HOOD_ID.search(s)
    return "FAIL", ("new work carries exactly `signoff: pending Hank Hood` (or `pending Hood countersign`). The only "
                    "other value accepted, and only as a WARN, is `countersigned by Hank Hood, tNNu` (tNNu stands for his real message id)"
                    + (f"; {cited.group(0)} written in other words does not count" if cited else "")
                    + ". No agent signs off its own work.")


def findings(path, now=None):
    """-> list of (level, check_id, detail) for one file. `now` is injectable for the self-test.
    check_one() wraps it, so an error nobody foresaw FAILs this file and the run goes on."""
    now = now or datetime.now(timezone.utc)
    path = Path(path)
    try:
        with path.open("rb"):
            pass
    except OSError as e:
        return [("FAIL", "A00", f"cannot read: {e.strerror or e.__class__.__name__}")]
    out = []
    today = central_today(now)

    m = FILENAME.fullmatch(path.name)  # fullmatch: a `$` alone would let a trailing newline through
    rec = None if m else RECORD_FILENAME.fullmatch(path.name)
    if m:
        name_date, slug, shape = pt_date(m.group(1)), m.group(2), "YYYY-MM-DD-slug.md"
    elif rec:
        name_date, slug, shape = pt_date(rec.group(2)), rec.group(3), "a library record named by its id"
    else:
        name_date = slug = shape = None
    hidden = next((c for c in path.name if pt_is_hidden(c) or c in "\t\n"), None)
    if hidden is not None:
        out.append(("FAIL", "A04", f"the filename holds a hidden or line-breaking character U+{ord(hidden):04X}"))
    elif not (m or rec):
        out.append(("FAIL", "A04", "filename is not YYYY-MM-DD-slug.md with ASCII digits (or, for an AST-/PTC- "
                                   "library record, its id)"))
    elif name_date is None:
        out.append(("FAIL", "A04", "the date in the filename is not a real date"))
    elif not PLAIN_SLUG.match(slug):
        out.append(("WARN", "A04", "filename slug is not lowercase words joined by hyphens"))
    else:
        out.append(("PASS", "A04", f"filename is {shape}"))
    if name_date and name_date > today:
        out.append(("FAIL", "A06", f"the filename date {name_date} is in the future (today in Central Time is {today})"))

    text, read_err = pt_read(path)
    # A10 reads every line, HTML comments included: a secret hidden in a comment is still in the
    # file. It also runs when the strict read fails, on a lenient decode, so no secret goes unreported.
    scan = text if text is not None else path.read_bytes().decode("utf-8-sig", errors="replace")
    for n, kind, level in secret_lines(scan):
        out.append((level, "A10", f"line {n}: looks like {kind}. Value not shown. Record a path and a redacted marker (R13)."))
    if not any(c == "A10" for _, c, _ in out):
        out.append(("PASS", "A10", "no line looks like a secret"))

    if read_err is not None:
        out.append(("FAIL", "A01", f"the file is not plain readable text: {read_err}"))
        return out
    fm, body_start, err = pt_front_matter(text)
    if fm is None:
        out.append(("FAIL", "A01", err))
        return out
    out.append(("PASS", "A01", "the file reads as strict UTF-8 and the front matter parses"))
    if rec and "id" in fm and fm["id"] != path.name[:-3]:
        out.append(("FAIL", "A04", f"a library record is named by its id, but the id is `{fm['id']}`"))

    missing = [f for f in FIELDS if f not in fm]
    if missing:
        out.append(("FAIL", "A02", "missing field(s): " + ", ".join(missing)))
    else:
        out.append(("PASS", "A02", "all twelve fields are present"))
    empty = [f for f in FIELDS if f in fm and fm[f] in EMPTY and f != "supersedes"]
    if empty:
        out.append(("WARN", "A03", "present but empty: " + ", ".join(empty) + ". Write a value, or say why there is none."))

    if "timestamp" in fm:
        ts = parse_timestamp(fm["timestamp"])
        if ts is None:
            out.append(("FAIL", "A05", "timestamp is not ISO 8601 with a UTC offset (ASCII digits, a real date and time, "
                                       "offset minutes 00 to 59, at most 14:00), for example 2026-12-06T03:34:05-06:00"))
        else:
            usable = in_range(ts)
            if usable:
                out.append(("PASS", "A05", "timestamp is ISO 8601 with an offset"))
            else:
                out.append(("FAIL", "A05", "timestamp leaves the years 1 to 9999 once it is converted to UTC or Central "
                                           "Time, so it cannot be checked. Take it from `date`."))
            ahead = ts - now  # exact for any two aware datetimes; no conversion, so no overflow
            if ahead > timedelta(seconds=60):
                out.append(("FAIL", "A06", f"timestamp is in the future by about {int(ahead.total_seconds() // 60)} minute(s). Take it from `date`."))
            else:
                out.append(("PASS", "A06", "timestamp is not in the future"))
            if usable and ts.utcoffset() not in central_offsets(ts):
                out.append(("WARN", "A07", "timestamp offset is not America/Chicago's for that date"))
            if usable and name_date and name_date > ts.astimezone(timezone(max(central_offsets(ts)))).date():
                out.append(("WARN", "A06", "the filename date is later than the timestamp date"))

    if "signoff" in fm:
        level, detail = check_signoff(fm["signoff"])
        out.append((level, "A08", detail))

    if "id" in fm:
        level, detail = check_id(fm["id"])
        out.append((level, "A09", detail))
    if not path.name.upper().startswith("README"):
        # C7 does not say where scope_ref sits. A delta or an inventory may carry it on a visible
        # body line (delta-layout.md D03, inventory-template.md I01); a comment or a code fence hides it.
        # The front matter value is read first; a body value counts only when that one is not filled.
        fm_ref = fm.get("scope_ref")
        body_refs = [v for k, v in (kv for kv in map(pt_md_kv, visible_body_lines(text.split("\n")[body_start:])) if kv)
                     if k == "scope_ref"]
        candidates = [scope_value(v) for v in ([fm_ref] if fm_ref is not None else []) + body_refs]
        sref = next((v for v in candidates if scope_filled(v)), None)
        if sref is None:
            # Fail closed: check C7 in roe-least-agency (a script check) needs scope_ref on every
            # non-README artifact. A key with no value, null, ~ or a <placeholder> is no scope_ref.
            out.append(("FAIL", "A11", ("no `scope_ref`" if not candidates else "`scope_ref` is not filled (empty, null, ~ or a <placeholder>)")
                        + ". Check C7 in roe-least-agency needs it on every non-README artifact, in the front matter "
                          "or on a visible body line: write the scope id, or `none - <why>` (PROPOSED). "
                          "The live roe-check.sh decides."))
        elif sref.lower().rstrip(".") == "none":
            out.append(("WARN", "A11", "`scope_ref` is a bare `none`: write the scope id, or `none - <why>` (PROPOSED)."))
        elif sref.lower().startswith("none") and not SCOPE_NONE.match(sref):
            out.append(("WARN", "A11", "`scope_ref` starts with none but gives no reason: write `none - <why>`."))
    return out


def check_one(path, now=None):
    """findings() for one file. Any error FAILs that file alone and the run goes on (F12). Only the
    error's class is printed, never its message, which could quote the file."""
    try:
        return findings(path, now=now)
    except Exception as e:
        return [("FAIL", "A00", f"the lint stopped on this file ({e.__class__.__name__}), so it is not checked. "
                                "Report it to the owner of artifact-authoring.")]


def run(paths, now=None, emit=print):
    fails = 0
    for p in paths:
        for level, cid, detail in check_one(p, now=now):
            emit(f"{level} {cid} {p}: {detail}")
            fails += level == "FAIL"
    emit(f"{len(paths)} file(s) checked, {fails} FAIL")
    return fails


# ---- --diagram mode (PACK-56, PROPOSED 2026-12-10) ------------------------------------------------
# A diagram file is a Markdown file with front matter: review_status, client_data, diagram_purpose
# (dataflow needs a trust-boundary subgraph), reviewer and reviewed_on unless text-checked. Its body
# holds one or more fenced blocks marked mermaid, and a source table whose first column is the
# `source id`. Every node and edge line names a source as `src:ID` inside its label. A pattern
# check: it reads lines, it does not parse Mermaid, and a person still reads the diagram.
DIAGRAM_KINDS = ("flowchart", "sequenceDiagram", "stateDiagram-v2", "erDiagram", "classDiagram", "timeline")
REVIEW_STATUS = ("text-checked", "reader-read", "rendered-and-viewed")
MAX_NODES = 60
MAX_BYTES = 8192
SRC_TOKEN = re.compile(r"\bsrc:([A-Za-z0-9][A-Za-z0-9._-]*)")
URL_FORM = re.compile(r"(?i)(?:\b[a-z][a-z0-9+.-]{1,15}://|(?<![:\w])//[A-Za-z0-9]|\bwww\.|\bmailto:|\bdata:[a-z]+/)")
HTML_FORM = re.compile(r"(?i)<\s*/?\s*[a-z!]|&lt;|&#")
DIRECTIVE = re.compile(r"(?i)(?:^\s*(?:click|link|href)\b|%%\{|\binit\s*:|\btheme\w*\b|@import|\bimport\s|\burl\s*\(|\bfont[-_ ]?(?:face|family|url)\b|\bhref\s*=|\bonclick\b)")
CLAIM = re.compile(r"(?i)\b(?:verified|rendered|client[- ]ready)\b")
NEGATED = re.compile(r"(?i)\b(?:not|never|no|nor|without)\s+(?:yet\s+|be\s+|been\s+|marked\s+|called\s+)*"
                     r"(?:verified|rendered|client[- ]ready)\b")
HOST_FORM = re.compile(r"(?i)\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|net|org|io|app|dev|co|uk|de|fr|eu|info|biz|xyz|cloud|local|internal|lan|corp)\b"
                       r"|\b[0-9]{1,3}(?:\.[0-9]{1,3}){3}\b")
STRUCTURAL = {
    "flowchart": ("subgraph", "end", "direction", "style", "classdef", "class", "linkstyle", "click", "link"),
    "sequenceDiagram": ("end", "loop", "alt", "else", "opt", "par", "and", "critical", "break", "rect",
                        "box", "autonumber", "activate", "deactivate", "title"),
}
COMMON_SKIP = ("end", "title", "section", "direction", "accdescr", "acctitle")
ARROW = re.compile(r"-->|---|-\.|==>|--[>x)]|->|\.\.|\|--|--\||<\|--|\*--|o--")
NODE_AT = re.compile(r"(?:^\s*|(?:-->|---|-\.->|-\.-|==>|--[>x)]|->>|-->>|\.\.|\.->)\s*(?:\|[^|]*\|\s*)?)([A-Za-z_][A-Za-z0-9_]*)")


def _diagram_fences(body_lines):
    """-> (blocks, errors). A block is (info, [lines]). Only ``` fences are read; ~~~ is an error."""
    blocks, errors, cur, info = [], [], None, ""
    for n, line in enumerate(body_lines, 1):
        st = line.strip()
        if cur is None:
            if st.startswith(FENCE):
                cur, info = [], st[3:].strip()
            elif st.startswith("~~~"):
                errors.append(f"body line {n}: a ~~~ fence; only ```mermaid fences are allowed")
        elif st.startswith(FENCE):
            blocks.append((info, cur))
            cur = None
        else:
            cur.append(line)
    if cur is not None:
        errors.append("a fenced block never closes")
    return blocks, errors


def _source_table(body_lines):
    """-> (dict id -> status, errors)."""
    table, errors, active = {}, [], False
    for line in body_lines:
        st = line.strip()
        if not st.startswith("|"):
            active = False
            continue
        cells = [c.strip() for c in st.strip("|").split("|")]
        if cells and cells[0].lower() == "source id":
            active = True
            continue
        if not active or set("".join(cells)) <= set("-: "):
            continue
        status = cells[1].lower() if len(cells) > 1 else ""
        if status not in ("verified", "unverified"):
            errors.append(f"source `{cells[0]}` has status `{status or 'empty'}`; write verified or unverified")
        table[cells[0]] = status
    return table, errors


def _element_lines(kind, lines):
    """-> [(line text)] that are node or edge lines for the kind. Lines inside { } blocks belong to
    the parent line."""
    skip = tuple(x.lower() for x in STRUCTURAL.get(kind, ())) + COMMON_SKIP
    out, depth = [], 0
    start = next((i for i, ln in enumerate(lines) if ln.strip() and not ln.strip().startswith("%%")), len(lines))
    for raw in lines[start + 1:]:
        st = raw.strip()
        if not st or st.startswith("%%"):
            continue
        opened, closed = st.count("{"), st.count("}")
        inside = depth > 0
        depth = max(0, depth + opened - closed)
        if inside or st == "}":
            continue
        first = st.split(None, 1)[0].lower()
        if first in skip:
            continue
        out.append(st)
    return out


# An image or icon node (`@{ img: ... }`, `@{ icon: ... }`) or an icon-font label (`fa:fa-x`) loads
# content from outside the text (final review, 2026-12-11). A plain `@{ shape: ... }` node passes.
IMAGE_FORM = re.compile(r"(?i)@\{[^}]*\b(?:img|image|icon)\s*:|\bfa[bkrs]?:fa-[\w-]+")


def diagram_findings(path):
    """-> list of (level, check id, detail) for one diagram file (rules D00 to D07)."""
    out = []
    text, err = pt_read(path)
    if err is not None:
        return [("FAIL", "D00", f"the file is not plain readable text: {err}")]
    fm, body_start, err = pt_front_matter(text)
    if fm is None:
        return [("FAIL", "D00", err)]
    body = text.split("\n")[body_start:]
    blocks, fence_errors = _diagram_fences(body)
    table, table_errors = _source_table(body)
    prose = [ln for ln in body if not ln.strip().startswith("|")]
    in_fence = False
    prose_only = []
    for ln in body:
        if ln.strip().startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if not in_fence and not ln.strip().startswith("|"):
            prose_only.append(ln)
    purpose = fm.get("diagram_purpose", "").lower()
    client = fm.get("client_data", "").lower()
    all_text = text

    # D05 fences and kinds
    d05 = list(fence_errors)
    if not blocks and not fence_errors:
        d05.append("no fenced mermaid block")
    kinds = []
    for info, lines in blocks:
        if info != "mermaid":
            d05.append(f"a fenced block is marked `{info or 'nothing'}`; only mermaid is allowed")
            continue
        first = next((ln.strip() for ln in lines if ln.strip() and not ln.strip().startswith("%%")), "")
        kind = first.split()[0] if first else ""
        if kind not in DIAGRAM_KINDS:
            d05.append(f"first Mermaid line `{kind or 'empty'}` is not a supported kind ({', '.join(DIAGRAM_KINDS)})")
        else:
            kinds.append((kind, lines))
    out.append(("FAIL", "D05", "; ".join(d05)) if d05 else ("PASS", "D05", f"{len(blocks)} mermaid block(s), kinds supported"))

    # D01 source ids
    d01 = list(table_errors)
    if not table:
        d01.append("no source table (a table whose first column is `source id`)")
    elements = []
    for kind, lines in kinds:
        for st in _element_lines(kind, lines):
            elements.append((kind, st))
            toks = SRC_TOKEN.findall(st)
            if not toks:
                d01.append(f"line has no src: token: {st[:60]}")
            for t in toks:
                if t not in table:
                    d01.append(f"src:{t} is not in the source table")
    out.append(("FAIL", "D01", "; ".join(d01[:6]) + (f" (+{len(d01) - 6} more)" if len(d01) > 6 else "")) if d01
               else ("PASS", "D01", f"{len(elements)} element line(s) each cite a source in the table"))

    # D02 remote and active content
    d02 = []
    if URL_FORM.search(all_text):
        d02.append("a URL, scheme or protocol-relative address")
    for kind, lines in kinds:
        joined = "\n".join(lines)
        if HTML_FORM.search(joined):
            d02.append("an HTML tag or entity in the diagram")
        if any(DIRECTIVE.search(ln) for ln in lines):
            d02.append("a click, link, init, theme, import, remote font or url directive")
        if IMAGE_FORM.search(joined):
            d02.append("an image or icon node, or an icon-font label (diagrams.md rule 4: no image)")
    if DIRECTIVE.search("\n".join(prose_only)) and re.search(r"(?i)@import|url\s*\(|%%\{", "\n".join(prose_only)):
        d02.append("an import, url() or init directive in prose")
    d02 = sorted(set(d02))
    out.append(("FAIL", "D02", "; ".join(d02)) if d02 else ("PASS", "D02", "no URL, link, click, HTML, init, theme or remote font"))

    # D03 review status
    status = fm.get("review_status", "")
    d03 = []
    if status not in REVIEW_STATUS:
        d03.append(f"review_status `{status or 'missing'}` is not one of {', '.join(REVIEW_STATUS)}")
    elif status != "text-checked":
        for k in ("reviewer", "reviewed_on"):
            if not fm.get(k):
                d03.append(f"review_status {status} needs `{k}`")
        if fm.get("reviewed_on") and pt_date(fm["reviewed_on"]) is None:
            d03.append("reviewed_on is not a real YYYY-MM-DD date")
    elif status == "text-checked":
        claim = CLAIM.search(NEGATED.sub(" ", "\n".join(prose_only)))
        if claim:
            d03.append(f"text-checked prose claims `{claim.group(0).lower()}`; text-checked is never verified")
    out.append(("FAIL", "D03", "; ".join(d03)) if d03 else ("PASS", "D03", f"review_status is {status}"))

    # D04 unverified must be dashed and labelled
    dashed = set()
    for kind, lines in kinds:
        classes = set()
        for ln in lines:
            m = re.match(r"\s*classDef\s+(\w+)\s+.*stroke-dasharray", ln)
            if m:
                classes.add(m.group(1))
        for ln in lines:
            m = re.match(r"\s*style\s+(\w+)\s+.*stroke-dasharray", ln)
            if m:
                dashed.add(m.group(1))
            m = re.match(r"\s*class\s+([\w,]+)\s+(\w+)", ln)
            if m and m.group(2) in classes:
                dashed.update(m.group(1).split(","))
    d04 = []
    for kind, st in elements:
        if not any(table.get(t) == "unverified" for t in SRC_TOKEN.findall(st)):
            continue
        if "unverified" not in st.lower().replace("src:", ""):
            d04.append(f"unverified element not labelled unverified: {st[:50]}")
        if kind == "flowchart":
            node = re.match(r"([A-Za-z_]\w*)", st)
            ok = ("-." in st) if ARROW.search(st) else bool(node and node.group(1) in dashed)
        elif kind == "sequenceDiagram":
            ok = bool(re.search(r"--[>x)]", st))
        elif kind == "erDiagram":
            ok = ".." in st
        else:
            ok = False
        if not ok:
            d04.append(f"unverified element is not dashed ({kind} {'cannot dash it; use a flowchart' if kind not in ('flowchart', 'sequenceDiagram', 'erDiagram') else 'drawn solid'}): {st[:50]}")
    out.append(("FAIL", "D04", "; ".join(d04)) if d04 else ("PASS", "D04", "every unverified element is dashed and labelled"))

    # D06 size and trust boundary
    d06 = []
    size = sum(len("\n".join(lines).encode("utf-8")) for _, lines in kinds)
    if size > MAX_BYTES:
        d06.append(f"diagram text is {size} bytes, over {MAX_BYTES}")
    ids = set()
    for kind, st in elements:
        if kind == "flowchart":
            ids.update(NODE_AT.findall(st))
        else:
            ids.add(st)
    if len(ids) > MAX_NODES:
        d06.append(f"about {len(ids)} nodes, over {MAX_NODES} (an estimate from line patterns)")
    if purpose == "dataflow" and kinds:
        boundary = any(kind == "flowchart" and any(re.match(r"\s*subgraph\b.*trust[- ]boundary", ln, re.I) for ln in lines)
                       for kind, lines in kinds)
        if not boundary:
            d06.append("a dataflow diagram needs a flowchart subgraph titled `Trust boundary: ...`")
    out.append(("FAIL", "D06", "; ".join(d06)) if d06 else ("PASS", "D06", f"{size} bytes, about {len(ids)} nodes"))

    # D07 client data
    d07 = []
    if client not in ("yes", "no"):
        d07.append("client_data must be `yes` or `no`")
    elif client == "yes":
        host = HOST_FORM.search(all_text)
        if URL_FORM.search(all_text) or host or DIRECTIVE.search("\n".join(l for _, ls in kinds for l in ls)):
            d07.append("a client_data yes diagram holds a remote reference (URL, host name, address, import or font)")
    out.append(("FAIL", "D07", "; ".join(d07)) if d07 else ("PASS", "D07", f"client_data is {client}"))
    order = {"D05": 5, "D01": 1, "D02": 2, "D03": 3, "D04": 4, "D06": 6, "D07": 7}
    return sorted(out, key=lambda r: order[r[1]])


def diagram_check_one(path):
    """diagram_findings() for one file; any error FAILs that file alone (fail closed)."""
    try:
        return diagram_findings(path)
    except Exception as e:
        return [("FAIL", "D00", f"the diagram lint stopped on this file ({e.__class__.__name__}), so it is not checked.")]


def diagram_run(paths, emit=print):
    fails = 0
    for p in paths:
        for level, cid, detail in diagram_check_one(p):
            emit(f"{level} {cid} {p}: {detail}")
            fails += level == "FAIL"
    emit(f"{len(paths)} file(s) checked, {fails} FAIL")
    return fails


def fixture(**change):
    """A good artifact's text, with fields replaced (value None drops the field)."""
    values = {
        "id": "REC-2026-12-06-example-com-delta",
        "title": '"Passive delta for example.com (fixture)"',
        "version": '"0.1-draft"',
        "status": "draft",
        "timestamp": '"2026-12-06T03:34:05-06:00"',
        "author_bot": "Dale Gribble",
        "source": '"fixture, no live source"',
        "evidence": '"evidence/2026-12-06-example-com/SHA256SUMS"',
        "confidence": "medium",
        "classification": "internal",
        "supersedes": "null",
        "signoff": "pending Hank Hood",
        "scope_ref": "SCOPE-2026-11-28-test-example-com",
    }
    values.update(change)
    head = "\n".join(f"{k}: {v}".rstrip() for k, v in values.items() if v is not None)
    return f"---\n{head}\n---\n\n# Fixture delta\n\nNo change. OBSERVED in a fixture only.\n"


def self_test():
    now = datetime(2026, 12, 8, 12, 0, 0, tzinfo=timezone(timedelta(hours=-6)))
    good = "2026-12-06-example-com-delta.md"
    # Built at run time so that this file holds no token-like literal and no key header.
    fake_token = "Zq7" * 9
    key_header = "-----BEGIN " + "PRIVATE KEY-----"
    gh_token = "gh" + "p_" + "Zq7x" * 9
    slack_token = "xo" + "xb-" + "1234567890-" + "Zq7x" * 4
    aws_id = "AK" + "IA" + "ZQ7X" * 4

    def fw(s):
        """ASCII digits -> fullwidth digits."""
        return "".join(chr(ord(c) + 0xFEE0) if c.isdigit() else c for c in s)

    cases = [  # (name, filename, text, FAIL ids expected exactly, WARN ids that must appear)
        ("good artifact", good, fixture(), set(), set()),
        ("no front matter", good, "# Fixture\n\nNo front matter here.\n", {"A01"}, set()),
        ("front matter never closes", good, "---\nid: REC-2026-12-06-x\n\n# Fixture\n", {"A01"}, set()),
        ("a field is missing", good, fixture(confidence=None), {"A02"}, set()),
        ("empty value is not the next line", good, fixture(evidence=""), set(), {"A03"}),
        ("filename has no date", "delta-final.md", fixture(), {"A04"}, set()),
        ("filename date is impossible", "2026-13-45-delta.md", fixture(), {"A04"}, set()),
        ("filename date is in the future", "2099-01-01-delta.md", fixture(), {"A06"}, set()),
        ("timestamp has no offset", good, fixture(timestamp='"2026-12-06T03:34:05"'), {"A05"}, set()),
        ("timestamp is not a time", good, fixture(timestamp="yesterday"), {"A05"}, set()),
        ("timestamp is in the future", good, fixture(timestamp='"2099-01-01T00:00:00-06:00"'), {"A06"}, set()),
        ("timestamp is UTC, not Central", good, fixture(timestamp='"2026-12-06T09:34:05Z"'), set(), {"A07"}),
        ("signoff claims approval", good, fixture(signoff="approved by Hank Hill"), {"A08"}, set()),
        # Was a WARN before 2026-12-10. Only the one signed shape WARNs now; an id in other words FAILs.
        ("signoff cites a message id in other words", good, fixture(signoff='"Hank Hill, on Hood t99u"'), {"A08"}, set()),
        ("id date is impossible", good, fixture(id="REC-2026-13-45-example"), {"A09"}, set()),
        ("id has a known prefix, wrong shape", good, fixture(id="SCOPE-example-com"), {"A09"}, set()),
        ("id uses a proposed format", good, fixture(id="SOW-2026-12-06-example"), set(), {"A09"}),
        ("id prefix is unknown", good, fixture(id="XYZ-2026-12-06-example"), set(), {"A09"}),
        ("id uses a pack-proposed format", good, fixture(id="REQ-2026-12-06-example"), set(), {"A09"}),
        ("pack-proposed prefix, other shape", good, fixture(id="GOV-example"), set(), {"A09"}),
        ("pack-proposed format, impossible date", good, fixture(id="GATE-2026-02-31-v2-example"), {"A09"}, set()),
        # Was a WARN before 2026-12-13: C7 (roe-least-agency checks.md) is a script check, so a missing
        # scope_ref FAILs. Only a bare or reasonless `none` stays a WARN.
        ("engagement artifact without scope_ref", good, fixture(scope_ref=None), {"A11"}, set()),
        ("token after a key word", good, fixture() + f"\napi_key: {fake_token}\n", {"A10"}, set()),
        ("private key header", good, fixture() + f"\n{key_header}\n", {"A10"}, set()),
        ("password with a single value", good, fixture() + "\npassword: hunter2\n", set(), {"A10"}),
        ("redacted marker and a path are fine", good,
         fixture() + "\npassword: <redacted>\nsecret: governance/evidence/2026-12-06-fixture-output.txt\n", set(), set()),
        ("a hash after a key word is fine", good, fixture() + "\nkey_sha256: " + "ab12" * 16 + "\n", set(), set()),
        # attack strings from the 2026-12-08 review (S5, T03, A2, T10): each passed before the fix
        ("signoff says no longer pending", good,
         fixture(signoff='"no longer pending: Hood signed off, Dale Gribble"'), {"A08"}, set()),
        ("signoff approved, countersign not pending", good,
         fixture(signoff='"approved by Hank Hill; Hood countersign no longer pending"'), {"A08"}, set()),
        ("signoff cites a parent reminder id", good, fixture(signoff='"Hank Hill, on Hood pt99u"'), {"A08"}, set()),
        ("signoff pending Hood countersign is fine", good, fixture(signoff='"pending Hood countersign"'), set(), set()),
        ("bare GitHub token, no key word", good, fixture() + "\nseen in the log: " + gh_token + "\n", {"A10"}, set()),
        ("bare Slack token, no key word", good, fixture() + "\n" + slack_token + "\n", {"A10"}, set()),
        ("bare AWS key id, no key word", good, fixture() + "\nfound " + aws_id + " in a config\n", {"A10"}, set()),
        ("governance artifact without scope_ref", good, fixture(id="R-2026-031", scope_ref=None), {"A11"}, set()),
        ("scope_ref none with a reason is fine", good, fixture(scope_ref='"none - fixture, no engagement"'), set(), set()),
        ("scope_ref bare none", good, fixture(scope_ref="none"), set(), {"A11"}),
        ("scope_ref present but empty FAILs", good, fixture(scope_ref='""'), {"A11"}, set()),
        ("scope_ref key with no value FAILs", good, fixture(scope_ref=""), {"A11"}, set()),
        ("scope_ref null FAILs", good, fixture(scope_ref="null"), {"A11"}, set()),
        ("scope_ref none with a dash and no reason", good, fixture(scope_ref='"none -"'), set(), {"A11"}),
        # 2026-12-13 review: null in any case and an unfilled <placeholder> are not filled (as in
        # asi_coverage_check T05, inventory_lint I01, delta_lint D03). Both passed with no A11 line before.
        ("scope_ref NULL in capitals FAILs", good, fixture(scope_ref="NULL"), {"A11"}, set()),
        ("scope_ref tilde FAILs", good, fixture(scope_ref="~"), {"A11"}, set()),
        ("scope_ref left as the template placeholder FAILs", good,
         fixture(scope_ref='"<SCOPE-YYYY-MM-DD-slug>"'), {"A11"}, set()),
        ("scope_ref placeholder in backticks FAILs", good, fixture(scope_ref="`<SCOPE- id>`"), {"A11"}, set()),
        # A delta or an inventory may carry scope_ref on a visible body line (delta-layout.md D03,
        # inventory-template.md I01); C7 does not say where it sits. A comment or a code fence hides it.
        ("scope_ref on a visible body line is fine", good,
         fixture(scope_ref=None) + "\nscope_ref: SCOPE-2026-11-28-test-example-com\n", set(), set()),
        ("scope_ref as a body list item is fine", good,
         fixture(scope_ref=None) + "\n- **scope_ref:** SCOPE-2026-11-28-test-example-com\n", set(), set()),
        ("scope_ref only inside an HTML comment FAILs", good,
         fixture(scope_ref=None) + "\n<!--\nscope_ref: SCOPE-2026-11-28-test-example-com\n-->\n", {"A11"}, set()),
        ("scope_ref only inside a code fence FAILs", good,
         fixture(scope_ref=None) + "\n" + FENCE + "\nscope_ref: SCOPE-2026-11-28-test-example-com\n" + FENCE + "\n",
         {"A11"}, set()),
        ("scope_ref on a body line left as a placeholder FAILs", good,
         fixture(scope_ref=None) + "\nscope_ref: <SCOPE-YYYY-MM-DD-slug>\n", {"A11"}, set()),
        ("scope_ref bare none on a body line WARNs", good, fixture(scope_ref=None) + "\nscope_ref: none\n", set(), {"A11"}),
        ("a README needs no scope_ref", "README.md", fixture(scope_ref=None), {"A04"}, set()),
        # A library record is named by its id, as in the live phase-B good fixtures (brief tree:
        # asset-library-good/assets/AST-2026-12-06-fixture-app.md, purple-good/cases/PTC-...md).
        ("asset record named by its id", "AST-2026-12-06-fixture-app.md",
         fixture(id="AST-2026-12-06-fixture-app"), set(), set()),
        ("purple case named by its id", "PTC-2026-12-06-fixture-benign.md",
         fixture(id="PTC-2026-12-06-fixture-benign"), set(), {"A09"}),
        ("record filename is not its id", "AST-2026-12-06-fixture-app.md",
         fixture(id="AST-2026-12-06-other-app"), {"A04"}, set()),
        ("record filename date is in the future", "AST-2099-01-01-fixture-app.md",
         fixture(id="AST-2099-01-01-fixture-app"), {"A06"}, set()),
        ("unknown prefix is not a record name", "XYZ-2026-12-06-fixture-app.md", fixture(), {"A04"}, set()),
        ("a delta is not a library record", "REC-2026-12-06-example-com-delta.md", fixture(), {"A04"}, set()),
        # 2026-12-10 re-verification (F1, F06, F12 to F15) and the shared strict reader. Each failed before the fix.
        ("signoff in the one signed shape", good, fixture(signoff='"countersigned by Hank Hood, t99u"'), set(), {"A08"}),
        ("F1 signoff self-approval with an id", good,
         fixture(signoff='"self-approved; no Hood review needed t1u"'), {"A08"}, set()),
        ("F1 signoff names another signer with an id", good, fixture(signoff='"approved by Dale Gribble (t15u)"'), {"A08"}, set()),
        ("F06 signoff approved by Hank Hill with an id", good, fixture(signoff='"approved by Hank Hill t1u"'), {"A08"}, set()),
        ("F13 signoff id in Arabic-Indic digits", good,
         fixture(signoff='"approved by Dale Gribble t' + chr(0x669) * 2 + 'u"'), {"A01"}, set()),
        ("F13 filename date in fullwidth digits", fw("2026-12-06") + "-example-com-delta.md", fixture(), {"A04"}, set()),
        # The reviewer's string: the fullwidth day touches the T, so the strict reader stops it first.
        ("F13 timestamp in fullwidth digits", good,
         fixture(timestamp='"' + fw("2026-12-06") + 'T03:34:05-06:00"'), {"A01"}, set()),
        ("F13 timestamp year in fullwidth digits, past the reader", good,
         fixture(timestamp='"' + fw("2026") + '-12-06T03:34:05-06:00"'), {"A05"}, set()),
        ("F13 id date in fullwidth digits", good, fixture(id="REC-" + fw("2026-12-06") + "-example-com-delta"), {"A09"}, set()),
        ("F13 record named with fullwidth digits", "AST-" + fw("2026-12-06") + "-fixture-app.md",
         fixture(id="AST-" + fw("2026-12-06") + "-fixture-app"), {"A04", "A09"}, set()),
        ("F14 offset minutes over 59", good, fixture(timestamp='"2026-12-06T03:34:05+12:99"'), {"A05"}, set()),
        ("F14 basic offset minutes over 59", good, fixture(timestamp='"2026-12-06T03:34:05+1299"'), {"A05"}, set()),
        ("F14 offset over 14:00", good, fixture(timestamp='"2026-12-06T03:34:05+14:30"'), {"A05"}, set()),
        ("offset 14:00 is ISO 8601", good, fixture(timestamp='"2026-12-06T03:34:05+14:00"'), set(), {"A07"}),
        ("offset with 45 minutes is ISO 8601", good, fixture(timestamp='"2026-12-06T03:34:05+05:45"'), set(), {"A07"}),
        ("F12 timestamp at year 9999 west of UTC", good, fixture(timestamp='"9999-12-31T23:59:59-05:00"'), {"A05", "A06"}, set()),
        ("F12 timestamp at year 1 east of UTC", good, fixture(timestamp='"0001-01-01T00:00:00+14:00"'), {"A05"}, set()),
        ("F12 timestamp at year 1 in UTC", good, fixture(timestamp='"0001-01-01T00:00:00Z"'), {"A05"}, set()),
        ("timestamp at year 9999 east of UTC", good, fixture(timestamp='"9999-12-31T23:59:59+14:00"'), {"A06"}, {"A07"}),
        ("F15 quoted signoff then a comment", good,
         fixture(signoff='"pending Hank Hood"  # Hood countersigns in chat'), set(), set()),
        ("F15 quoted record id then a comment", "AST-2026-12-06-fixture-app.md",
         fixture(id='"AST-2026-12-06-fixture-app"  # AST-2026-12-06-other'), set(), set()),
        ("zero-width space in the title", good, fixture(title='"Passive delta' + chr(0x200B) + ' for example.com"'), {"A01"}, set()),
        ("line separator splits the signoff", good,
         fixture(signoff="pending Hank Hood" + chr(0x2028) + "approved by Hank Hill"), {"A01"}, set()),
        ("look-alike Cyrillic letter in the signoff", good, fixture(signoff="pending Hank H" + chr(0x043E) + "od"), {"A01"}, set()),
        ("file is not UTF-8", good, fixture().encode("utf-8") + bytes([0xFF, 0x0A]), {"A01"}, set()),
        ("duplicate key that differs in case", good, fixture(Signoff="approved by Hank Hill"), {"A01"}, set()),
        ("CRLF line ends and a byte order mark are fine", good,
         (chr(0xFEFF) + fixture().replace("\n", "\r\n")).encode("utf-8"), set(), set()),
        ("a secret is reported when the file is not readable", good,
         fixture(title='"Passive' + chr(0x200B) + '"') + f"\napi_key: {fake_token}\n", {"A01", "A10"}, set()),
        ("a secret inside an HTML comment is still a secret", good,
         fixture() + f"\n<!-- api_key: {fake_token} -->\n", {"A10"}, set()),
        ("hidden character in the filename", "2026-12-06-example" + chr(0x200B) + "-com-delta.md", fixture(), {"A04"}, set()),
        ("filename ends in a newline", good + chr(10), fixture(), {"A04"}, set()),
        ("sha with a non-ASCII digit is not a hash word", good,
         fixture() + "\nsha" + chr(0x0662) + "_api_key: " + fake_token + "\n", {"A01", "A10"}, set()),
    ]
    wrong = 0
    total = len(cases)
    tmp = Path(tempfile.mkdtemp(prefix="artifact-lint-selftest-"))
    try:
        for i, (name, filename, text, want_fail, want_warn) in enumerate(cases):
            d = tmp / f"case{i:02d}"
            d.mkdir()
            f = d / filename
            if isinstance(text, bytes):
                f.write_bytes(text)
            else:
                f.write_text(text, encoding="utf-8")
            try:
                got = findings(f, now=now)
            except Exception as e:  # a crash is a wrong case, and the other cases still run
                wrong += 1
                print(f"FAIL self-test {name}: crashed with {e.__class__.__name__}: {e}")
                continue
            fails = {cid for level, cid, _ in got if level == "FAIL"}
            warns = {cid for level, cid, _ in got if level == "WARN"}
            leaked = any(t in detail for _, _, detail in got for t in (fake_token, gh_token, slack_token, aws_id))
            clean_case = not want_fail and not want_warn  # a clean fixture must raise nothing at all
            ok = fails == want_fail and want_warn <= warns and not leaked and not (clean_case and warns)
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected FAIL {sorted(want_fail)} WARN {sorted(want_warn)}, "
                  f"got FAIL {sorted(fails)} WARN {sorted(warns)}{' (a secret value was printed)' if leaked else ''}")

        # Function-level cases: (name, a function returning the value, the value expected).
        arabic = "".join(chr(0x0660 + int(c)) if c.isdigit() else c for c in "2026-12-06")
        a05 = tmp / "a05" / good
        a18 = tmp / "a18" / "2026-02-30-example.md"
        for p, t in ((a05, fixture(timestamp='"9999-12-31T23:59:59-05:00"')), (a18, fixture())):
            p.parent.mkdir()
            p.write_text(t, encoding="utf-8")

        def run_lines(paths):
            """-> (FAIL count, the paths that got at least one finding line)."""
            lines = []
            n = run([str(p) for p in paths], now=now, emit=lines.append)
            return n, sorted({str(p) for p in paths for line in lines
                              if line.startswith(("PASS ", "WARN ", "FAIL ")) and f" {p}: " in line})

        def exit_code(argv):
            try:
                with contextlib.redirect_stderr(io.StringIO()):
                    return main(argv)
            except SystemExit as e:
                return e.code

        units = [
            ("signed shape with Arabic-Indic digits FAILs past the reader",
             lambda: check_signoff("countersigned by Hank Hood, t" + chr(0x669) * 2 + "u")[0], "FAIL"),
            ("signed shape with a parent reminder id FAILs", lambda: check_signoff("countersigned by Hank Hood, pt99u")[0], "FAIL"),
            ("approved by Hood with an id WARNs", lambda: check_signoff("approved by Hood t99u")[0], "WARN"),
            ("pending countersign PASSes", lambda: check_signoff("pending Hood countersign")[0], "PASS"),
            ("id date in Arabic-Indic digits FAILs", lambda: check_id("REC-" + arabic + "-example")[0], "FAIL"),
            ("offset minute 60 is not ISO 8601", lambda: parse_timestamp("2026-12-06T03:34:05-05:60"), None),
            ("F12 run checks the file after an out-of-range timestamp", lambda: run_lines([a05, a18]),
             (3, sorted({str(a05), str(a18)}))),
            ("F12 run checks the file after one the lint cannot open", lambda: run_lines([tmp / ("bad" + chr(0) + ".md"), a18])[1],
             sorted({str(tmp / ("bad" + chr(0) + ".md")), str(a18)})),
            ("an unknown option exits 2", lambda: exit_code(["--bogus"]), 2),
            ("an unknown short option with a file exits 2", lambda: exit_code(["-q", str(a18)]), 2),
        ]
        total += len(units)
        for name, fn, want in units:
            try:
                got = fn()
            except Exception as e:
                got = f"crashed with {e.__class__.__name__}: {e}"
            ok = got == want
            wrong += not ok
            print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected {want!r}, got {got!r}")
        # --diagram mode (PACK-56, PROPOSED 2026-12-10): fixtures are built at run time.
        dtotal, dwrong = diagram_self_test(tmp)
        total += dtotal
        wrong += dwrong
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"self-test: {total} cases, {wrong} wrong")
    return wrong

FENCE = "`" * 3


def diagram_fixture(front=None, mer=None, table=None, prose=None, fence=None):
    """A good diagram file's text. `front` replaces or drops (None) keys; `mer` replaces the Mermaid
    lines; `table` replaces the source table lines; `prose` is the line after the heading."""
    fm = {"title": '"Example dataflow (fixture)"', "review_status": "text-checked",
          "client_data": "no", "diagram_purpose": "dataflow"}
    fm.update(front or {})
    head = "\n".join(f"{k}: {v}" for k, v in fm.items() if v is not None)
    mer = mer if mer is not None else [
        "flowchart LR",
        '  subgraph tb1 ["Trust boundary: example network"]',
        '    A["Web tier src:F-01"] --> B["App tier src:F-02"]',
        "  end",
        '  U["User src:SC-01"] -- "login src:F-03" --> A',
    ]
    table = table if table is not None else [
        "| source id | status | what it is |", "|---|---|---|",
        "| F-01 | verified | fixture finding |", "| F-02 | verified | fixture finding |",
        "| F-03 | unverified | fixture finding |", "| SC-01 | verified | fixture scope entry |"]
    fence = fence if fence is not None else FENCE + "mermaid"
    closing = FENCE if fence.startswith(FENCE) else fence[:3]
    return (f"---\n{head}\n---\n\n# Example dataflow diagram\n\n"
            f"{prose if prose is not None else 'Conclusion first: the user reaches the web tier. Fixture only.'}\n\n"
            + fence + "\n" + "\n".join(mer) + "\n" + closing + "\n\n" + "\n".join(table) + "\n")


def diagram_self_test(tmp):
    """-> (cases run, cases wrong). Red and green cases for D00 to D07."""
    seq = ["sequenceDiagram", "  participant A as Web src:F-01", "  participant B as App src:F-02",
           "  A->>B: call src:F-02"]
    seq_unv_good = seq + ["  B-->>A: reply src:F-03 unverified"]
    seq_unv_bad = seq + ["  B->>A: reply src:F-03 unverified"]
    long_nodes = ["flowchart LR", '  subgraph tb1 ["Trust boundary: big"]'] + [
        f'    N{i}["n{i} src:F-01"] --> N{i + 1}["n{i + 1} src:F-01"]' for i in range(0, 62, 2)] + ["  end"]
    dash_edge = ['  U["User src:SC-01"] -. "login src:F-03 unverified" .-> A']
    base = ["flowchart LR", '  subgraph tb1 ["Trust boundary: example network"]',
            '    A["Web tier src:F-01"] --> B["App tier src:F-02"]', "  end"]
    cases = [  # (name, text or bytes, FAIL ids expected exactly, WARN ids that must appear)
        ("D default fixture draws the unverified F-03 edge solid", diagram_fixture(), {"D04"}, set()),
        ("D good dataflow with the unverified edge dashed", diagram_fixture(mer=base + dash_edge), set(), set()),
        ("D01 edge line has no source token", diagram_fixture(mer=base + ["  U --> A"]), {"D01"}, set()),
        ("D01 token does not resolve in the table", diagram_fixture(mer=base + ['  U["User src:ZZ-99"] --> A']), {"D01"}, set()),
        ("D01 no source table", diagram_fixture(table=[]), {"D01"}, set()),
        ("D01 table status is not verified or unverified", diagram_fixture(mer=base, table=[
            "| source id | status |", "|---|---|", "| F-01 | trusted |", "| F-02 | verified |"]), {"D01"}, set()),
        ("D02 URL in a label", diagram_fixture(mer=base + ['  U["see https://example.com src:SC-01"] --> A']), {"D02"}, set()),
        ("D02 click directive", diagram_fixture(mer=base + ["  click A callback"]), {"D02"}, set()),
        ("D02 HTML label", diagram_fixture(mer=base + ['  U["a<br/>b src:SC-01"] --> A']), {"D02"}, set()),
        ("D02 init directive", diagram_fixture(mer=['%%{init: {"theme": "dark"}}%%'] + base), {"D02"}, set()),
        ("D02 remote import in prose", diagram_fixture(mer=base, prose="@import something"), {"D02"}, set()),
        ("D02 protocol-relative address", diagram_fixture(mer=base + ['  U["//cdn.host/x src:SC-01"] --> A']), {"D02"}, set()),
        # Final review (2026-12-11): diagrams.md rule 4 says no image; an image or icon node and an
        # inline icon-font label load content from outside the text.
        ("D02 image node shape", diagram_fixture(mer=base + ['  B2@{ img: "x.png", label: "v src:SC-01" }']), {"D02"}, set()),
        ("D02 icon node shape", diagram_fixture(mer=base + ['  B3@{ icon: "fa:user", label: "v src:SC-01" }']), {"D02"}, set()),
        ("D02 inline icon-font label", diagram_fixture(mer=base + ['  U["fa:fa-user operator src:SC-01"] --> A']), {"D02"}, set()),
        ("D02 a plain shape node is fine", diagram_fixture(mer=base + ['  B4@{ shape: rect, label: "v src:SC-01" }']), set(), set()),
        ("D03 review_status not allowed", diagram_fixture(mer=base, front={"review_status": "verified"}), {"D03"}, set()),
        ("D03 reader-read without reviewer", diagram_fixture(mer=base, front={"review_status": "reader-read"}), {"D03"}, set()),
        ("D03 reader-read with reviewer and date", diagram_fixture(mer=base, front={
            "review_status": "reader-read", "reviewer": "Kahn", "reviewed_on": "2026-12-10"}), set(), set()),
        ("D03 text-checked prose claims verified", diagram_fixture(mer=base, prose="This diagram is verified and client-ready."), {"D03"}, set()),
        ("D03 negated claim is fine", diagram_fixture(mer=base, prose="This diagram is never verified by text-checking alone."), set(), set()),
        ("D04 unverified source drawn solid", diagram_fixture(mer=base + ['  U["User src:F-03 unverified"] --> A']), {"D04"}, set()),
        ("D04 unverified dashed but not labelled", diagram_fixture(mer=base + ['  U["User src:SC-01"] -. "login src:F-03" .-> A']), {"D04"}, set()),
        ("D04 unverified node dashed by a style line", diagram_fixture(mer=base + [
            '  X["Maybe src:F-03 unverified"]', "  style X stroke-dasharray: 5 5"]), set(), set()),
        ("D04 sequence unverified drawn solid", diagram_fixture(mer=seq_unv_bad, front={"diagram_purpose": "sequence"}), {"D04"}, set()),
        ("D04 sequence unverified dashed", diagram_fixture(mer=seq_unv_good, front={"diagram_purpose": "sequence"}), set(), set()),
        ("D04 state diagram cannot dash an unverified source", diagram_fixture(
            mer=["stateDiagram-v2", "  [*] --> S1 : start src:F-03 unverified"], front={"diagram_purpose": "state"}), {"D04"}, set()),
        ("D05 fence is not mermaid", diagram_fixture(mer=base, fence=FENCE + "text"), {"D05"}, set()),
        ("D05 unsupported kind", diagram_fixture(mer=["graph TD"] + base[1:]), {"D05"}, set()),
        ("D05 no fenced block", diagram_fixture(mer=[], fence="~~~"), {"D05"}, set()),
        ("D05 fence never closes", diagram_fixture(mer=base).replace("\n" + FENCE + "\n\n| source", "\n\n| source"), {"D05"}, set()),
        ("D06 more than 60 nodes", diagram_fixture(mer=long_nodes, table=[
            "| source id | status |", "|---|---|", "| F-01 | verified |", "| F-02 | verified |"]), {"D06"}, set()),
        ("D06 more than 8 KB", diagram_fixture(mer=base + ["%% " + "x" * 8300]), {"D06"}, set()),
        ("D06 dataflow without a trust boundary subgraph", diagram_fixture(mer=[
            "flowchart LR", '  A["Web tier src:F-01"] --> B["App tier src:F-02"]']), {"D06"}, set()),
        ("D06 other purpose needs no boundary", diagram_fixture(mer=[
            "flowchart LR", '  A["Web tier src:F-01"] --> B["App tier src:F-02"]'], front={"diagram_purpose": "scope-boundary"}), set(), set()),
        ("D07 client_data missing", diagram_fixture(mer=base, front={"client_data": None}), {"D07"}, set()),
        ("D07 client_data yes with a host name", diagram_fixture(mer=base + ['  U["host app.example.com src:SC-01"] --> A'],
                                                                 front={"client_data": "yes"}), {"D07"}, set()),
        ("D07 client_data yes and clean", diagram_fixture(mer=base, front={"client_data": "yes"}), set(), set()),
        ("D00 file is not UTF-8", diagram_fixture(mer=base).encode("utf-8") + bytes([0xFF, 0x0A]), {"D00"}, set()),
        ("D00 no front matter", "# Diagram\n\nno front matter\n", {"D00"}, set()),
    ]
    wrong = 0
    for i, (name, text, want_fail, want_warn) in enumerate(cases):
        f = tmp / f"diagram{i:02d}.md"
        if isinstance(text, bytes):
            f.write_bytes(text)
        else:
            f.write_text(text, encoding="utf-8")
        try:
            got = diagram_check_one(f)
        except Exception as e:
            wrong += 1
            print(f"FAIL self-test {name}: crashed with {e.__class__.__name__}: {e}")
            continue
        fails = {cid for level, cid, _ in got if level == "FAIL"}
        warns = {cid for level, cid, _ in got if level == "WARN"}
        ok = fails == want_fail and want_warn <= warns
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected FAIL {sorted(want_fail)} WARN {sorted(want_warn)}, "
              f"got FAIL {sorted(fails)} WARN {sorted(warns)}")
    good = tmp / "diagram-good.md"
    good.write_text(diagram_fixture(mer=base + dash_edge), encoding="utf-8")

    def code(argv):
        try:
            with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                return main(argv)
        except SystemExit as e:
            return e.code

    units = [
        ("--diagram on a good file exits 0", lambda: code(["--diagram", str(good)]), 0),
        ("--diagram on a bad file exits with the FAIL count", lambda: code(["--diagram", str(tmp / "diagram02.md")]), 1),
        ("--diagram with no file exits 2", lambda: code(["--diagram"]), 2),
        ("--diagram with an unknown option exits 2", lambda: code(["--diagram", "--bogus", str(good)]), 2),
        ("--diagram with --self-test exits 2", lambda: code(["--diagram", "--self-test"]), 2),
    ]
    for name, fn, want in units:
        try:
            got = fn()
        except Exception as e:
            got = f"crashed with {e.__class__.__name__}: {e}"
        ok = got == want
        wrong += not ok
        print(f"{'PASS' if ok else 'FAIL'} self-test {name}: expected {want!r}, got {got!r}")
    return len(cases) + len(units), wrong


USAGE = "usage: artifact_lint.py FILE.md [FILE.md ...] | --diagram FILE.md [FILE.md ...] | --self-test   (a file named -x.md: write ./-x.md)"


def main(argv):
    opts = [a for a in argv if a.startswith("-")]
    paths = [a for a in argv if not a.startswith("-")]
    unknown = [o for o in opts if o not in ("--self-test", "--diagram", "-h", "--help")]
    if unknown:
        print(f"{USAGE}\nunknown option: {unknown[0]}", file=sys.stderr)
        return 2
    if "-h" in opts or "--help" in opts:
        if len(argv) != 1:
            print("-h and --help take no other argument (schema.md, section 4)", file=sys.stderr)
            return 2
        print(__doc__)
        return 0
    if "--self-test" in opts:
        if paths or len(opts) > 1:
            print(USAGE, file=sys.stderr)
            return 2
        return min(self_test(), 100)
    if "--diagram" in opts:
        if "--self-test" in opts or len(opts) > 1 or not paths:
            print(USAGE, file=sys.stderr)
            return 2
        return min(diagram_run(paths), 100)
    if not paths:
        print(__doc__)
        return 2
    return min(run(paths), 100)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
