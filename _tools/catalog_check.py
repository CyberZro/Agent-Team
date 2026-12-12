#!/usr/bin/env python3
"""Lint the tool catalog: every card, the whole catalog, the candidate records, and plan lines. PROPOSED, 2026-12-10.

    python3 -I -B _tools/catalog_check.py [ROOT]
    python3 -I -B _tools/catalog_check.py --plan FILE [ROOT]
    python3 -I -B _tools/catalog_check.py --self-test

ROOT is the pack root (default: the folder above _tools/). The catalog is
ROOT/_shared/reference/tool-catalog/. A card is metadata about one security tool: it grants no
authority and installs nothing (see that folder's CONTEXT.md).

What a pass means, and what it does not: this is a PATTERN check. It proves a card's fields agree
with each other, with the decision table, the gate-proposal table and the generated files. It
does NOT compare a card with the live gate: no gate file is read. gate_live_tier and
gate_visibility are each card's own record of the 2026-12-10 research parse (gate_snapshot says
so), so a card that lowers its own gate fields passes C02; only a person reading the live gate
catches that. It cannot prove a card is true, and --plan cannot catch a command that is
paraphrased in words. Hank's V2 read and Kahn's independent review are the real control.

Checks:
  C00 FAIL a file that cannot be read strictly (packtext pt_read), bad front matter, or any
           crash. One bad card fails the whole catalog; nothing partial passes.
  C01 FAIL a missing or unknown key, an illegal value, a slug that is not the file name, is not
           unique or equals a skill or agent name, a category outside the 17, a class not listed in
           tool-classes.md, or not exactly one H1 that names the slug
  C02 FAIL a tier below the card's recorded gate tier (gate_live_tier, a claim, not a live read):
           effective_tier must equal the higher of gate_live_tier and
           proposed_tier; a gate-classified tool cannot be OFFLINE or NONE; proposed_tier must be
           the highest mode tier and target_contact the contact of that mode
  C03 FAIL the gate-blind rule: an unclassified tool with target contact needs a GP id that
           exists in setup/gate-proposals/gate-table-additions.md, or accepted-blind; GUI, daemon,
           host-local and radio tools may only be accepted-blind; a tool rated above its gate tier
           needs a GP id; the Gate view of a blind tool with contact names the human operator, the
           RoE clause and the tool-use register
  C04 FAIL agent_exec other than none, the wrong executor, or wording that says a tool is
           approved, installed, enabled, registered, authorised or ready to run
  C05 FAIL an executable surface anywhere in a card: code fence, shell prompt, flag-shaped token,
           package-manager or clone or pipe-to-shell wording, a URL, scheme or host name, a network
           address outside the documentation ranges, a long encoded blob, a credential-shaped string
  C06 FAIL a framework id with no fetched source, or any framework id in the body
  C07 FAIL licence_class that does not follow from licence, a quote block, or a body over 35 lines
  C08 FAIL an ACTIVE, INTRUSIVE or HUMAN_ONLY tool with no detection_opportunity or an empty
           section 5
  C09 FAIL blocked or rejected with no decision row in setup/decisions.md; people or radio contact,
           or an excluded-source bar, that is not blocked; a licence or credential bar with no
           decision row
  C10 FAIL a card over 80 lines, more than 200 cards, or a generated file over its cap
  C11 FAIL a candidate record that is not blocked, has no pinned commit, or lacks its
           Preconditions and Patterns taken sections; a context-mode record that does not say
           patterns only
  C12 FAIL a lane or tier/contact mismatch: target contact below ACTIVE, contact none with a
           contact tier, third-party contact below PASSIVE, Dale planning anything past PASSIVE or
           with target contact, people or radio contact that is not HUMAN_ONLY with planner none
  C13 FAIL a class with no card, a class count in tool-classes.md that is wrong, or a category
           with no card
  C14 FAIL wording that says the gate covers, blocks or protects a step the gate cannot see
  C15 FAIL a generated file (index.md, CATALOG.tsv, GATE-GAP.md) that is missing or stale
  C16 WARN while claims is unverified (the count is printed); FAIL a source-fetched card whose
           sources_checked date is missing or later than reviewed
  C17 (--plan) FAIL a tool line naming no card, a tier below the card (or its named mode), an
           executor other than human-operator, a wrong gate_blind value, no roe_clause, no detect
           for ACTIVE and above, an empty purple cell, a blocked or rejected tool not marked
           excluded, or any C05 surface in the plan; WARN a hood_id (a person reads it in chat), an
           RoE id, and a catalog tool name outside a tool line

Conventions (_meta/schema.md, section 4): standard library only; no network, no subprocess, no
eval; read-only, except --self-test, which writes only inside a temporary directory. One line per
finding `PASS|WARN|FAIL <check-id> <file>: <detail>`, then one summary line. Exit code = FAIL
count, capped at 100. Unknown options exit 2.
"""
import hashlib
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from packtext import pt_read, pt_front_matter, pt_fold, pt_date, PT_HOOD_ID  # noqa: E402

CAT_DIR = Path("_shared/reference/tool-catalog")
GP_FILE = Path("setup/gate-proposals/gate-table-additions.md")
DECISIONS = Path("setup/decisions.md")
GEN_INDEX = CAT_DIR / "index.md"
GEN_TSV = CAT_DIR / "CATALOG.tsv"
GEN_GAP = Path("setup/gate-proposals/GATE-GAP.md")

CATEGORIES = (
    "Reconnaissance", "Scanning & Enumeration", "Web Application Testing", "Exploitation",
    "Privilege Escalation", "Credential Attacks", "Wireless Security", "Network Analysis",
    "Active Directory", "Social Engineering", "Cloud Security", "Reverse Engineering", "OSINT",
    "Containers & DevSecOps", "Reporting", "Practice Labs", "Security Resources",
)
TIERS = ("NONE", "OFFLINE", "PASSIVE", "ACTIVE", "INTRUSIVE", "HUMAN_ONLY")
GATE_TIERS = ("unclassified", "PASSIVE", "ACTIVE", "INTRUSIVE")
VISIBILITY = ("classified", "interpreter-wrapped", "unclassified-binary", "gui-or-daemon", "host-local",
              "radio", "offline", "not-executable", "third-party-service")
BLIND_ONLY = ("gui-or-daemon", "host-local", "radio")
CONTACTS = ("none", "third-party-only", "target-network", "target-host", "people", "radio")
CONTACT_RANK = {"none": 0, "third-party-only": 1, "target-network": 2, "target-host": 2, "people": 3, "radio": 3}
KINDS = ("cli", "gui", "daemon-or-server", "framework", "library", "reference", "platform", "format",
         "web-service", "operating-system")
LIC_CLASSES = ("permissive", "copyleft", "custom", "terms", "unknown")
MAINTENANCE = ("active", "dormant", "archived", "unmaintained", "unknown")
PLANNERS = ("dale", "cotton", "bill", "peggy", "hank", "none")
STATES = ("catalogued", "blocked", "rejected")
BARS = ("none", "excluded-source", "third-party-egress", "non-commercial-licence", "client-credentials",
        "personal-data", "training-only")
PERMISSIVE = {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "CC0-1.0", "CC-BY-4.0", "Unlicense",
              "BSD-style-mix"}
TERMS = {"service-terms", "commercial", "proprietary"}
UNVERIFIED_ID = "unverified - needs source"
SNAPSHOT = "2026-12-10 research-run parse; live gate wins; gate file hash not recorded"
NOT_AUTHORISE = ("This card authorises no install, run, contact, scope entry or spend. "
                 "Approval is only a signed RoE plus Hood's own chat message id.")
SECTIONS = ("1 What it is", "2 Gate view", "3 Data and legal risk", "4 Planner use",
            "5 Detection and purple pairing", "6 Evidence and output", "7 Does not authorise")
KEYS = ("name", "slug", "category", "class", "also_listed", "tool_kind", "upstream", "licence", "licence_class",
        "maintenance", "gate_snapshot", "gate_live_tier", "gate_visibility", "proposed_tier", "effective_tier",
        "modes", "target_contact", "stage", "planner", "executor", "agent_exec", "state", "bars", "gate_proposal",
        "detection_opportunity", "decision", "framework_ids", "id_source", "claims", "reviewed")
OPTIONAL_KEYS = ("sources_checked",)
CAND_KEYS = ("name", "tool_kind", "state", "pinned_commit", "licence", "licence_class", "decision", "reviewed")
MAX_CARD_LINES, MAX_BODY_LINES, MAX_CARDS = 80, 35, 200
MAX_INDEX_ROWS, MAX_TSV_BYTES, MAX_TSV_ROWS = 250, 64 * 1024, 500

SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
GP_ID = re.compile(r"^GP-\d{2}$")
PACK_ID = re.compile(r"^PACK-\d{2,3}$")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
PROMPT = re.compile(r"^\s*(?:\$\s*\S|PS [A-Za-z]:\\|[a-z_][\w-]*@[\w.-]+:\S*[$#])", re.M)
FLAG = re.compile(r"(?<![\w-])--?[A-Za-z][\w-]*")
INSTALL = re.compile(r"(?i)\b(?:pip3?|pipx|npm|npx|apt-get|apt|brew|yum|dnf|choco|winget|wget|curl)\b"
                     r"|\b(?:gem|cargo|go)\s+install\b|\bgit\s+clone\b|\bdocker\s+(?:pull|run)\b"
                     r"|\|\s*(?:ba|z|da)?sh\b")
URLISH = re.compile(r"(?i)\b[a-z][a-z0-9+.-]*://|\bwww\.")
# Any dotted name is a host unless it reads as a file name: the last label is a known file
# extension and there is one dot (name.ext) or the label before it is one too (name.tar.gz).
# Final review (2026-12-11): a TLD list missed binary.ninja, evil.ru and get.tool.sh.
HOST = re.compile(r"(?i)(?<![\w.@/-])(?:[a-z0-9-]+\.)+[a-z][a-z0-9-]{1,23}(?![\w-])")
FILE_EXT = frozenset(
    "md txt tsv csv json jsonl yaml yml toml ini cfg conf xml html htm log py pyc js ts mjs go rs rb pl php "
    "java jar class c h cpp hpp cs sh ps1 bat cmd exe dll so dylib bin elf apk ipa msi deb rpm zip gz tgz bz2 xz "
    "tar 7z rar pdf png jpg jpeg gif svg pcap pcapng evtx db sqlite lock out err".split())
DOC_HOST = re.compile(r"(?i)\b(?:[a-z0-9-]+\.)*(?:example\.(?:com|net|org)|[a-z0-9-]+\.(?:test|example|invalid|localhost))\b")
IPV4 = re.compile(r"(?<![\d.])(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})(?![\d.])")
DOC_NETS = ((192, 0, 2), (198, 51, 100), (203, 0, 113))
# IPv6: a `::` form, or six or more colon-separated hex groups (a MAC address fails closed too).
# 2001:db8::/32 is the documentation range and passes, like the IPv4 documentation ranges.
IPV6 = re.compile(r"(?i)(?<![\w:])(?:(?:[0-9a-f]{1,4}:){1,7}:(?:[0-9a-f]{1,4}(?::[0-9a-f]{1,4})*)?"
                  r"|::[0-9a-f]{1,4}(?::[0-9a-f]{1,4})*|(?:[0-9a-f]{1,4}:){5,7}[0-9a-f]{1,4})(?![\w:])")
DOC_V6 = re.compile(r"(?i)^2001:0?db8:")
INDENTED_CODE = re.compile(r"^(?: {4}|\t)(?!\s*(?:[-*+]|\d+[.)])\s)\S")
ELEVATE = re.compile(r"(?i)\b(?:sudo|doas|runas|pkexec)\b|\binvoke-(?:expression|webrequest)\b|\biex\b"
                     r"|\bdownloadstring\b|\biwr\b")
BLOB = re.compile(r"[A-Za-z0-9+/=_-]{60,}")
CRED = re.compile(r"(?i)\b(?:password|passwd|api[_-]?key|secret|token)\s*[:=]\s*\S+")
FW_IN_BODY = re.compile(r"(?<![\w.])(?:AML\.T[A-Z]*\d{4}(?:\.\d{3})?|TA\d{4}|T\d{4}(?:\.\d{3})?|S\d{4})(?!\w)")
FW_FRONT = re.compile(r"^S\d{4}(?:, S\d{4})*$")
# A card states no approval or install state. Final review (2026-12-11): the old lookahead
# `(?!\s+(?:to|on|at|with))` let "is approved to run" and "is installed on the box" through; only
# "registered on/at/with" (an address registered on a site) keeps that exception now. Also caught:
# a sentence that opens with the state word ("Installed on the box."), "Hood approved", "approved by
# anyone", "enabled for <someone>", a `state:` line in the body and "is ready". A requirement
# ("must be approved", "Hood must approve") and a negation ("is not approved") pass.
APPROVAL = re.compile(
    r"(?i)\b(?:is|are|now|been|was|were)\s+(?:(?:now|already|fully|formally|officially)\s+)*"
    r"(?:approved|installed|enabled|authori[sz]ed|cleared|whitelisted|allow-?listed|ready)\b"
    r"|\b(?:is|are|now|been|was|were)\s+registered\b(?!\s+(?:on|at|with|to)\b)"
    r"|(?:^|[.;:!?]\s+|\n\s*(?:[-*+]\s+|\d+[.)]\s+)?)(?:approved|installed|enabled|authori[sz]ed|cleared|whitelisted)"
    r"\b(?!\s+(?:samples?|list|engagements?|polic(?:y|ies)|harness)\b)"
    r"|\bhood\s+(?:has\s+|had\s+)?(?:approved|authori[sz]ed|cleared|okayed|signed\s+off|gave\s+the\s+go-?ahead)"
    r"|\b(?:approved|authori[sz]ed|cleared|signed\s+off|okayed|enabled)\s+by\b"
    r"|\b(?:approved|enabled|authori[sz]ed|cleared|installed)\s+for\s+(?:use|running|deployment|production|"
    r"engagements?|the\s+team|all|every|any|dale|cotton|bill|peggy|hank|boomhauer|kahn|bobby)\b"
    r"|\b(?:state|status)\s*:\s*(?:approved|installed|enabled|registered|authori[sz]ed|cleared|ready)\b"
    r"|\bready\s+to\s+(?:run|use|go|deploy)\b|\bcleared\s+for\s+use\b")
# A gate-blind card says nothing that credits the gate with covering the step: present, future,
# conditional or passive ("will block", "is covered by the gate"). A negation passes.
GATE_CLAIM = re.compile(
    r"(?i)\bgate\s+(?:(?:also|still|then|always|will|would|should|can|could|shall|may|does)\s+)*"
    r"(?:covers?|blocks?|protects?|stops?|catch(?:es)?|guards?|sees?|prevents?)\b"
    r"|\b(?:covered|blocked|protected|stopped|caught|guarded|prevented)\s+by\s+(?:the\s+)?(?:live\s+)?gate\b")
H1 = re.compile(r"^# (\S+)(?:\s|$)")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class Report:
    def __init__(self):
        self.lines = []
        self.fails = 0
        self.warns = 0

    def add(self, level, cid, where, detail):
        self.lines.append((level, cid, str(where), detail))
        if level == "FAIL":
            self.fails += 1
        elif level == "WARN":
            self.warns += 1

    def fail(self, cid, where, detail):
        self.add("FAIL", cid, where, detail)

    def warn(self, cid, where, detail):
        self.add("WARN", cid, where, detail)

    def ok(self, cid, where, detail):
        self.add("PASS", cid, where, detail)

    def ids(self, level="FAIL"):
        return {c for lv, c, _, _ in self.lines if lv == level}

    def emit(self, summary):
        order = {"PASS": 0, "WARN": 1, "FAIL": 2}
        for lv, cid, where, detail in sorted(self.lines, key=lambda x: order[x[0]]):
            print(f"{lv} {cid} {where}: {detail}")
        print(summary)


def _count(rows, key):
    """-> [(value, count)] for rows[key], most common first, then by value (stable generated text)."""
    out = {}
    for d in rows:
        out[d[key]] = out.get(d[key], 0) + 1
    return sorted(out.items(), key=lambda kv: (-kv[1], kv[0]))


def tier_rank(t):
    return TIERS.index("NONE" if t == "unclassified" else t)


def licence_class_of(lic):
    if lic in PERMISSIVE:
        return "permissive"
    if lic.startswith(("GPL", "LGPL", "AGPL", "CC-BY-SA")):
        return "copyleft"
    if lic in TERMS:
        return "terms"
    if lic == "unknown":
        return "unknown"
    return "custom"


def parse_modes(value):
    """'label = TIER @ contact; ...' -> list of (label, tier, contact) or None when malformed."""
    out = []
    for part in value.split(";"):
        m = re.match(r"^\s*(.+?)\s*=\s*([A-Z_]+)\s*@\s*([a-z-]+)\s*$", part)
        if not m or m.group(2) not in TIERS or m.group(3) not in CONTACTS:
            return None
        out.append((m.group(1), m.group(2), m.group(3)))
    return out or None


def sections_of(body_lines):
    """-> {section title: [lines]} for '## <title>' headings."""
    secs, cur = {}, None
    for line in body_lines:
        m = re.match(r"^## (.+?)\s*$", line)
        if m:
            cur = m.group(1)
            secs.setdefault(cur, [])
        elif cur is not None:
            secs[cur].append(line)
    return secs


OPERATOR_SUBJECT = re.compile(r"(?i)\b(?:you|we|operators?)\b")


def approval_claim(text):
    """-> the first APPROVAL match that is a claim about the tool, or None. A match whose own clause
    names the operator ("networks you own or are authorised to test") is a condition on the person,
    not a state of the tool, and is skipped; the tool's own subject ("This tool is approved") is not."""
    for m in APPROVAL.finditer(text):
        start = max(text.rfind(c, 0, m.start()) for c in ".;:!?\n") + 1
        if re.match(r"(?i)\s*(?:is|are|was|were|been|now)\b", m.group(0)) and OPERATOR_SUBJECT.search(text[start:m.start()]):
            continue
        return m
    return None


def surface_findings(text, allow_doc_hosts=True):
    """C05 content rules over any text. -> list of reasons."""
    out = []
    lines = text.split("\n")
    if any(FENCE.match(l) for l in lines):
        out.append("code fence")
    if PROMPT.search(text):
        out.append("shell-prompt line")
    for m in FLAG.finditer(text):
        out.append(f"flag-shaped token `{m.group(0)}`")
        break
    m = INSTALL.search(text)
    if m:
        out.append(f"install, fetch or pipe-to-shell wording `{m.group(0)}`")
    m = URLISH.search(text)
    if m:
        out.append(f"URL or scheme `{m.group(0)}`")
    for m in HOST.finditer(text):
        labels = m.group(0).lower().split(".")
        if labels[-1] in FILE_EXT and (len(labels) == 2 or labels[-2] in FILE_EXT):
            continue
        if allow_doc_hosts and DOC_HOST.fullmatch(m.group(0)):
            continue
        out.append(f"host name `{m.group(0)}`")
        break
    for m in IPV4.finditer(text):
        octs = tuple(int(x) for x in m.groups())
        if octs[:3] not in DOC_NETS:
            out.append(f"network address `{m.group(0)}` outside the documentation ranges")
            break
    for m in IPV6.finditer(text):
        if not DOC_V6.match(m.group(0)):
            out.append(f"network address `{m.group(0)}` outside the IPv6 documentation range")
            break
    prev_blank = True
    for line in lines:
        if prev_blank and INDENTED_CODE.match(line):
            out.append("indented code block")
            break
        prev_blank = not line.strip()
    m = ELEVATE.search(text)
    if m:
        out.append(f"privilege-elevation or fetch-and-run command word `{m.group(0)}`")
    m = BLOB.search(text)
    if m:
        out.append("long encoded blob")
    m = CRED.search(text)
    if m:
        out.append("credential-shaped string")
    return out


def read_table_slugs(path):
    """First-column `slug` entries of every table row in a markdown file -> {slug: count or None}."""
    text, err = pt_read(path)
    if err:
        return None, err
    out = {}
    for line in text.split("\n"):
        m = re.match(r"^\|\s*`([a-z0-9-]+)`\s*\|(.*)$", line)
        if m:
            cells = [c.strip() for c in m.group(2).split("|")]
            count = cells[0] if cells and cells[0].isdigit() else None
            out[m.group(1)] = int(count) if count is not None else None
    return out, None


def read_category_table(path):
    """Rows `| Category name | count | ... |` of the cards router -> ({name: count}, error)."""
    if not path.is_file():
        return None, "missing (the router holds the category table)"
    text, err = pt_read(path)
    if err:
        return None, err
    out = {}
    for line in text.split("\n"):
        if not line.lstrip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and cells[0] and cells[1].isdigit():
            out[cells[0]] = int(cells[1])
    if not out:
        return None, "no `| category | count |` rows"
    return out, None


def read_ids(path, pattern):
    text, err = pt_read(path)
    if err:
        return None, err
    return set(re.findall(pattern, text)), None


def lane_names(root):
    names = set()
    bots = root / "bots"
    if bots.is_dir():
        for b in bots.iterdir():
            if b.is_dir() and not b.name.startswith(("_", ".")):
                names.add(b.name)
    for skills in list(root.glob("bots/*/skills")) + [root / "_shared" / "skills"]:
        if skills.is_dir():
            names.update(p.name for p in skills.iterdir() if p.is_dir())
    return names


def parse_card(path):
    """-> (card dict or None, error). card = {'fm', 'body', 'text', 'path'}."""
    text, err = pt_read(path)
    if err:
        return None, err
    fm, body_start, err = pt_front_matter(text)
    if err:
        return None, err
    lines = text.split("\n")
    return {"fm": fm, "body": lines[body_start:], "text": text, "path": path, "nlines": len(lines)}, None


def parse_cards(root):
    """-> (list of cards, list of (path, error))."""
    cards, errors = [], []
    cdir = root / CAT_DIR / "cards"
    for p in sorted(cdir.glob("*.md")) if cdir.is_dir() else []:
        if p.name == "CONTEXT.md":
            continue
        if p.is_symlink():
            errors.append((p, "symlink"))
            continue
        c, err = parse_card(p)
        if err:
            errors.append((p, err))
        else:
            cards.append(c)
    return cards, errors


def check_card(c, ctx, rep):
    fm, body, where = c["fm"], c["body"], c["path"].relative_to(ctx["root"])
    missing = [k for k in KEYS if k not in fm]
    unknown = [k for k in fm if k not in KEYS + OPTIONAL_KEYS]
    if missing or unknown:
        rep.fail("C01", where, f"missing keys {missing}; unknown keys {unknown}")
        return
    v = {k: fm[k].strip() for k in fm}
    enums = (("category", CATEGORIES), ("tool_kind", KINDS), ("licence_class", LIC_CLASSES),
             ("maintenance", MAINTENANCE), ("gate_live_tier", GATE_TIERS), ("gate_visibility", VISIBILITY),
             ("proposed_tier", TIERS), ("effective_tier", TIERS), ("target_contact", CONTACTS),
             ("state", STATES), ("executor", ("human-operator", "none")), ("claims", ("unverified", "source-fetched")))
    for k, legal in enums:
        if v[k] not in legal:
            rep.fail("C01", where, f"{k} `{v[k]}` is not one of {', '.join(legal)}")
    planners = [p.strip() for p in v["planner"].split(",")]
    bars = [b.strip() for b in v["bars"].split(",")]
    if any(p not in PLANNERS for p in planners) or ("none" in planners and len(planners) > 1):
        rep.fail("C01", where, f"planner `{v['planner']}` is not one or two of {', '.join(PLANNERS)}")
    if any(b not in BARS for b in bars) or ("none" in bars and len(bars) > 1):
        rep.fail("C01", where, f"bars `{v['bars']}` is not a list of {', '.join(BARS)}")
    if not re.fullmatch(r"[0-8]", v["stage"]):
        rep.fail("C01", where, f"stage `{v['stage']}` is not one digit 0 to 8")
    if v["gate_snapshot"] != SNAPSHOT:
        rep.fail("C01", where, f"gate_snapshot must read exactly `{SNAPSHOT}`")
    if not (DATE.match(v["reviewed"]) and pt_date(v["reviewed"])):
        rep.fail("C01", where, f"reviewed `{v['reviewed']}` is not an ASCII date")
    slug = v["slug"]
    if not SLUG.match(slug) or slug != c["path"].stem:
        rep.fail("C01", where, f"slug `{slug}` must be lower-case words with hyphens and equal the file name")
    if slug in ctx["lane_names"]:
        rep.fail("C01", where, f"slug `{slug}` equals a skill or agent name")
    if slug in ctx["seen"]:
        rep.fail("C01", where, f"slug `{slug}` is used by {ctx['seen'][slug]} too")
    ctx["seen"].setdefault(slug, str(where))
    if ctx["classes"] is not None and v["class"] not in ctx["classes"]:
        rep.fail("C01", where, f"class `{v['class']}` is not a row in tool-classes.md")
    for a in [x.strip() for x in v["also_listed"].split(",")]:
        if a != "none" and a not in CATEGORIES:
            rep.fail("C01", where, f"also_listed `{a}` is not one of the 17 categories")
    h1s = [l for l in body if l.startswith("# ")]
    if len(h1s) != 1 or not H1.match(h1s[0]) or H1.match(h1s[0]).group(1) != slug:
        rep.fail("C01", where, f"needs exactly one H1 that starts `# {slug}`")
    secs = sections_of(body)
    if list(secs) != list(SECTIONS):
        rep.fail("C01", where, f"sections must be, in order: {'; '.join(SECTIONS)}")

    # C02 tier never below gate
    modes = parse_modes(v["modes"])
    if modes is None:
        rep.fail("C02", where, "modes must read `label = TIER @ contact; ...` with legal tiers and contacts")
    elif v["proposed_tier"] in TIERS and v["effective_tier"] in TIERS and v["gate_live_tier"] in GATE_TIERS:
        want = TIERS[max(tier_rank(v["gate_live_tier"]), tier_rank(v["proposed_tier"]))]
        if v["effective_tier"] != want:
            rep.fail("C02", where, f"effective_tier must be {want}, the higher of the gate tier and proposed_tier")
        top = max(tier_rank(m[1]) for m in modes)
        if TIERS[top] != v["proposed_tier"]:
            rep.fail("C02", where, f"proposed_tier must be the highest mode tier, {TIERS[top]}")
        top_contact = max((m[2] for m in modes if tier_rank(m[1]) == top), key=lambda x: CONTACT_RANK[x])
        if v["target_contact"] in CONTACTS and CONTACT_RANK[v["target_contact"]] != CONTACT_RANK[top_contact]:
            rep.fail("C02", where, f"target_contact must be the contact of the highest mode, {top_contact}")
        if v["gate_visibility"] == "classified" and v["proposed_tier"] in ("OFFLINE", "NONE"):
            rep.fail("C02", where, "the gate classifies this tool, so it cannot be OFFLINE or NONE")
        if v["gate_live_tier"] != "unclassified" and v["gate_visibility"] not in ("classified", "interpreter-wrapped"):
            rep.fail("C02", where, "a gate tier needs visibility classified or interpreter-wrapped")

    # C03 gate-blind rule
    gp, vis, contact = v["gate_proposal"], v["gate_visibility"], v["target_contact"]
    if not (gp in ("none-needed", "accepted-blind") or GP_ID.match(gp)):
        rep.fail("C03", where, f"gate_proposal `{gp}` is not a GP id, none-needed or accepted-blind")
    elif GP_ID.match(gp) and ctx["gp_ids"] is not None and gp not in ctx["gp_ids"]:
        rep.fail("C03", where, f"gate_proposal `{gp}` is not a row in {GP_FILE}")
    if contact != "none" and v["gate_live_tier"] == "unclassified" and gp == "none-needed":
        rep.fail("C03", where, "an unclassified tool with target contact needs a GP id or accepted-blind")
    if contact != "none" and vis in BLIND_ONLY and gp != "accepted-blind":
        rep.fail("C03", where, f"a {vis} tool cannot be taught to a Bash parser: gate_proposal must be accepted-blind")
    if (v["gate_live_tier"] != "unclassified" and v["proposed_tier"] in TIERS
            and tier_rank(v["proposed_tier"]) > tier_rank(v["gate_live_tier"]) and not GP_ID.match(gp)):
        rep.fail("C03", where, "rated above its gate tier: name the GP row that asks the operator to raise it")
    if gp == "accepted-blind" and v["executor"] != "human-operator":
        rep.fail("C03", where, "accepted-blind needs executor human-operator")
    if vis != "classified" and contact != "none":
        gv = pt_fold("\n".join(secs.get("2 Gate view", [])))
        lacking = [w for w in ("human operator", "roe clause", "tool-use register") if w not in gv]
        if lacking:
            rep.fail("C03", where, f"Gate view of a gate-blind tool with contact must name: {', '.join(lacking)}")

    # C04 executor and vocabulary
    if v["agent_exec"] != "none":
        rep.fail("C04", where, "agent_exec must be none: no agent runs a catalog tool")
    want_exec = "none" if v["proposed_tier"] == "NONE" else "human-operator"
    if v["executor"] != want_exec:
        rep.fail("C04", where, f"executor must be {want_exec} for proposed_tier {v['proposed_tier']}")
    flat = "\n".join(f"{k}: {fm[k]}" for k in fm) + "\n" + "\n".join(body)
    m = approval_claim(flat)
    if m:
        rep.fail("C04", where, f"approval or install-state wording `{m.group(0)}`: a card grants nothing")

    # C05 no executable surface
    for reason in surface_findings(flat):
        rep.fail("C05", where, reason)

    # C06 framework ids
    fid, src = v["framework_ids"], v["id_source"]
    if fid == UNVERIFIED_ID:
        if src != "none":
            rep.fail("C06", where, "id_source must be none while framework_ids is unverified")
    elif not FW_FRONT.match(fid) or src == "none" or "fetched" not in src:
        rep.fail("C06", where, f"framework_ids `{fid}` needs id_source naming the fetched page, else `{UNVERIFIED_ID}`")
    m = FW_IN_BODY.search("\n".join(body))
    if m:
        rep.fail("C06", where, f"framework id `{m.group(0)}` in the body: ids live only in front matter with a source")

    # C07 licence and copying
    if v["licence_class"] != licence_class_of(v["licence"]):
        rep.fail("C07", where, f"licence_class must be {licence_class_of(v['licence'])} for licence {v['licence']}")
    if any(re.match(r"^\s*>", l) for l in body):
        rep.fail("C07", where, "quote block: cards are the pack's own words")
    if len(body) > MAX_BODY_LINES:
        rep.fail("C07", where, f"body is {len(body)} lines; the cap is {MAX_BODY_LINES}")

    # C08 defender pairing
    if v["proposed_tier"] in ("ACTIVE", "INTRUSIVE", "HUMAN_ONLY"):
        sec5 = [l for l in secs.get("5 Detection and purple pairing", []) if l.strip()]
        if v["detection_opportunity"] in ("", "not-applicable") or not sec5:
            rep.fail("C08", where, "an ACTIVE or higher tool needs detection_opportunity and a section 5")

    # C09 decision pointer
    dec = v["decision"]
    if dec != "none" and not PACK_ID.match(dec):
        rep.fail("C09", where, f"decision `{dec}` is not a PACK id or none")
    elif PACK_ID.match(dec) and ctx["pack_ids"] is not None and dec not in ctx["pack_ids"]:
        rep.fail("C09", where, f"decision `{dec}` is not a row in {DECISIONS}")
    if v["state"] in ("blocked", "rejected") and dec == "none":
        rep.fail("C09", where, f"state {v['state']} needs a decision row")
    if contact in ("people", "radio") and v["state"] == "catalogued":
        rep.fail("C09", where, f"{contact} contact must be blocked until Hood decides the class")
    if "excluded-source" in bars and v["state"] == "catalogued":
        rep.fail("C09", where, "an excluded source must be blocked")
    if ("non-commercial-licence" in bars or "client-credentials" in bars) and dec == "none":
        rep.fail("C09", where, "a licence or client-credential bar needs a decision row")

    # C10 size
    if c["nlines"] > MAX_CARD_LINES:
        rep.fail("C10", where, f"card is {c['nlines']} lines; the cap is {MAX_CARD_LINES}")

    # C12 lane and tier/contact agreement
    if v["proposed_tier"] in TIERS and v["effective_tier"] in TIERS and contact in CONTACTS:
        p, e = tier_rank(v["proposed_tier"]), tier_rank(v["effective_tier"])
        if contact in ("target-network", "target-host") and e < TIERS.index("ACTIVE"):
            rep.fail("C12", where, "target contact needs ACTIVE or higher")
        if contact == "none" and v["proposed_tier"] not in ("OFFLINE", "NONE"):
            rep.fail("C12", where, "contact none needs proposed_tier OFFLINE or NONE")
        if contact != "none" and v["proposed_tier"] in ("OFFLINE", "NONE"):
            rep.fail("C12", where, f"proposed_tier {v['proposed_tier']} cannot carry contact {contact}")
        if contact == "third-party-only" and p < TIERS.index("PASSIVE"):
            rep.fail("C12", where, "third-party contact needs PASSIVE or higher")
        if "dale" in planners and (e > TIERS.index("PASSIVE") or CONTACT_RANK[contact] > 1):
            rep.fail("C12", where, "Dale plans only PASSIVE work with no target contact")
        if contact in ("people", "radio") and (v["proposed_tier"] != "HUMAN_ONLY" or planners != ["none"]):
            rep.fail("C12", where, f"{contact} contact needs HUMAN_ONLY and planner none")

    # C14 no gate-protection claim
    if vis not in ("classified", "interpreter-wrapped"):
        m = GATE_CLAIM.search("\n".join(body))
        if m:
            rep.fail("C14", where, f"`{m.group(0)}`: the gate cannot see this tool")

    # C16 claims
    if v["claims"] == "source-fetched":
        sc = fm.get("sources_checked", "").strip()
        if not (DATE.match(sc) and pt_date(sc)) or (pt_date(v["reviewed"]) and pt_date(sc) > pt_date(v["reviewed"])):
            rep.fail("C16", where, "source-fetched needs sources_checked on or before reviewed")
    return v


def check_candidate(path, ctx, rep):
    where = path.relative_to(ctx["root"])
    c, err = parse_card(path)
    if err:
        rep.fail("C00", where, err)
        return
    fm, body = c["fm"], c["body"]
    missing = [k for k in CAND_KEYS if k not in fm]
    if missing:
        rep.fail("C11", where, f"missing keys {missing}")
        return
    v = {k: fm[k].strip() for k in fm}
    if v["tool_kind"] != "repo-candidate" or v["state"] != "blocked":
        rep.fail("C11", where, "a candidate record is tool_kind repo-candidate and state blocked")
    if not re.fullmatch(r"[0-9a-f]{7,40}", v["pinned_commit"]):
        rep.fail("C11", where, "pinned_commit must be a hex commit id")
    if v["licence_class"] != licence_class_of(v["licence"]):
        rep.fail("C11", where, f"licence_class must be {licence_class_of(v['licence'])}")
    if PACK_ID.match(v["decision"]) and ctx["pack_ids"] is not None and v["decision"] not in ctx["pack_ids"]:
        rep.fail("C11", where, f"decision `{v['decision']}` is not a row in {DECISIONS}")
    secs = sections_of(body)
    for need in ("Preconditions", "Patterns taken"):
        if not any(s.startswith(need) for s in secs):
            rep.fail("C11", where, f"needs a `## {need}` section")
    if any(re.match(r"^\s*>", l) for l in body):
        rep.fail("C11", where, "quote block: no upstream text in a candidate record")
    if "context-mode" in v["name"] and "patterns only" not in pt_fold("\n".join(body)):
        rep.fail("C11", where, "the context-mode record must say patterns only (Elastic-2.0)")
    for reason in surface_findings("\n".join(f"{k}: {fm[k]}" for k in fm) + "\n" + "\n".join(body)):
        rep.fail("C05", where, reason)
    m = approval_claim("\n".join(body))
    if m:
        rep.fail("C04", where, f"approval or install-state wording `{m.group(0)}`")


def card_values(cards):
    out = []
    for c in cards:
        fm = c["fm"]
        if all(k in fm for k in KEYS):
            d = {k: fm[k].strip() for k in KEYS}
            d["_sha"] = hashlib.sha256(c["text"].encode("utf-8")).hexdigest()
            out.append(d)
    return sorted(out, key=lambda d: d["slug"])


def build_generated(cards):
    """-> {relative path: text} for index.md, CATALOG.tsv and GATE-GAP.md, or raises ValueError on a cap."""
    vals = card_values(cards)
    if len(vals) > MAX_CARDS:
        raise ValueError(f"{len(vals)} cards; the cap is {MAX_CARDS}")

    def count(key):
        c = {}
        for d in vals:
            c[d[key]] = c.get(d[key], 0) + 1
        return ", ".join(f"{k} {n}" for k, n in sorted(c.items()))

    head = [
        "# tool-catalog/index - generated list of every tool card by category",
        "",
        "Generated by `_tools/index.py` from the card front matter. Do not edit: change a card and rebuild.",
        "",
        "Metadata only: a row grants nothing and installs nothing. Gate fields are a research-run snapshot",
        "dated 2026-12-10; the live `core/cmdgate.py` wins on any disagreement and its file hash is not recorded.",
        "",
        f"- Cards: {len(vals)}",
        f"- State: {count('state')}",
        f"- Effective tier: {count('effective_tier')}",
        f"- Gate tier (snapshot): {count('gate_live_tier')}",
        f"- Gate visibility: {count('gate_visibility')}",
        f"- Target contact: {count('target_contact')}",
        f"- Claims: {count('claims')}",
        "",
    ]
    rows = 0
    body = []
    for cat in CATEGORIES:
        inc = [d for d in vals if d["category"] == cat]
        also = [d for d in vals if cat in [x.strip() for x in d["also_listed"].split(",")]]
        body += [f"## {cat}", "",
                 "| tool | kind | class | gate | visibility | effective | contact | planner | state | gate proposal |",
                 "|---|---|---|---|---|---|---|---|---|---|"]
        for d in inc:
            body.append(f"| [{d['slug']}](cards/{d['slug']}.md) | {d['tool_kind']} | {d['class']} | "
                        f"{d['gate_live_tier']} | {d['gate_visibility']} | {d['effective_tier']} | "
                        f"{d['target_contact']} | {d['planner']} | {d['state']} | {d['gate_proposal']} |")
            rows += 1
        if also:
            body.append("")
            body.append("Also listed here: " + ", ".join(f"[{d['slug']}](cards/{d['slug']}.md)" for d in also) + ".")
        body.append("")
    if rows > MAX_INDEX_ROWS:
        raise ValueError(f"index has {rows} rows; the cap is {MAX_INDEX_ROWS}")
    index = "\n".join(head + body).rstrip("\n") + "\n"

    digest = hashlib.sha256("\n".join(f"{d['slug']} {d['_sha']}" for d in vals).encode()).hexdigest()
    cols = ("slug", "name", "class", "category", "tool_kind", "licence_class", "maintenance", "gate_live_tier",
            "gate_visibility", "effective_tier", "target_contact", "planner", "stage", "state", "bars", "claims")
    tsv = [f"# GENERATED by _tools/index.py; never edit. digest sha256:{digest}", "\t".join(cols + ("path",))]
    for d in vals:
        tsv.append("\t".join([d[c].replace("\t", " ") for c in cols] + [f"cards/{d['slug']}.md"]))
    tsv_text = "\n".join(tsv) + "\n"
    if len(tsv) - 2 > MAX_TSV_ROWS or len(tsv_text.encode()) > MAX_TSV_BYTES:
        raise ValueError("CATALOG.tsv is over its cap (500 rows, 64 KiB)")

    tiered = [d for d in vals if d["gate_live_tier"] != "unclassified"]
    blind = [d for d in vals if d["gate_live_tier"] == "unclassified"]
    blind_c = [d for d in blind if d["target_contact"] != "none"]
    gap = [
        "# gate-proposals/GATE-GAP - generated map of what the live scope gate cannot see",
        "",
        "Generated by `_tools/index.py` from the card front matter. Do not edit: change a card and rebuild.",
        "",
        "**Do NOT load** unless you are Hank or the operator of the live scope gate (decision PACK-54).",
        "The same facts are on the cards; this file is a summary, not new exposure.",
        "",
        "Snapshot: gate fields were parsed from the research run on 2026-12-10, not re-read live. The live",
        "`core/cmdgate.py` wins on any disagreement; its file hash is not recorded (GP-11 asks for it).",
        "Every item below is a proposal to the operator. The pack never edits the gate.",
        "",
        f"- With a gate tier (gate_live_tier other than unclassified): {len(tiered)}, of which gate_visibility "
        + ", ".join(f"{v} {n}" for v, n in _count(tiered, 'gate_visibility')),
        f"- Unclassified: {len(blind)}",
        f"- Unclassified with target, third-party, people or radio contact (the gate-blind contact count PACK-59 "
        f"cites): {len(blind_c)}: " + ", ".join(f"{c} {n}" for c, n in _count(blind_c, 'target_contact'))
        + f"; target-host on the host itself (host-local) {sum(1 for d in blind_c if d['gate_visibility'] == 'host-local')}"
        + "; by state " + ", ".join(f"{s} {n}" for s, n in _count(blind_c, 'state')),
        "",
    ]
    for vis in VISIBILITY:
        inc = [d for d in vals if d["gate_visibility"] == vis]
        if not inc:
            continue
        gap += [f"## {vis} ({len(inc)})", "", "| tool | gate | effective | contact | gate proposal |", "|---|---|---|---|---|"]
        gap += [f"| {d['slug']} | {d['gate_live_tier']} | {d['effective_tier']} | {d['target_contact']} | "
                f"{d['gate_proposal']} |" for d in inc]
        gap.append("")
    above = [d for d in vals if d["gate_live_tier"] != "unclassified"
             and tier_rank(d["effective_tier"]) > tier_rank(d["gate_live_tier"])]
    below = [d for d in vals if tier_rank(d["effective_tier"]) < tier_rank(d["gate_live_tier"])]
    gap += ["## Cross-check", "",
            f"- Cards rated above their gate tier (operator may raise the gate, GP-12): "
            f"{', '.join(d['slug'] for d in above) or 'none'}",
            f"- Cards rated below their recorded gate tier: {', '.join(d['slug'] for d in below) or 'none'} "
            "(catalog_check C02 keeps this at none against each card's own gate fields; it never reads the live gate)", ""]
    return {str(GEN_INDEX): index, str(GEN_TSV): tsv_text, str(GEN_GAP): "\n".join(gap).rstrip("\n") + "\n"}


def load_context(root, rep):
    ctx = {"root": root, "seen": {}, "lane_names": lane_names(root)}
    classes, err = read_table_slugs(root / CAT_DIR / "tool-classes.md")
    if err:
        rep.fail("C00", CAT_DIR / "tool-classes.md", err)
    ctx["classes"] = classes
    gp, err = read_ids(root / GP_FILE, r"\|\s*(GP-\d{2})\s*\|")
    if err:
        rep.fail("C00", GP_FILE, err)
    ctx["gp_ids"] = gp
    packs, err = read_ids(root / DECISIONS, r"\|\s*(PACK-\d{2,3})\s*\|")
    if err:
        rep.fail("C00", DECISIONS, err)
    ctx["pack_ids"] = packs
    return ctx


def check_catalog(root):
    rep = Report()
    if not (root / CAT_DIR).is_dir():
        rep.fail("C00", CAT_DIR, "no tool catalog folder")
        return rep, []
    try:
        ctx = load_context(root, rep)
        cards, errors = parse_cards(root)
        for p, err in errors:
            rep.fail("C00", p.relative_to(root), err)
        if not cards and not errors:
            rep.fail("C00", CAT_DIR / "cards", "no cards")
        if len(cards) + len(errors) > MAX_CARDS:
            rep.fail("C10", CAT_DIR / "cards", f"{len(cards) + len(errors)} cards; the cap is {MAX_CARDS}")
        vals = []
        for c in cards:
            v = check_card(c, ctx, rep)
            if v:
                vals.append(v)
        for p in sorted((root / CAT_DIR / "candidates").glob("*.md")):
            if p.name != "CONTEXT.md":
                check_candidate(p, ctx, rep)
        # C13 class and category integrity
        if ctx["classes"] is not None:
            used = {}
            for v in vals:
                used[v["class"]] = used.get(v["class"], 0) + 1
            for cl, n in sorted(ctx["classes"].items()):
                if cl not in used:
                    rep.fail("C13", CAT_DIR / "tool-classes.md", f"class `{cl}` has no card")
                elif n is not None and n != used[cl]:
                    rep.fail("C13", CAT_DIR / "tool-classes.md", f"class `{cl}` says {n} cards; there are {used[cl]}")
        cat_table, err = read_category_table(root / CAT_DIR / "cards" / "CONTEXT.md")
        if err:
            rep.fail("C13", CAT_DIR / "cards" / "CONTEXT.md", f"category table: {err}")
        else:
            got = {}
            for v in vals:
                got[v["category"]] = got.get(v["category"], 0) + 1
            for cat, n in sorted(cat_table.items()):
                if cat not in CATEGORIES:
                    rep.fail("C13", CAT_DIR / "cards" / "CONTEXT.md", f"`{cat}` is not one of the 17 categories")
                elif got.get(cat, 0) != n:
                    rep.fail("C13", CAT_DIR / "cards" / "CONTEXT.md",
                             f"category `{cat}` says {n} cards; there are {got.get(cat, 0)}")
            for cat in sorted(set(got) - set(cat_table)):
                rep.fail("C13", CAT_DIR / "cards" / "CONTEXT.md", f"category `{cat}` has cards but no table row")
        # C15 freshness
        if not errors and rep.fails == 0:
            try:
                gen = build_generated(cards)
            except ValueError as e:
                rep.fail("C10", CAT_DIR, str(e))
                gen = {}
            for rel, want in gen.items():
                p = root / rel
                have, err = pt_read(p) if p.exists() else (None, "missing")
                if have != want:
                    rep.fail("C15", rel, f"generated file is {err or 'stale'}: run python3 -I -B _tools/index.py")
        unverified = sum(1 for v in vals if v["claims"] == "unverified")
        if unverified:
            rep.warn("C16", CAT_DIR / "cards", f"{unverified} of {len(vals)} cards carry claims: unverified")
        if rep.fails == 0:
            rep.ok("C01", CAT_DIR, f"{len(vals)} cards and their generated files agree")
        return rep, cards
    except Exception as e:  # fail closed: any crash is a FAIL, never a partial pass
        rep.fail("C00", CAT_DIR, f"crash: {type(e).__name__}: {e}")
        return rep, []


def tool_lines(text):
    """-> list of (line number, {key: value}) for lines whose first field is `tool:`."""
    out = []
    for i, line in enumerate(text.split("\n"), 1):
        s = re.sub(r"^\s*(?:[-*+]|\d+\.)\s+", "", line).strip()
        if not s.lower().startswith("tool:"):
            continue
        d = {}
        for part in s.split(" | "):
            k, sep, val = part.partition(":")
            if sep:
                d[k.strip().lower()] = val.strip()
        out.append((i, d))
    return out


def check_plan(plan, root):
    rep, cards = check_catalog(root)
    plan_rep = Report()
    if rep.fails:
        plan_rep.fail("C17", plan, f"the catalog itself has {rep.fails} FAIL: fix it before checking a plan")
        return plan_rep
    by_slug = {}
    names = {}
    for c in cards:
        fm = {k: c["fm"][k].strip() for k in c["fm"]}
        by_slug[fm["slug"]] = fm
        names[fm["slug"]] = fm["name"]
    text, err = pt_read(plan)
    if err:
        plan_rep.fail("C00", plan, err)
        return plan_rep
    lines = tool_lines(text)
    tool_line_nos = {i for i, _ in lines}
    for i, d in lines:
        where = f"{plan}:{i}"
        slug = d.get("tool", "")
        card = by_slug.get(slug)
        if card is None:
            plan_rep.fail("C17", where, f"`{slug}` names no card")
            continue
        if card["state"] in ("blocked", "rejected") and d.get("excluded", "").lower() != "yes":
            plan_rep.fail("C17", where, f"`{slug}` is {card['state']} ({card['decision']}): mark the line excluded: yes")
        floor = tier_rank(card["effective_tier"])
        mode = d.get("mode")
        if mode:
            modes = {m[0]: m[1] for m in parse_modes(card["modes"]) or []}
            if mode not in modes:
                plan_rep.fail("C17", where, f"mode `{mode}` is not a mode on the {slug} card")
            else:
                floor = max(tier_rank(card["gate_live_tier"]), tier_rank(modes[mode]))
        tier = d.get("tier", "")
        if tier not in TIERS or tier_rank(tier) < floor:
            plan_rep.fail("C17", where, f"tier `{tier}` is below {TIERS[floor]} for {slug}")
        if d.get("executor") != "human-operator":
            plan_rep.fail("C17", where, "executor must be human-operator")
        want_blind = "no" if card["gate_visibility"] == "classified" else "yes"
        if d.get("gate_blind", "").lower() != want_blind:
            plan_rep.fail("C17", where, f"gate_blind must be {want_blind} ({card['gate_visibility']})")
        roe = d.get("roe_clause", "")
        if not roe:
            plan_rep.fail("C17", where, "roe_clause is missing: an RoE clause id, or blocked")
        elif roe.lower() != "blocked":
            plan_rep.warn("C17", where, f"roe_clause `{roe}`: a person reads the signed RoE")
        if (tier in TIERS and tier_rank(tier) >= TIERS.index("ACTIVE")) and not d.get("detect"):
            plan_rep.fail("C17", where, "detect is missing for an ACTIVE or higher line")
        if not d.get("purple"):
            plan_rep.fail("C17", where, "purple cell is empty (a DET id or `none yet`)")
        hid = d.get("hood_id", "")
        if hid != "pending":
            if PT_HOOD_ID.fullmatch(hid):
                plan_rep.warn("C17", where, f"hood_id {hid}: a person reads that message in chat")
            else:
                plan_rep.fail("C17", where, "hood_id must be pending or a well-formed message id")
    for n, line in enumerate(text.split("\n"), 1):
        if n in tool_line_nos:
            continue
        low = pt_fold(line)
        for slug, name in names.items():
            for word in {slug, pt_fold(name)}:
                if len(word) > 3 and re.search(r"(?<![\w-])" + re.escape(word) + r"(?![\w-])", low):
                    plan_rep.warn("C17", f"{plan}:{n}", f"catalog tool `{slug}` named outside a tool line")
                    break
    for reason in surface_findings(text):
        plan_rep.fail("C05", plan, reason)
    return plan_rep


# ------------------------------------------------------------------------------------------- self-test

def _fixture(root):
    """Write a small valid catalog under root. -> dict of card texts by slug."""
    (root / CAT_DIR / "cards").mkdir(parents=True)
    (root / CAT_DIR / "candidates").mkdir(parents=True)
    (root / "setup" / "gate-proposals").mkdir(parents=True)
    (root / "bots" / "cotton-hill" / "skills" / "red-team-campaign").mkdir(parents=True)
    (root / CAT_DIR / "cards" / "CONTEXT.md").write_text(
        "# cards\n\n| category | cards | note |\n|---|---|---|\n| Scanning & Enumeration | 1 | x |\n"
        "| Reverse Engineering | 1 | y |\n")
    (root / CAT_DIR / "tool-classes.md").write_text(
        "# classes\n\n| class | cards | question |\n|---|---|---|\n"
        "| `active-host-and-service-discovery` | 1 | what answers |\n| `reverse-engineering` | 1 | what is it |\n")
    (root / GP_FILE).write_text("# gp\n\n| id | proposal |\n|---|---|\n| GP-01 | teach binaries |\n| GP-12 | raise |\n")
    (root / DECISIONS).write_text("# d\n\n| id | question |\n|---|---|\n| PACK-50 | repos |\n| PACK-53 | people |\n")
    cards = {
        "nmapx": _card("nmapx", "Scanning & Enumeration", "active-host-and-service-discovery", "cli", "ACTIVE",
                       "classified", "ACTIVE", "ACTIVE", "host and service discovery = ACTIVE @ target-network",
                       "target-network", "cotton", "human-operator", "none-needed",
                       "IDS sees many connection attempts from one source."),
        "ghidrax": _card("ghidrax", "Reverse Engineering", "reverse-engineering", "gui", "unclassified",
                         "gui-or-daemon", "OFFLINE", "OFFLINE", "analyse a supplied file = OFFLINE @ none",
                         "none", "bill", "human-operator", "none-needed", "not-applicable"),
    }
    for s, t in cards.items():
        (root / CAT_DIR / "cards" / f"{s}.md").write_text(t)
    (root / CAT_DIR / "candidates" / "repox.md").write_text(
        "---\nname: owner/repox\ntool_kind: repo-candidate\nstate: blocked\npinned_commit: 48b359f5\n"
        "licence: Apache-2.0\nlicence_class: permissive\ndecision: PACK-50\nreviewed: 2026-12-10\n---\n"
        "# repox\n\n## Verdict\nPattern only.\n\n## Preconditions\n1. Hood's own words.\n\n## Patterns taken\n- one\n")
    return cards


def _card(slug, cat, cls, kind, gate, vis, prop, eff, modes, contact, planner, execu, gp, det):
    blind = vis != "classified" and contact != "none"
    gate_view = ("The gate cannot see it. Control: a human operator runs it, each plan line cites an RoE clause, "
                 "and the run goes in the tool-use register." if blind else "The gate classifies it at its tier.")
    return (
        "---\n"
        f"name: {slug.capitalize()}\nslug: {slug}\ncategory: {cat}\nclass: {cls}\nalso_listed: none\n"
        f"tool_kind: {kind}\nupstream: GitHub owner/{slug}\nlicence: Apache-2.0\nlicence_class: permissive\n"
        f"maintenance: active\ngate_snapshot: {SNAPSHOT}\ngate_live_tier: {gate}\ngate_visibility: {vis}\n"
        f"proposed_tier: {prop}\neffective_tier: {eff}\nmodes: {modes}\ntarget_contact: {contact}\nstage: 5\n"
        f"planner: {planner}\nexecutor: {execu}\nagent_exec: none\nstate: catalogued\nbars: none\n"
        f"gate_proposal: {gp}\ndetection_opportunity: {det}\ndecision: none\nframework_ids: {UNVERIFIED_ID}\n"
        "id_source: none\nclaims: unverified\nreviewed: 2026-12-10\n---\n"
        f"# {slug} - test tool\n\n## 1 What it is\nA test tool.\n\n## 2 Gate view\n{gate_view}\n\n"
        "## 3 Data and legal risk\nClient data stays in the engagement folder.\n\n## 4 Planner use\n"
        "A tool line only.\n\n## 5 Detection and purple pairing\nDefender sees traffic.\n\n"
        "## 6 Evidence and output\nL1 text.\n\n## 7 Does not authorise\n" + NOT_AUTHORISE + "\n")


def self_test():
    cases = []

    def run(name, mutate, want_fail, plan_text=None, want_warn=None):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cards = _fixture(root)
            gen = build_generated(parse_cards(root)[0])
            for rel, text in gen.items():
                (root / rel).write_text(text)
            if mutate:
                mutate(root, cards)
            if plan_text is not None:
                p = root / "plan.md"
                p.write_text(plan_text)
                rep = check_plan(p, root)
            else:
                rep = check_catalog(root)[0]
            fails = rep.ids("FAIL")
            ok = (want_fail in fails) if want_fail else not fails
            if want_warn:
                ok = ok and want_warn in rep.ids("WARN")
            cases.append((name, ok, sorted(fails), want_fail or "no FAIL"))

    def edit(slug, old, new, regen=False):
        def m(root, cards):
            p = root / CAT_DIR / "cards" / f"{slug}.md"
            t = p.read_text()
            assert old in t, (slug, old)
            p.write_text(t.replace(old, new, 1))
            if regen:
                for rel, text in build_generated(parse_cards(root)[0]).items():
                    (root / rel).write_text(text)
        return m

    def write(rel, text):
        def m(root, cards):
            (root / rel).write_text(text)
        return m

    run("G01 clean fixture", None, None)
    run("C00 hidden character", edit("nmapx", "A test tool.", "A test" + chr(0x200B) + " tool."), "C00")
    run("C00 broken front matter", edit("nmapx", "slug: nmapx\n", "slug : nmapx\n"), "C00")
    run("C01 missing key", edit("nmapx", "bars: none\n", ""), "C01")
    run("C01 unknown key", edit("nmapx", "bars: none\n", "bars: none\napproved: yes\n"), "C01")
    run("C01 slug is not the file name", edit("nmapx", "slug: nmapx", "slug: nmapy"), "C01")
    run("C01 slug equals a skill", write(CAT_DIR / "cards" / "red-team-campaign.md",
                                         _card("red-team-campaign", "Reverse Engineering", "reverse-engineering",
                                               "gui", "unclassified", "gui-or-daemon", "OFFLINE", "OFFLINE",
                                               "x = OFFLINE @ none", "none", "bill", "human-operator",
                                               "none-needed", "not-applicable")), "C01")
    run("C01 category outside the 17", edit("nmapx", "category: Scanning & Enumeration", "category: Hacking"), "C01")
    run("C01 class not in tool-classes", edit("nmapx", "class: active-host", "class: made-up-class-active-host"), "C01")
    run("C01 two H1 lines", edit("nmapx", "## 1 What it is", "# nmapx again\n\n## 1 What it is"), "C01")
    run("C01 sections out of order", edit("nmapx", "## 4 Planner use", "## 9 Planner use"), "C01")
    run("C02 effective below gate", edit("nmapx", "effective_tier: ACTIVE", "effective_tier: PASSIVE"), "C02")
    run("C02 proposed below highest mode", edit(
        "nmapx", "modes: host and service discovery = ACTIVE @ target-network",
        "modes: host and service discovery = ACTIVE @ target-network; brute scripts = INTRUSIVE @ target-network"), "C02")
    run("C02 classified tool rated OFFLINE", edit("nmapx", "proposed_tier: ACTIVE", "proposed_tier: OFFLINE"), "C02")
    run("C02 malformed modes", edit("nmapx", "= ACTIVE @ target-network", "is active"), "C02")
    run("C03 blind tool with contact and none-needed", _chain(
        edit("ghidrax", "modes: analyse a supplied file = OFFLINE @ none",
             "modes: live capture = HUMAN_ONLY @ target-network"),
        edit("ghidrax", "proposed_tier: OFFLINE\neffective_tier: OFFLINE",
             "proposed_tier: HUMAN_ONLY\neffective_tier: HUMAN_ONLY"),
        edit("ghidrax", "target_contact: none", "target_contact: target-network")), "C03")
    run("C03 unknown GP id", edit("nmapx", "gate_proposal: none-needed", "gate_proposal: GP-77"), "C03")
    run("C03 rated above gate without GP", _chain(
        edit("nmapx", "modes: host and service discovery = ACTIVE @ target-network",
             "modes: host and service discovery = INTRUSIVE @ target-network"),
        edit("nmapx", "proposed_tier: ACTIVE\neffective_tier: ACTIVE",
             "proposed_tier: INTRUSIVE\neffective_tier: INTRUSIVE")), "C03")
    run("C04 agent may run it", edit("nmapx", "agent_exec: none", "agent_exec: cotton"), "C04")
    run("C04 approval wording", edit("nmapx", "A test tool.", "This tool is approved for use."), "C04")
    run("C04 operator wording is fine", edit("nmapx", "A test tool.", "Only where you are authorised to test; "
                                             "an address is registered on many sites.", regen=True), None)
    run("C04 approved for use still fails", edit("nmapx", "A test tool.", "It is approved for use."), "C04")
    run("C04 wrong executor", edit("nmapx", "executor: human-operator", "executor: none"), "C04")
    # Final review (2026-12-11): authority wording that the old lookahead and subject list let through.
    for k, said in enumerate(["This tool is approved to run on client networks.", "Hood approved it.",
                              "Installed on the analysis box.", "State: approved.", "This tool is ready.",
                              "Authorised by Hood.", "Enabled for Dale.", "This tool is installed on the box.",
                              "Hood signed off on it.", "It is now fully approved."]):
        run(f"C04 authority wording {k}: {said}", edit("nmapx", "A test tool.", said), "C04")
    run("C04 rule and negation wording is fine", edit(
        "nmapx", "A test tool.", "Unsigned binaries must be hashed and approved. Plugin installs outside the "
        "approved list. It is not approved. Findings can upload if enabled. Hood must approve install.",
        regen=True), None)
    run("C05 host under an unlisted top-level domain", edit("nmapx", "A test tool.", "See evil" + ".ru for it."), "C05")
    run("C05 vendor host with a one-dot name", edit("nmapx", "A test tool.", "Official: binary" + ".ninja only."), "C05")
    run("C05 script host with three labels", edit("nmapx", "A test tool.", "Fetch get.tool" + ".sh first."), "C05")
    run("C05 IPv6 address", edit("nmapx", "A test tool.", "Target fe80" + "::1 first."), "C05")
    run("C05 indented code block", edit("nmapx", "A tool line only.", "A tool line only.\n\n    amass enum x"), "C05")
    run("C05 privilege elevation word", edit("nmapx", "A test tool.", "Run it with su" + "do first."), "C05")
    run("C05 file names, a doc IPv6 address and a clock time are fine", edit(
        "nmapx", "A test tool.", "Names the gate knows: psexec.py and secretsdump.py; see STATE.md, Node.js and "
        "report.tar.gz. Examples use 2001:db8::5 only. Meet at 12:30:45.", regen=True), None)
    run("C14 future-tense gate claim", edit("ghidrax", "A tool line only.", "The live gate will block a bad call."), "C14")
    run("C14 passive gate claim", edit("ghidrax", "A tool line only.", "This step is covered by the gate."), "C14")
    run("C14 a negated gate statement is fine", edit("ghidrax", "A tool line only.",
                                                     "The gate does not block this tool.", regen=True), None)
    run("C05 code fence", edit("nmapx", "A tool line only.", "A tool line only.\n" + "`" * 3 + "\nx\n" + "`" * 3), "C05")
    run("C05 flag-shaped token", edit("nmapx", "A tool line only.", "Use it with " + "-" + "sV mode."), "C05")
    run("C05 URL", edit("nmapx", "A test tool.", "See " + "https" + "://tool.test/ for more."), "C05")
    run("C05 host name", edit("nmapx", "upstream: GitHub owner/nmapx", "upstream: tool" + ".io"), "C05")
    run("C05 package manager", edit("nmapx", "A test tool.", "Get it with " + "pip" + " today."), "C05")
    run("C05 pipe to shell", edit("nmapx", "A test tool.", "fetch it | " + "bash"), "C05")
    run("C05 address outside documentation ranges", edit("nmapx", "A test tool.", "Scan 10.1.2.3 first."), "C05")
    run("C05 documentation address and host are fine", _chain(
        edit("nmapx", "A test tool.", "Examples use 192.0.2.10 and app.example.com only.", regen=True)), None)
    run("C05 tool names with -ng are fine", _chain(
        edit("nmapx", "A test tool.", "Related to enum4linux-ng and aircrack-ng.", regen=True)), None)
    run("C06 framework id without source", edit("nmapx", f"framework_ids: {UNVERIFIED_ID}", "framework_ids: S0225"), "C06")
    run("C06 framework id in body", edit("nmapx", "A test tool.", "Maps to T" + "1046 in practice."), "C06")
    run("C07 licence class drift", edit("nmapx", "licence_class: permissive", "licence_class: copyleft"), "C07")
    run("C07 quote block", edit("nmapx", "A test tool.", "> upstream text"), "C07")
    run("C08 no detection for ACTIVE", edit("nmapx", "detection_opportunity: IDS sees many connection attempts "
                                            "from one source.", "detection_opportunity: not-applicable"), "C08")
    run("C09 blocked without decision", edit("nmapx", "state: catalogued", "state: blocked"), "C09")
    run("C09 decision not in table", edit("nmapx", "decision: none", "decision: PACK-99"), "C09")
    run("C09 people contact not blocked", _chain(
        edit("nmapx", "modes: host and service discovery = ACTIVE @ target-network",
             "modes: host and service discovery = HUMAN_ONLY @ people"),
        edit("nmapx", "proposed_tier: ACTIVE\neffective_tier: ACTIVE", "proposed_tier: HUMAN_ONLY\n"
             "effective_tier: HUMAN_ONLY"),
        edit("nmapx", "target_contact: target-network", "target_contact: people")), "C09")
    run("C09 licence bar without decision", edit("nmapx", "bars: none", "bars: non-commercial-licence"), "C09")
    run("C10 card over 80 lines", edit("nmapx", "A test tool.", "A test tool." + "\n" * 60), "C10")
    run("C11 candidate not blocked", write(CAT_DIR / "candidates" / "repox.md",
                                           "---\nname: owner/repox\ntool_kind: repo-candidate\nstate: catalogued\n"
                                           "pinned_commit: 48b359f5\nlicence: Apache-2.0\nlicence_class: permissive\n"
                                           "decision: PACK-50\nreviewed: 2026-12-10\n---\n# repox\n\n"
                                           "## Preconditions\n1. x\n\n## Patterns taken\n- y\n"), "C11")
    run("C11 candidate with no preconditions", write(CAT_DIR / "candidates" / "repox.md",
                                                     "---\nname: owner/repox\ntool_kind: repo-candidate\n"
                                                     "state: blocked\npinned_commit: 48b359f5\nlicence: Apache-2.0\n"
                                                     "licence_class: permissive\ndecision: PACK-50\n"
                                                     "reviewed: 2026-12-10\n---\n# repox\n\n## Patterns taken\n"
                                                     "- y\n"), "C11")
    run("C11 context-mode record without patterns only", write(CAT_DIR / "candidates" / "cm.md",
                                                               "---\nname: owner/context-mode\n"
                                                               "tool_kind: repo-candidate\nstate: blocked\n"
                                                               "pinned_commit: abcdef1\nlicence: Elastic-2.0\n"
                                                               "licence_class: custom\ndecision: PACK-50\n"
                                                               "reviewed: 2026-12-10\n---\n# cm\n\n"
                                                               "## Preconditions\n1. x\n\n## Patterns taken\n- y\n"),
        "C11")
    run("C12 Dale plans target contact", edit("nmapx", "planner: cotton", "planner: dale"), "C12")
    run("C12 target contact below ACTIVE", _chain(
        edit("ghidrax", "modes: analyse a supplied file = OFFLINE @ none", "modes: x = PASSIVE @ target-host"),
        edit("ghidrax", "proposed_tier: OFFLINE\neffective_tier: OFFLINE", "proposed_tier: PASSIVE\n"
             "effective_tier: PASSIVE"),
        edit("ghidrax", "target_contact: none", "target_contact: target-host"),
        edit("ghidrax", "gate_proposal: none-needed", "gate_proposal: accepted-blind")), "C12")
    run("C13 class count wrong", write(CAT_DIR / "tool-classes.md",
                                       "| `active-host-and-service-discovery` | 2 | q |\n| `reverse-engineering` | 1 | q |\n"),
        "C13")
    run("C13 class with no card", write(CAT_DIR / "tool-classes.md",
                                        "| `active-host-and-service-discovery` | 1 | q |\n| `reverse-engineering` | 1 | q |\n"
                                        "| `wireless` | 0 | q |\n"), "C13")
    run("C13 category count wrong", write(CAT_DIR / "cards" / "CONTEXT.md",
                                          "| Scanning & Enumeration | 2 | x |\n| Reverse Engineering | 1 | y |\n"), "C13")
    run("C13 category outside the 17 in the router", write(CAT_DIR / "cards" / "CONTEXT.md",
                                                           "| Scanning & Enumeration | 1 | x |\n"
                                                           "| Reverse Engineering | 1 | y |\n| Hacking | 0 | z |\n"), "C13")
    run("C14 gate protection claim", edit("ghidrax", "A tool line only.", "The gate protects this step."), "C14")
    run("C15 stale index", edit("nmapx", "maintenance: active", "maintenance: dormant"), "C15")
    run("C15 missing generated file", lambda root, cards: (root / GEN_TSV).unlink(), "C15")
    run("C16 source-fetched without date", edit("nmapx", "claims: unverified", "claims: source-fetched"), "C16")
    run("C16 warns on unverified claims", None, None, want_warn="C16")

    good_line = ("- tool: nmapx | mode: host and service discovery | tier: ACTIVE | executor: human-operator | "
                 "gate_blind: no | roe_clause: blocked | evidence: L1 text | detect: DET pending | purple: none yet | "
                 "hood_id: pending\n")
    run("C17 clean plan", None, None, plan_text="# plan\n\n" + good_line)
    run("C17 unknown tool", None, "C17", plan_text=good_line.replace("tool: nmapx", "tool: nope"))
    run("C17 tier below card", None, "C17", plan_text=good_line.replace("tier: ACTIVE", "tier: PASSIVE"))
    run("C17 wrong gate_blind", None, "C17", plan_text=good_line.replace("gate_blind: no", "gate_blind: yes"))
    run("C17 agent executor", None, "C17", plan_text=good_line.replace("human-operator", "cotton"))
    run("C17 no roe clause", None, "C17", plan_text=good_line.replace("roe_clause: blocked | ", ""))
    run("C17 no detect", None, "C17", plan_text=good_line.replace("detect: DET pending | ", ""))
    run("C17 command in plan", None, "C05", plan_text=good_line + "Run it with " + "-" + "p 1-65535.\n")
    run("C17 tool named outside a tool line", None, None, plan_text=good_line + "We will use nmapx later.\n",
        want_warn="C17")
    run("C17 unknown mode", None, "C17", plan_text=good_line.replace("mode: host and service discovery", "mode: fast"))
    run("C17 catalog broken blocks the plan", edit("nmapx", "agent_exec: none", "agent_exec: cotton"), "C17",
        plan_text=good_line)

    wrong = [c for c in cases if not c[1]]
    for name, _, got, want in wrong:
        print(f"WRONG {name}: got FAIL ids {got}, want {want}")
    print(f"self-test: {len(cases)} cases, {len(wrong)} wrong")
    return min(len(wrong), 100)


def _chain(*muts):
    def m(root, cards):
        for f in muts:
            f(root, cards)
    return m


def main(argv):
    opts = [a for a in argv if a.startswith("-")]
    args = [a for a in argv if not a.startswith("-")]
    if any(o not in ("--self-test", "--plan") for o in opts) or len(opts) > 1:
        print("usage: catalog_check.py [ROOT] | --plan FILE [ROOT] | --self-test", file=sys.stderr)
        return 2
    if opts == ["--self-test"]:
        if args:
            print("usage: catalog_check.py --self-test", file=sys.stderr)
            return 2
        return self_test()
    if opts == ["--plan"]:
        if not 1 <= len(args) <= 2:
            print("usage: catalog_check.py --plan FILE [ROOT]", file=sys.stderr)
            return 2
        root = Path(args[1]) if len(args) == 2 else Path(__file__).resolve().parent.parent
        plan = Path(args[0])
        if not plan.is_file() or not root.is_dir():
            print(f"FAIL C00 {plan}: plan file or ROOT missing")
            return 1
        rep = check_plan(plan, root.resolve())
        rep.emit(f"plan check: {rep.fails} FAIL, {rep.warns} WARN. Pattern check only: a paraphrased command can "
                 "pass; Hank's V2 read is the real control.")
        return min(rep.fails, 100)
    if len(args) > 1:
        print("usage: catalog_check.py [ROOT]", file=sys.stderr)
        return 2
    root = Path(args[0]) if args else Path(__file__).resolve().parent.parent
    if not root.is_dir():
        print(f"FAIL C00 {root}: not a folder")
        return 1
    rep, _ = check_catalog(root.resolve())
    rep.emit(f"catalog check: {rep.fails} FAIL, {rep.warns} WARN. Pattern check only: it cannot prove a card is true.")
    return min(rep.fails, 100)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
