#!/usr/bin/env python3
"""Validate the pack against _meta/schema.md. Read-only. Exit code = FAIL count (capped at 100).

    python3 -I -B _tools/validate.py [ROOT] [--quiet]
    python3 -I -B _tools/validate.py {WS} --migrated     # the live workspace after option A
    python3 -I -B _tools/validate.py --self-test

ROOT defaults to the folder that holds _tools/. Output: one line per finding,
`FAIL|WARN <check-id> <file>: <detail>`, then a summary. Check ids: P pack, A agents,
S skills, E eval cases, M plugin manifest, G proposed scope-gate specs, V migrated workspace.
The rule each id enforces is in _meta/schema.md, marked [V]. The ones that need a word here:

  A07  every Lane and Drops bullet (-, *, +, 1. or 1)) names its path in backticks, starting with
       {KB}/, {WS}/ or /workspace/; a path outside backticks, a `.` or `..` segment, or a path
       outside /workspace/ FAILs.
  A08  lanes and drops are compared after {KB}, {WS} and {ENG} are expanded from the roots table in
       _meta/schema.md; a `<placeholder>` segment matches any one segment. A drop inside another
       agent's lane FAILs unless its bullet says `exception` (then WARN).
  A09  every link in the Loadout section, after its #anchor and title are dropped, is a SKILL.md
       inside ROOT, on this agent's shelf or _shared/skills/; every table row's Home cell is one
       plain inline link. A link that leaves ROOT, a folder, any other file, a reference-style link
       or an autolink FAILs. Without --migrated a link into ROOT/skills/ FAILs.
  S02  every folder on a registered skill shelf is a lowercase slug: `_x` and `.x` folders FAIL,
       because Claude Code loads the whole shelf while the checks would skip them.
  S09/S10  scripts/ is walked to every depth; a script is named in SKILL.md by its path
       `scripts/<name>` as a whole token.
  P03  CONTEXT.md, bots/CONTEXT.md and _shared/CONTEXT.md exist; so does a CONTEXT.md in the tool
       catalog, its cards/ and candidates/, and setup/gate-proposals/, whenever those folders exist.
  P08  nothing in the pack is a symlink, wherever it points (index.py refuses them all); a skill
       folder, AGENT.md or document that resolves outside ROOT is also a FAIL for that item (S01,
       A01), never a crash.
  P10  the registered skill descriptions total no more characters than the measured baseline in
       _meta/listing-budget.json (a ratchet beside P06): a missing or malformed baseline, or a total
       above it, FAILs; a total below it WARNs so a person lowers the baseline.
  P09  every _tools/*.py starts with #!/usr/bin/env python3 and supports --self-test, except the
       recorded exceptions packlib.py (an imported module) and links.py (a verbatim upstream copy);
       every _tools/*.sh starts with #!/bin/sh.
  S04/S13  live_version and live_sha256 belong to a re-derived skill only, and a re-derived skill
       carries tag snapshot-2026-12-06; upstream_*, library_path and license to an adopted one only.
  S03  a skill description holds its trigger, `Use when` (or Use before, after, for, to, if, on,
       while, during).
  G01-G03  every setup/scope-gate-specs/*.yaml, also one with no agent: G01 the keys the gate's
       loader requires and agreement with the AGENT.md; G02 effective ceiling no looser than
       PASSIVE, or WARN when the spec records `hood_approval: <one Hood message id>`, which a
       person checks in chat (a widening never passes); G03 the gate's roster generator rules.

--migrated (setup/migration-map.md, option A) runs only A, S and V, and says so. A Loadout link may
then point at the live flat shelf ROOT/skills/<name>/SKILL.md, a preload may name a skill there, a
re-derived skill copied into the tree, or over a live body on the flat shelf (its origin,
live_sha256 or `> Provenance: re-derived` line), FAILs V02, and a name on both shelves FAILs V03.
An unknown option (anything starting with `-` but --quiet, --migrated, --self-test), more than
one ROOT, or --self-test with anything else exits 2 without checking anything.
A file the validator reads that is not UTF-8 is a FAIL for that file; the run goes on.
Standard library only; no network; writes nothing
(the self-test writes only inside a temporary directory it removes).
"""
import json
import os
import posixpath
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True  # read-only means no __pycache__ either, even when run without -B
sys.path.insert(0, str(Path(__file__).resolve().parent))
import packlib as pl  # noqa: E402

MODELS = {"sonnet", "opus", "haiku", "fable", "inherit"}
CEILINGS = {"read_only", "analysis", "active_gated", "human_only"}
TOOLS = {"Read", "Write", "Edit", "Grep", "Glob", "Bash", "WebSearch", "WebFetch", "Skill",
         "Agent", "NotebookEdit"}
SKILL_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
AGENT_SECTIONS = ["start here", "lane", "authority", "loadout", "handoffs", "check"]
SKILL_SECTIONS = ["when to use", "inputs", "procedure", "outputs", "check", "stop conditions"]
PROMPT_KEYS = {"name", "tags", "plugins", "runs", "model", "max_turns", "timeout_seconds",
               "allowed_tools", "disallowed_tools", "append_system_prompt"}
GRADER_TYPES = {"llm", "regex", "tool_used", "tool_order", "file_exists", "baseline"}
# An eval case is a read-only probe. E05 is an allow-list, not a deny-list: a tool that is not
# named here (Bash, Write, Edit, the web tools, Agent or Task, which hand a step to a subagent
# with its own tools, and every mcp__ tool) fails the case, including tools added after this
# list was written.
EVAL_ALLOWED_TOOLS = {"read", "glob", "grep", "skill"}
UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
HEX40 = re.compile(r"^[0-9a-f]{40}$")
REPO = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
LIBRARY = "_library"
# An adopted adapter's description should stay short: every registered description shares one listing budget.
ADOPTED_DESC_WARN = 250
# Claude Code lists skill descriptions within about 1% of the context window (reported from its docs,
# not re-measured here; `/doctor` shows the real figure). 1% of 200k tokens at about 4 characters a token.
LISTING_WARN_CHARS = 8000
LANE_ROOT = ("{KB}/", "{WS}/", "/workspace/")
# The roots table in _meta/schema.md wins; these are its values on 2026-12-08, used when it cannot be read.
DEFAULT_ROOTS = {"{KB}": "/workspace/knowledge-base/shared-cache", "{WS}": "/workspace/cyberzro",
                 "{ENG}": "{WS}/engagements/<CZ-id>"}
ROOT_ROW = re.compile(r"^\|\s*`(\{[A-Z]+\})`\s*\|\s*`([^`]+)`\s*\|", re.M)
MANIFEST = Path(".claude-plugin") / "plugin.json"
# P10: the measured listing baseline. Registered description characters may only go down from it.
BUDGET = Path("_meta") / "listing-budget.json"
# P03: folders that need their own contract whenever they exist.
CONTRACT_IF_PRESENT = ("_shared/reference/tool-catalog", "_shared/reference/tool-catalog/cards",
                       "_shared/reference/tool-catalog/candidates", "setup/gate-proposals")
# Option A of setup/migration-map.md keeps the twelve live skills on their flat shelf {WS}/skills/<name>/.
LIVE_SHELF = "skills"
REDERIVED_TAG = "snapshot-2026-12-06"
# Keys schema.md section 3 gives to one origin only.
ONLY_REDERIVED = ("live_version", "live_sha256")
ONLY_ADOPTED = ("upstream_repo", "upstream_commit", "upstream_path", "upstream_sha256", "library_path", "license")
# human_only is the gate's widest ceiling: schema.md gives it only to an agent with no shell or web tool.
SHELL_OR_WEB = {"Bash", "WebFetch", "WebSearch"}
# The trigger phrase schema.md asks of every skill description ("Use when ...").
USE_PHRASE = re.compile(r"\bUse (?:when|before|after|for|to|if|on|while|during)\b")
# Recorded exceptions to "a pack tool supports --self-test" (schema.md, section 4).
TOOL_NO_SELF_TEST = {"packlib.py": "an imported module", "links.py": "a verbatim upstream copy"}
# A Loadout row's Home cell: exactly one inline link, title allowed, nothing else.
HOME_CELL = re.compile(r"\[[^\]]*\]\(\s*(?:<[^>]+>|[^)\s]+)(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?\s*\)")
# Any other way to write a link in a table cell: inline, reference-style, autolink, raw HTML.
LINK_SYNTAX = re.compile(r"\]\s*[(\[]|<\s*a[\s>]|href\s*=|<[^<>\s]*[/:][^<>\s]*>", re.I)
REF_DEF = re.compile(r"^\s{0,3}\[([^\]]+)\]:\s*\S", re.M)
TABLE_SEP = re.compile(r"^\|?(?:\s*:?-+:?\s*\|)+\s*:?-*:?\s*$")


def read_strict(path):
    """-> (text, None), or (text with replacement characters, why) when the file is not UTF-8.
    A bad byte is a finding for that file; it must not end the run and hide every other check."""
    try:
        return path.read_text(encoding="utf-8"), None
    except UnicodeDecodeError as e:
        return path.read_bytes().decode("utf-8", errors="replace"), f"not valid UTF-8 (byte {e.start})"


def lane_roots(root):
    roots = dict(DEFAULT_ROOTS)
    try:
        roots.update(ROOT_ROW.findall((root / "_meta" / "schema.md").read_text(encoding="utf-8", errors="replace")))
    except OSError:
        pass
    return roots


def expand_lane(path, roots):
    """-> (absolute normalised path, None) or (None, why). `<placeholder>` segments compare as one."""
    if any(seg in (".", "..") for seg in path.split("/")):
        return None, "has a `.` or `..` segment"
    s = path
    for _ in range(4):  # roots may name other roots ({ENG} is under {WS})
        for k, v in roots.items():
            s = s.replace(k, v)
    if re.search(r"\{[A-Z]+\}", s):
        return None, "uses a root token the schema does not define"
    s = re.sub(r"<[^>/]*>", "<*>", posixpath.normpath(s))
    if not s.startswith("/workspace/"):  # /workspace itself is every lane at once
        return None, "does not resolve inside /workspace/"
    return s, None


def _seg_match(a, b):
    """Could path segments a and b name the same folder? `<*>` (a placeholder) stands for any text."""
    if a == b:
        return True
    pa, pb = "<*>" in a, "<*>" in b
    if not (pa or pb):
        return False
    if pa and pb:  # both open: they can meet unless their fixed starts or ends disagree
        sa, sb = a.split("<*>"), b.split("<*>")
        return ((sa[0].startswith(sb[0]) or sb[0].startswith(sa[0]))
                and (sa[-1].endswith(sb[-1]) or sb[-1].endswith(sa[-1])))
    pat, lit = (a, b) if pa else (b, a)
    return re.fullmatch("[^/]*".join(re.escape(x) for x in pat.split("<*>")), lit) is not None


def overlaps(x, y):
    """Equal, or one inside the other, segment by segment; a placeholder segment matches any one segment."""
    xs, ys = x.split("/"), y.split("/")
    return all(_seg_match(a, b) for a, b in zip(xs, ys))


class Report:
    def __init__(self):
        self.fails, self.warns = [], []

    def fail(self, cid, where, msg):
        self.fails.append(f"FAIL {cid} {where}: {msg}")

    def warn(self, cid, where, msg):
        self.warns.append(f"WARN {cid} {where}: {msg}")


def inside(root, p):
    """True when p, followed through every symlink, stays inside ROOT."""
    try:
        Path(p).resolve().relative_to(Path(root).resolve())
        return True
    except (ValueError, OSError, RuntimeError):
        return False


def rel(root, p):
    """p as a path under ROOT, for messages and shelf tests. Never raises: for a path that resolves
    outside ROOT (a symlink that leads out) it gives the path as written; callers test inside() first."""
    root = Path(root).resolve()
    try:
        return Path(p).resolve().relative_to(root).as_posix()
    except (ValueError, OSError, RuntimeError):
        q = Path(os.path.normpath(os.path.abspath(p)))
        try:
            return q.relative_to(root).as_posix()
        except ValueError:
            return q.as_posix()


def doc(rep, cid, where, path):
    """pl.read_doc, plus a FAIL `cid` when the file is not UTF-8 (the parse still runs on the
    replaced text, so every other check of the file still reports)."""
    _, why = read_strict(path)
    if why:
        rep.fail(cid, where, why)
    return pl.read_doc(path)


def check_pack(root, rep):
    entry = root / "AGENTS.md"
    if not entry.is_file():
        rep.fail("P01", "AGENTS.md", "entry file is missing")
    else:
        text, why = read_strict(entry)
        if why:
            rep.fail("P01", "AGENTS.md", why)
        n = len(text.splitlines())
        if n > 60:
            rep.fail("P01", "AGENTS.md", f"{n} lines; the entry file routes and stays at 60 or under")
    pointer = root / "CLAUDE.md"
    if not pointer.is_file():  # decision PACK-44: deleting the pointer is allowed, at a cost
        rep.warn("P02", "CLAUDE.md", "absent: a Claude Code session opened in this folder will not read AGENTS.md")
    else:
        text, why = read_strict(pointer)
        if why or text.strip() != "@AGENTS.md":
            rep.fail("P02", "CLAUDE.md", why or "must hold exactly the one-line pointer @AGENTS.md")
    junk = sorted({rel(root, p) for p in root.rglob("__pycache__") if not any(s.startswith(".") for s in p.relative_to(root).parts)}
                  | {rel(root, p) for p in root.rglob("*.py[co]") if "__pycache__" not in p.parts
                     and not any(s.startswith(".") for s in p.relative_to(root).parts)})
    for j in junk:
        rep.warn("P07", j, "compiled bytecode in the pack: not in SHA256SUMS and not read-only. "
                 "Delete it, and run the tools with python3 -I -B")
    for c in ("CONTEXT.md", "bots/CONTEXT.md", "_shared/CONTEXT.md"):
        if not (root / c).is_file():
            rep.fail("P03", c, "folder contract is missing")
    for d in CONTRACT_IF_PRESENT:
        if (root / d).is_dir() and not (root / d / "CONTEXT.md").is_file():
            rep.fail("P03", f"{d}/CONTEXT.md", "folder contract is missing: this folder needs one whenever it exists")
    check_symlinks(root, rep)
    for f in sorted(root.rglob("*.md")):
        parts = f.relative_to(root).parts
        if parts[0] in ("evals", ".git", LIBRARY) or any(p.startswith(".") or p == "__pycache__" for p in parts[:-1]):
            continue  # _library/ holds upstream files verbatim: they keep their own format
        if f.name in ("CLAUDE.md", "prompt.md") or "graders" in parts or not inside(root, f) or not f.is_file():
            continue  # a pointer or an eval file (checked elsewhere), or a symlink out of ROOT (P08)
        where = f.relative_to(root).as_posix()
        if f.name not in ("AGENT.md", "SKILL.md", "AGENTS.md"):  # those report their own encoding (A01, S01, P01)
            _, why = read_strict(f)
            if why:
                rep.fail("P04", where, why)
        _, body, _ = pl.read_doc(f)
        if not pl.first_heading(body).startswith("# "):
            rep.fail("P04", where, "first line of the body must be a level-1 heading naming the file and its job")
    check_tools(root, rep)


def check_symlinks(root, rep):
    """P08: the pack holds no symlinks. One that resolves outside ROOT would ship, or be read, from
    elsewhere; one that stays inside is refused too, as index.py refuses every link it meets."""
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x != ".git")
        for name in sorted(dirs) + sorted(files):
            p = Path(d) / name
            if p.is_symlink():
                where = "outside the pack" if not inside(root, p) else "inside the pack"
                rep.fail("P08", p.relative_to(root).as_posix(), f"symlink to {os.readlink(p)} ({where}): "
                         "the pack holds its own regular files and no links")
            elif not (p.is_file() or p.is_dir()):
                rep.fail("P08", p.relative_to(root).as_posix(), "not a regular file or folder (a FIFO, socket or "
                         "device): a read could block or return device data; the pack holds regular files only")


def check_tools(root, rep):
    """P09: the pack's own tools follow the script rules of schema.md section 4, except the recorded exceptions."""
    t = root / "_tools"
    if not t.is_dir():
        return
    for f in sorted(t.iterdir()):
        if f.suffix not in (".py", ".sh") or not f.is_file() or not inside(root, f):
            continue
        where = f.relative_to(root).as_posix()
        src, why = read_strict(f)
        if why:
            rep.fail("P09", where, why)
        bang = "#!/usr/bin/env python3" if f.suffix == ".py" else "#!/bin/sh"
        if not src.startswith(bang):
            rep.fail("P09", where, f"must start with {bang}")
        if f.name in TOOL_NO_SELF_TEST or f.suffix == ".sh":
            continue  # the rule is for Python scripts; run_checks.sh runs the others' self-tests
        if "--self-test" not in src:
            rep.fail("P09", where, "must support --self-test (recorded exceptions: "
                     + ", ".join(f"{k} ({v})" for k, v in sorted(TOOL_NO_SELF_TEST.items())) + ")")


def lane_of(body):
    sec = pl.sections(body)
    return [t for t in pl.bullet_ticks(sec.get("lane", "")) if t.startswith(LANE_ROOT)]


def untick_paths(section):
    """Lane or Drops bullets that write a path outside backticks: such a path is neither a lane nor a
    drop to the checks, so it could overlap another agent's lane unseen. Any `/` or root token outside
    the backticked spans counts."""
    out = []
    for line in section.splitlines():
        if not pl.is_bullet(line):
            continue
        bare = pl.TICK.sub("", line)
        if "/" in bare or re.search(r"\{[A-Za-z]+\}", bare):
            out.append(line.strip())
    return out


def live_skills(root, rep):
    """--migrated: -> {name: resolved SKILL.md} on the live flat shelf ROOT/skills/, or None when the
    shelf is missing. A folder counts only when its SKILL.md really sits at skills/<name>/SKILL.md
    inside ROOT: a symlink that leads elsewhere is not a live skill."""
    d = root / LIVE_SHELF
    if not d.is_dir() or d.is_symlink():
        rep.fail("V01", LIVE_SHELF + "/", "--migrated needs the live skills shelf ROOT/skills/ as a real folder; "
                 "this is not a workspace after option A")
        return None
    out = {}
    for p in sorted(d.iterdir()):
        if p.name[0] in "._" or not p.is_dir():
            continue
        f = p / "SKILL.md"
        try:
            inside = f.is_file() and rel(root, f).split("/") == [LIVE_SHELF, p.name, "SKILL.md"]
        except ValueError:
            inside = False
        if inside and pl.SLUG.match(p.name):
            out[p.name] = f.resolve()
            mark = rederived_marker(f)
            if mark:
                rep.fail("V02", f"{LIVE_SHELF}/{p.name}/SKILL.md", f"the live body carries the pack's re-derived "
                         f"marker ({mark}): the re-derived text was copied over the live skill. The live body is "
                         "the skill; restore it from the live box (its pin is in the pack's _meta/live-pins.json)")
    if not out:
        rep.fail("V01", LIVE_SHELF + "/", "the live shelf holds no skills/<name>/SKILL.md inside ROOT")
    return out


def rederived_marker(f):
    """-> what marks f as the pack's re-derived text, or None. A live body has none of these: the
    pack writes metadata.origin: re-derived, metadata.live_sha256 and a `> Provenance: re-derived` line."""
    text = f.read_bytes().decode("utf-8", errors="replace")
    head, body = "", text
    if text.startswith("---"):
        lines = text.splitlines()
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                head, body = "\n".join(lines[1:i]), "\n".join(lines[i + 1:])
                break
    if re.search(r"(?m)^\s*origin\s*:\s*[\"']?re-derived\b", head):
        return "origin: re-derived"
    if re.search(r"(?m)^\s*live_sha256\s*:", head):
        return "live_sha256"
    first = [ln for ln in body.splitlines() if ln.strip()][:15]
    if any(re.match(r"\s*>\s*Provenance:\s*re-derived\b", ln, re.I) for ln in first):
        return "> Provenance: re-derived"
    return None


def check_migrated_skills(root, rep, live):
    """--migrated: option A copies agent records and new skills only (setup/migration-map.md)."""
    for d, _owner in pl.skill_dirs(root):
        where = rel(root, d) + "/SKILL.md"
        if not inside(root, d / "SKILL.md"):
            continue  # S01 reports a skill that resolves outside ROOT
        fm = pl.read_doc(d / "SKILL.md")[0] if (d / "SKILL.md").is_file() else None  # S01 reports a bad file
        meta = (fm or {}).get("metadata")
        if isinstance(meta, dict) and meta.get("origin") == "re-derived":
            rep.fail("V02", where, f"a re-derived skill was copied into the live tree. The live body at "
                     f"{LIVE_SHELF}/{d.name}/ is the skill; the re-derived text is not migrated")
        if d.name in live:
            rep.fail("V03", where, f"`{d.name}` is also on the live shelf {LIVE_SHELF}/{d.name}/: one name, two bodies")


def cells(row):
    """The cells of one markdown table row, outer pipes dropped."""
    s = row.strip()
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") and not s.endswith("\\|") else s
    return [c.strip() for c in re.split(r"(?<!\\)\|", s)]


def check_loadout(root, rep, bot, f, where, section, body, live):
    """A09. -> the names of the skills the Loadout links. Every link in the section must be a SKILL.md
    inside ROOT on an allowed shelf, whatever anchor or title it carries; every table row must say
    where its skill lives with one plain inline link, so no link form can slip past the checks."""
    linked = set()
    rows = [ln for ln in pl.outside_fences(section) if ln.strip().startswith("|")]
    sep = next((i for i, ln in enumerate(rows) if TABLE_SEP.match(ln.strip())), None)
    for i, ln in enumerate(rows):
        if sep is not None and i <= sep:
            continue  # the header row and the separator
        c = cells(ln)
        if not HOME_CELL.fullmatch(c[-1]):
            rep.fail("A09", where, f"loadout row's Home cell is not one plain inline link `[open](<path>/SKILL.md)`: "
                     f"`{ln.strip()[:90]}`")
        if any(LINK_SYNTAX.search(x) for x in c[:-1]):
            rep.fail("A09", where, f"loadout row has a link outside its Home cell: `{ln.strip()[:90]}`")
    used = {(b or a).lower() for a, b in re.findall(r"\[([^\]]*)\]\s?\[([^\]]*)\]", section)}  # [text][label]
    used |= {a.lower() for a in re.findall(r"\[([^\]]+)\](?!\s?[(\[])", section)}  # [label] on its own
    for label in REF_DEF.findall(body):
        if label.lower() in used:
            rep.fail("A09", where, f"loadout uses the reference-style link [{label}]: write the Home link inline")
    for target in pl.links(section):
        path = target.split("#")[0]
        p = (f.parent / path).resolve() if path else None
        if p is None or not inside(root, p):
            rep.fail("A09", where, f"loadout link leaves the pack: {target}" if p is not None
                     else f"loadout link names no file: {target}")
            continue
        if p.name != "SKILL.md" or not p.is_file():
            rep.fail("A09", where, f"loadout link must point at a skill's SKILL.md inside the pack: {target}"
                     + ("" if p.exists() else " (does not resolve)"))
            continue
        r = rel(root, p)
        if live is not None and live.get(p.parent.name) == p:
            linked.add(p.parent.name)  # a live skill on the flat shelf (--migrated only)
            continue
        if r.startswith(LIVE_SHELF + "/"):
            rep.fail("A09", where, f"loadout links into the live shelf `{LIVE_SHELF}/`: {r}. "
                     "That is allowed only with --migrated, run on the live workspace after option A")
        elif not (r.startswith(f"bots/{bot.name}/skills/") or r.startswith("_shared/skills/")):
            rep.fail("A09", where, f"loadout links into another agent's shelf: {r}. If two agents run it, it is shared.")
        linked.add(p.parent.name)
    return linked


def check_agents(root, rep, skill_names, live=None):
    lanes, loadouts = {}, {}
    roots, xlanes, xdrops = lane_roots(root), {}, []
    for bot in pl.bot_dirs(root):
        f = bot / "AGENT.md"
        where = f"bots/{bot.name}/AGENT.md"
        if not f.is_file():
            rep.fail("A01", where, "agent folder has no AGENT.md")
            continue
        if not inside(root, f):
            rep.fail("A01", where, "resolves outside ROOT (a symlink that leads out of the pack): "
                     "the agent record must be the pack's own file")
            continue
        fm, body, err = doc(rep, "A01", where, f)
        if err or fm is None:
            rep.fail("A01", where, f"front matter: {err or 'missing'}")
            continue
        for k in ("name", "description", "tools", "model", "role", "status", "origin", "ceiling"):
            if not fm.get(k):
                rep.fail("A01", where, f"front matter field `{k}` is missing or empty")
        if fm.get("role") and (not isinstance(fm.get("role"), str) or "\n" in fm["role"]):
            rep.fail("A01", where, "role must be one line of text")
        if fm.get("name") != bot.name or not pl.SLUG.match(str(fm.get("name", ""))):
            rep.fail("A02", where, f"name `{fm.get('name')}` must equal the folder name `{bot.name}` and be a lowercase slug")
        if fm.get("status") not in ("active", "proposed"):
            rep.fail("A03", where, "status must be active or proposed")
        if fm.get("origin") not in ("roster", "proposed"):
            rep.fail("A03", where, "origin must be roster or proposed")
        if fm.get("origin") == "proposed" and fm.get("status") != "proposed":
            rep.fail("A03", where, "an agent designed here stays status: proposed until Hood names it")
        if fm.get("ceiling") not in CEILINGS:
            rep.fail("A03", where, f"ceiling must be one of {sorted(CEILINGS)}")
        model = str(fm.get("model", ""))
        if model not in MODELS and not model.startswith("claude-"):
            rep.fail("A03", where, f"model `{model}` is not a known alias or a full model id")
        tools = pl.as_list(fm.get("tools"))
        for t in tools:
            if t not in TOOLS:
                rep.fail("A04", where, f"unknown tool `{t}`")
        if "Agent" in tools:
            rep.fail("A04", where, "tools must not include Agent: bots do not spawn bots")
        if "Skill" not in tools:
            rep.fail("A04", where, "tools must include Skill, or the agent cannot load its loadout")
        if fm.get("ceiling") == "read_only" and {"WebSearch", "WebFetch"} & set(tools):
            rep.warn("A04", where, "ceiling is read_only (no target contact) but tools include a web tool")
        if fm.get("ceiling") == "human_only" and SHELL_OR_WEB & set(tools):
            rep.fail("A03", where, f"ceiling human_only is the gate's widest, given only to an agent with no shell "
                     f"or web tool; tools include {sorted(SHELL_OR_WEB & set(tools))}")
        if fm.get("skills") not in (None, "") and not isinstance(fm.get("skills"), (list, str)):
            rep.fail("A05", where, "skills must be a preload list of skill names, not a map or a block of text")
        pre = pl.as_list(fm.get("skills"))
        if len(pre) > 2:
            rep.fail("A05", where, f"preloads {len(pre)} skills; preload injects whole skills, keep it to 2 or fewer")
        for s in pre:
            if s not in skill_names and s not in (live or {}):
                rep.fail("A05", where, f"preloads `{s}`, which is not a skill in this pack"
                         + (" or on the live shelf" if live is not None else ""))
        sec = pl.sections(body)
        for s in AGENT_SECTIONS:
            if s not in sec:
                rep.fail("A06", where, f"section `## {s.title()}` is missing")
        mine = lane_of(body)
        bad = [t for t in pl.bullet_ticks(sec.get("lane", "")) if "/" in t and not t.startswith(LANE_ROOT)]
        for t in bad:
            rep.fail("A07", where, f"lane path `{t}` must start with a root: {{KB}}/, {{WS}}/ or /workspace/")
        for title in ("lane", "drops"):
            for line in untick_paths(sec.get(title, "")):
                rep.fail("A07", where, f"{title} bullet names a path outside backticks: `{line[:80]}`. Write each "
                         "path in backticks, or the overlap checks cannot see it (and write `and or`, not `and/or`)")
        if {"Write", "Edit"} & set(tools) and not mine:
            rep.fail("A07", where, "has Write or Edit but names no lane path")
        if mine and not {"Write", "Edit", "Bash", "NotebookEdit"} & set(tools):
            rep.fail("A07", where, "names a lane path but holds no tool that writes. Write `- none`, "
                     "or add Write and the lane together")
        lanes[bot.name] = mine
        for t in mine:
            n, why = expand_lane(t, roots)
            if why:
                rep.fail("A07", where, f"lane path `{t}` {why}")
            else:
                xlanes.setdefault(bot.name, []).append((t, n))
        for line in sec.get("drops", "").splitlines():
            for t in pl.bullet_ticks(line):
                if "/" not in t:
                    continue
                if not t.startswith(LANE_ROOT):
                    rep.fail("A07", where, f"drop path `{t}` must start with a root: {{KB}}/, {{WS}}/ or /workspace/")
                    continue
                n, why = expand_lane(t, roots)
                if why:
                    rep.fail("A07", where, f"drop path `{t}` {why}")
                else:
                    xdrops.append((bot.name, t, n, "exception" in line.lower()))
        linked, own = check_loadout(root, rep, bot, f, where, sec.get("loadout", ""), body, live), set()
        sk = bot / "skills"
        if sk.is_dir():
            own = {p.name for p in sk.iterdir() if p.is_dir() and p.name[0] not in "._"}
        for s in sorted(own - linked):
            rep.fail("A09", where, f"own skill `{s}` is not in the Loadout table")
        if not linked:
            rep.fail("A09", where, "Loadout lists no skill")
        loadouts[bot.name] = linked
        tok = pl.est_tokens(body)
        if tok > 1400:
            rep.fail("A10", where, f"body is about {tok} tokens; an agent record stays at 1400 or under. Move procedure into a skill.")
        elif tok > 1000:
            rep.warn("A10", where, f"body is about {tok} tokens (warn above 1000)")
        d = str(fm.get("description", ""))
        if len(d) > 1024 or "<" in d or ">" in d:
            rep.fail("A11", where, "description must be 1 to 1024 characters with no angle brackets")
        if fm.get("origin") == "roster" and not UUID.match(str(fm.get("bot_id", ""))):
            rep.fail("A12", where, "a roster agent needs bot_id (the platform agent id)")
    # Compared after the roots are expanded, so `{WS}/x/` and `/workspace/cyberzro/x/` are one place.
    names = sorted(xlanes)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            for pa, xa in xlanes[a]:
                for pb, xb in xlanes[b]:
                    if overlaps(xa, xb):
                        rep.fail("A08", f"bots/{a}/AGENT.md", f"lane `{pa}` overlaps `{pb}` of {b}: a lane has one writer")
    for a, t, x, exception in xdrops:
        for b, owned in sorted(xlanes.items()):
            for pb, xb in owned:
                if b == a or not overlaps(x, xb):
                    continue
                if exception:
                    rep.warn("A08", f"bots/{a}/AGENT.md", f"drop `{t}` is inside {b}'s lane `{pb}`; the bullet marks it an exception, so a person reads it")
                else:
                    rep.fail("A08", f"bots/{a}/AGENT.md", f"drop `{t}` is inside {b}'s lane `{pb}`: a lane has one writer. "
                             "If this is a recorded arrangement, say `exception` in the bullet")
    return loadouts


def check_shelves(root, rep):
    """S02: Claude Code loads every folder on a registered shelf; pl.skill_dirs skips `.` and `_` names,
    so such a folder would ship unchecked. A __pycache__ with no SKILL.md is left to P07."""
    for shelf, _owner in pl.skill_shelves(root):
        for p in sorted(shelf.iterdir()):
            if not p.is_dir() or p.name[0] not in "._":
                continue
            if p.name == "__pycache__" and not (p / "SKILL.md").exists():
                continue
            rep.fail("S02", rel(root, p) + "/", "a folder on a registered skill shelf must be a lowercase slug: "
                     "Claude Code loads the whole shelf, but a `.` or `_` folder is never checked here")


def check_skills(root, rep, pins):
    seen, listing = {}, 0
    check_shelves(root, rep)
    for d, owner in pl.skill_dirs(root):
        f = d / "SKILL.md"
        where = rel(root, d) + "/SKILL.md"
        if not inside(root, d) or (f.exists() and not inside(root, f)):
            rep.fail("S01", where, "resolves outside ROOT (a symlink that leads out of the pack): "
                     "a skill must be the pack's own folder")
            continue
        if not f.is_file():
            rep.fail("S01", where, "skill folder has no SKILL.md")
            continue
        fm, body, err = pl.read_doc(f)
        if err or fm is None:
            rep.fail("S01", where, f"front matter: {err or 'missing'}")
            continue
        extra = sorted(set(fm) - SKILL_KEYS)
        if extra:
            rep.fail("S01", where, f"front matter keys outside the Agent Skills format: {extra}. Put them under metadata.")
        name = str(fm.get("name", ""))
        if name != d.name or not pl.SLUG.match(name) or len(name) > 64:
            rep.fail("S02", where, f"name `{name}` must equal the folder name `{d.name}`, be a lowercase slug, 64 characters or fewer")
        desc = fm.get("description")
        if not isinstance(desc, str) or not (1 <= len(desc) <= 1024) or "<" in desc or ">" in desc:
            rep.fail("S03", where, "description must be 1 to 1024 characters with no angle brackets")
        elif not USE_PHRASE.search(desc):
            rep.fail("S03", where, "description never says when to use the skill (no `Use when ...` or `Use before ...` "
                     "phrase): it is the trigger")
        md = fm.get("metadata")
        if not isinstance(md, dict):
            rep.fail("S04", where, "metadata map is missing")
            md = {}
        for k, v in md.items():
            if not isinstance(v, str):
                rep.fail("S04", where, f"metadata.{k} must be a string")
        for k in ("version", "status", "owner", "origin", "tag"):
            if not md.get(k):
                rep.fail("S04", where, f"metadata.{k} is missing")
        if md.get("owner") != owner:
            rep.fail("S04", where, f"metadata.owner is `{md.get('owner')}` but the folder makes it `{owner}`")
        origin = md.get("origin")
        if origin == "new":
            if md.get("status") != "proposed" or md.get("tag") != "PROPOSED":
                rep.fail("S04", where, "a new skill carries status: proposed and tag: PROPOSED")
        elif origin == "re-derived":
            pin = pins.get(name)
            if md.get("status") != "draft":
                rep.fail("S04", where, "a re-derived skill carries status: draft, like its live source")
            if md.get("tag") != REDERIVED_TAG:
                rep.fail("S04", where, f"a re-derived skill carries tag: {REDERIVED_TAG}, the brief it was built from")
            if not HEX64.match(str(md.get("live_sha256", ""))):
                rep.fail("S04", where, "a re-derived skill needs metadata.live_sha256 (64 hex)")
            if pin is None:
                rep.fail("S04", where, "re-derived, but _meta/live-pins.json has no entry for it")
            elif md.get("live_sha256") != pin.get("skill_md_sha256") or md.get("live_version") != pin.get("live_version"):
                rep.fail("S04", where, "live_sha256 or live_version differs from _meta/live-pins.json")
        elif origin == "adopted":
            if md.get("status") != "proposed" or md.get("tag") != "PROPOSED":
                rep.fail("S04", where, "an adopted skill carries status: proposed and tag: PROPOSED until Hood approves it")
            check_adopted(root, rep, where, fm, md)
        else:
            rep.fail("S04", where, "metadata.origin must be re-derived, new or adopted")
        for k in ONLY_REDERIVED:
            if k in md and origin != "re-derived":
                rep.fail("S04", where, f"metadata.{k} belongs to a re-derived skill only")
        for k in ONLY_ADOPTED:
            if (k in md or (k == "license" and "license" in fm)) and origin != "adopted":
                rep.fail("S13", where, f"{'metadata.' if k != 'license' else ''}{k} belongs to an adopted skill only")
        if isinstance(desc, str):
            listing += len(desc)
        if name in seen:
            rep.fail("S05", where, f"skill name also exists at {seen[name]}: one home per skill")
        seen.setdefault(name, rel(root, d))
        sec = pl.sections(body)
        for s in SKILL_SECTIONS:
            if s not in sec:
                rep.fail("S06", where, f"section `## {s.capitalize()}` is missing")
        text, why = read_strict(f)
        if why:
            rep.fail("S01", where, why)
        nlines, tok = len(text.splitlines()), pl.est_tokens(text)
        if nlines > 500 or tok > 5000:
            rep.fail("S07", where, f"{nlines} lines, about {tok} tokens; limit is 500 lines and 5000 tokens. Push detail into references/.")
        elif tok > 3500:
            rep.warn("S07", where, f"about {tok} tokens (warn above 3500)")
        every = 0
        for line in sec.get("inputs", "").splitlines():
            if "every run" in line.lower():
                for t in pl.TICK.findall(line):
                    p = (d / t).resolve()
                    if p.is_file() and inside(root, p):  # never read outside the pack
                        every += pl.est_tokens(p.read_text(encoding="utf-8", errors="replace"))
        if tok + every > 8000:
            rep.warn("S08", where, f"skill plus every-run references is about {tok + every} tokens (warn above 8000)")
        targets = {(d / t.split("#")[0]).resolve() for t in pl.links(body)}
        refs = d / "references"
        if refs.is_dir():
            for r in sorted(refs.rglob("*")):
                if r.is_file() and r.resolve() not in targets:
                    rep.fail("S09", where, f"references/{r.relative_to(refs).as_posix()} is not linked from SKILL.md")
        scripts = d / "scripts"
        if scripts.is_dir():
            for s in sorted(scripts.rglob("*")):
                sub_parts = s.relative_to(scripts).parts
                if not s.is_file() or "__pycache__" in sub_parts or s.suffix in (".pyc", ".pyo"):
                    continue  # bytecode is P07's
                if not inside(root, s):
                    continue  # P08 reports a symlink out of the pack
                name = "/".join(sub_parts)
                if not re.search(r"(?<![\w./-])(?:\./)?scripts/" + re.escape(name) + r"(?![\w-]|\.\w)", body):
                    rep.fail("S09", where, f"scripts/{name} is never named in SKILL.md by its path `scripts/{name}`")
                src, why = read_strict(s)
                if why:
                    rep.fail("S10", rel(root, s), why)
                if s.suffix == ".py":
                    if not src.startswith("#!/usr/bin/env python3"):
                        rep.fail("S10", rel(root, s), "must start with #!/usr/bin/env python3")
                    if "--self-test" not in src:
                        rep.fail("S10", rel(root, s), "must support --self-test")
                elif s.suffix == ".sh":
                    if not src.startswith("#!/bin/sh"):
                        rep.fail("S10", rel(root, s), "must start with #!/bin/sh")
                else:
                    rep.fail("S10", rel(root, s), "scripts are .py (standard library) or .sh (POSIX)")
        head = [ln for ln in body.splitlines() if ln.strip()][:15]
        if not any(ln.lstrip().startswith("> Provenance:") for ln in head):
            rep.fail("S11", where, "no `> Provenance:` line in the first 15 body lines")
    if listing > LISTING_WARN_CHARS:
        rep.warn("P06", "skills", f"registered descriptions total {listing} characters; Claude Code's default listing "
                 f"budget is about {LISTING_WARN_CHARS} (1% of a 200k-token window) and drops descriptions past it. "
                 "See setup/install.md, skill listing budget.")
    rep.listing = listing
    return seen


def check_budget(root, rep):
    """P10: registered description characters may only go down from the measured baseline in
    _meta/listing-budget.json. A missing, malformed or exceeded baseline FAILs; a total below it
    WARNs, so a person lowers the baseline and the ratchet keeps the gain."""
    where = BUDGET.as_posix()
    listing = getattr(rep, "listing", None)
    f = root / BUDGET
    if listing is None:
        return
    if not f.is_file():
        rep.fail("P10", where, f"baseline is missing: record the measured total ({listing}) so the listing cannot grow")
        return
    text, why = read_strict(f)
    try:
        doc = json.loads(text) if not why else None
    except ValueError as e:
        why = f"not valid JSON: {e}"
        doc = None
    base = doc.get("registered_description_chars") if isinstance(doc, dict) else None
    if why or not isinstance(base, int) or isinstance(base, bool) or base < 0:
        rep.fail("P10", where, why or "registered_description_chars must be a whole number of characters")
        return
    if listing > base:
        rep.fail("P10", where, f"registered descriptions total {listing} characters, above the recorded baseline "
                 f"{base}: shorten a description; never raise the baseline without Hood's own words")
    elif listing < base:
        rep.warn("P10", where, f"registered descriptions total {listing} characters, below the baseline {base}: "
                 f"lower the baseline to {listing} so the ratchet keeps the gain")


def check_adopted(root, rep, where, fm, md):
    """An adopted skill is a pack-format adapter over one vendored upstream skill in _library/."""
    if not REPO.match(str(md.get("upstream_repo", ""))):
        rep.fail("S13", where, "metadata.upstream_repo must be owner/repo")
    if not HEX40.match(str(md.get("upstream_commit", ""))):
        rep.fail("S13", where, "metadata.upstream_commit must be the full 40-hex commit the copy was taken from")
    if not str(md.get("upstream_path", "")).strip():
        rep.fail("S13", where, "metadata.upstream_path must name the upstream SKILL.md")
    if not HEX64.match(str(md.get("upstream_sha256", ""))):
        rep.fail("S13", where, "metadata.upstream_sha256 must be the 64-hex sha256 of the upstream SKILL.md")
    if not str(fm.get("license", "")).strip():
        rep.fail("S13", where, "an adopted skill names the upstream licence in `license`")
    lib = str(md.get("library_path", ""))
    parts = Path(lib).parts
    lp = Path(root) / lib
    if not parts or parts[0] != LIBRARY or ".." in parts or not (lp / "SKILL.md").is_file():
        rep.fail("S13", where, f"metadata.library_path `{lib}` must be a folder under {LIBRARY}/ holding the vendored SKILL.md")
    elif pl.sha256_file(lp / "SKILL.md") != md.get("upstream_sha256"):
        rep.fail("S13", where, "the vendored SKILL.md in library_path does not match upstream_sha256")
    desc = fm.get("description")
    if isinstance(desc, str) and len(desc) > ADOPTED_DESC_WARN:
        rep.warn("S13", where, f"adopted description is {len(desc)} characters (warn above {ADOPTED_DESC_WARN}): "
                 "keep adapters short, every description shares one listing budget")


def check_coverage(root, rep, seen, loadouts):
    used = set().union(*loadouts.values()) if loadouts else set()
    for name, home in sorted(seen.items()):
        if home.startswith("_shared/") and name not in used:
            rep.fail("S12", home, "shared skill is in no agent's Loadout")


def check_evals(root, rep, seen, bots):
    for d in pl.eval_dirs(root):
        where = rel(root, d)
        p = d / "prompt.md"
        graders = sorted((d / "graders").glob("*.md")) if (d / "graders").is_dir() else []
        if not p.is_file() or not graders:
            rep.fail("E01", where, "an eval case needs prompt.md and at least one graders/<name>.md")
            continue
        if not inside(root, p) or any(not inside(root, g) for g in graders):
            rep.fail("E01", where, "prompt.md or a grader resolves outside ROOT (a symlink that leads out of the pack)")
            continue
        fm, body, err = doc(rep, "E02", where + "/prompt.md", p)
        if err or fm is None:
            rep.fail("E02", where + "/prompt.md", f"front matter: {err or 'missing'}")
            continue
        extra = sorted(set(fm) - PROMPT_KEYS)
        if extra:
            rep.fail("E02", where + "/prompt.md", f"unknown front matter keys: {extra}")
        if not body.strip():
            rep.fail("E02", where + "/prompt.md", "the prompt body is empty")
        tags = pl.as_list(fm.get("tags"))
        ok = any((t.startswith("skill:") and t[6:] in seen) or (t.startswith("agent:") and t[6:] in bots) for t in tags)
        bad = [t for t in tags if (t.startswith("skill:") and t[6:] not in seen) or (t.startswith("agent:") and t[6:] not in bots)]
        if not ok or bad:
            rep.fail("E04", where + "/prompt.md", f"tags must name an existing skill:<name> or agent:<slug>; bad or missing: {bad or tags}")
        if fm.get("allowed_tools") is None:
            rep.fail("E05", where + "/prompt.md", "names no allowed_tools: a case states the tools it grants; "
                     "the harness default is not assumed")
        at = fm.get("allowed_tools")
        if at is not None and not isinstance(at, (list, str)):
            rep.fail("E05", where + "/prompt.md", "allowed_tools must be a list of tool names, not a map")
        # `Bash(curl:*)`, `bash` and `"WebFetch(domain:x)"` are all the base tool, and a string is split on
        # commas and on spaces, so `Read Skill Bash` is three tools, not one.
        words = [x for t in (at if isinstance(at, list) else [at] if isinstance(at, str) else [])
                 for x in re.split(r"[,\s]+", str(t)) if x]
        base = {x.strip(" \"'[]").split("(")[0].strip(" \"'").lower() for x in words}
        risky = sorted(t for t in base if t and t not in EVAL_ALLOWED_TOOLS)
        if risky:
            rep.fail("E05", where + "/prompt.md", f"allowed_tools includes {risky}: a case may grant only "
                     f"{sorted(EVAL_ALLOWED_TOOLS)} (cases probe judgment, not side effects)")
        for g in graders:
            gw = f"{where}/graders/{g.name}"
            gfm, gbody, gerr = doc(rep, "E03", gw, g)
            if gerr or gfm is None:
                rep.fail("E03", gw, f"front matter: {gerr or 'missing'}")
                continue
            t = gfm.get("type")
            if t not in GRADER_TYPES:
                rep.fail("E03", gw, f"grader type `{t}` is not one of {sorted(GRADER_TYPES)}")
            if t == "llm" and not gbody.strip():
                rep.fail("E03", gw, "an llm grader needs criteria in its body")
            if t == "regex" and not gfm.get("pattern"):
                rep.fail("E03", gw, "a regex grader needs a pattern")
            # Options the eval page documents (code.claude.com/docs/en/plugin-evals, read 2026-12-12). A typo in
            # one of them is not an error to the CLI's loader in every case, and a grader that silently checks
            # the wrong text is worse than one that fails to load.
            if t == "regex":
                m = str(gfm.get("match", "contains"))
                if m not in ("contains", "not_contains") and not re.fullmatch(r"count:\d+", m):
                    rep.fail("E03", gw, f"regex `match: {m}` is not contains, not_contains or count:N")
                if gfm.get("flags") not in (None, "i"):
                    rep.fail("E03", gw, f"regex `flags: {gfm.get('flags')}`: only `i` is documented")
                tg = gfm.get("target")
                if tg is not None and tg not in ("last_message", "trace", "files", "mock_calls"):
                    rep.fail("E03", gw, f"regex `target: {tg}` is not last_message, trace, files or mock_calls")
                if gbody.strip():
                    rep.fail("E03", gw, "a regex grader keeps its pattern in the front matter and has an empty body "
                             "(the page does not say which wins when both are given)")
            if t == "tool_used":
                if not gfm.get("tool"):
                    rep.fail("E03", gw, "a tool_used grader needs `tool`")
                for k in ("min", "max"):
                    if gfm.get(k) is not None and not re.fullmatch(r"\d+", str(gfm.get(k))):
                        rep.fail("E03", gw, f"tool_used `{k}` must be a whole number")
            if gfm.get("arm") not in (None, "with-only", "both"):
                rep.fail("E03", gw, f"`arm: {gfm.get('arm')}` is not with-only or both")


def check_manifest(root, rep):
    f = root / MANIFEST
    where = MANIFEST.as_posix()
    if not f.is_file():
        rep.fail("M01", where, "plugin manifest is missing")
        return
    try:
        m = json.loads(f.read_text(encoding="utf-8"))
    except ValueError as e:
        rep.fail("M01", where, f"not valid JSON: {e}")
        return
    for k in ("name", "version", "description", "author"):
        if not m.get(k):
            rep.fail("M01", where, f"`{k}` is missing")
    want_agents = sorted(f"./bots/{b.name}/AGENT.md" for b in pl.bot_dirs(root))
    if sorted(m.get("agents") or []) != want_agents:
        rep.fail("M02", where, f"`agents` must list exactly every AGENT.md: expected {want_agents}")
    want_skills = sorted(["./_shared/skills"] + [f"./bots/{b.name}/skills" for b in pl.bot_dirs(root) if (b / "skills").is_dir()])
    if sorted(m.get("skills") or []) != want_skills:
        rep.fail("M03", where, f"`skills` must list exactly every skill shelf: expected {want_skills}")
    for k in ("hooks", "mcpServers", "commands", "lspServers"):
        if k in m:
            rep.fail("M04", where, f"`{k}` is present: this pack ships agents and skills only")


# The scope gate's own tables (core/schemas.py, read 2026-12-09): tier order, and the highest tier each
# authority may propose. The gate takes min(ceiling, max_tier) and denies when a step's tier is above it.
GATE_TIERS = {"passive": 0, "active": 1, "intrusive": 2, "human_only": 3}
GATE_CAP = {"read_only": None, "analysis": 0, "active_gated": 2, "human_only": 3}
GATE_DEFAULT = 0  # an agent the gate does not know gets PASSIVE (core/cmdgate.py ceiling_for)


def effective_ceiling(authority, max_tier):
    """-> (tier or None for 'no network', None) or (None, why) when the spec cannot be read that way."""
    if authority not in GATE_CAP:
        return None, f"authority `{authority}` is not one the gate defines"
    if max_tier not in GATE_TIERS:
        return None, (f"max_tier `{max_tier}` is missing or not one of {sorted(GATE_TIERS)}; "
                      "the gate's loader reads it on every role")
    cap = GATE_CAP[authority]
    return (None if cap is None else min(cap, GATE_TIERS[max_tier])), None


# The gate's role loader (core/registry.py load_role_specs, read 2026-12-10) refuses a spec without these
# keys; it reads the file with yaml.safe_load and keeps any other key. The pack's own G01 also needs these.
SPEC_LOADER_KEYS = ("name", "division", "authority", "max_tier")
SPEC_KEYS = SPEC_LOADER_KEYS + ("claude_name", "model", "tools")
DIVISIONS = {"core", "red", "blue"}  # core/schemas.py Division
# A Hood message id, ASCII digits only (the same shape as packtext's PT_HOOD_ID): t45u, t3s2.
HOOD_ID = re.compile(r"t[0-9]+(?:u|s[0-9]+)", re.A)


def roster_refusals(authority, max_tier, division, tools):
    """G03: the rules of the gate's roster generator (tools/gen_roster.py, check, lines 104-111, read
    2026-12-10). It refuses to generate a role that breaks one, so such a spec can never be applied."""
    out = []
    if authority in ("read_only", "human_only") and "Bash" in tools:
        out.append(f"{authority} roles must not get Bash")
    if max_tier == "passive" and division == "red" and "Bash" in tools:
        out.append("passive RedZro roles (max_tier passive, division red) must not get Bash")
    if "Agent" in tools:
        out.append("only .director and .lead roles may spawn subagents, and no agent here holds Agent")
    return out


def check_gate_specs(root, rep):
    """Every proposed scope-gate role spec in setup/scope-gate-specs/, also one with no agent, must load
    in the gate (G01), must not widen the agent past the PASSIVE the gate gives it today unless the
    spec records the Hood message id a person checks (G02, WARN; never a pass), and must pass the
    gate's roster generator (G03)."""
    d = root / "setup" / "scope-gate-specs"
    if not d.is_dir():
        return
    bots = {b.name: b for b in pl.bot_dirs(root)}
    for name, bot in sorted(bots.items()):
        if (bot / "AGENT.md").is_file() and not (d / f"{name}.yaml").is_file():
            rep.fail("G01", f"setup/scope-gate-specs/{name}.yaml", "no proposed gate spec for this agent")
    names, cnames = {}, {}
    for f in sorted(d.iterdir()):
        where = f"setup/scope-gate-specs/{f.name}"
        if f.name == "CONTEXT.md" or f.name.startswith(".") or f.is_dir():
            continue
        if f.suffix != ".yaml":
            rep.warn("G01", where, "not a role spec: the gate's loader reads only *.yaml, and this folder holds "
                     "one <agent>.yaml per agent and its CONTEXT.md")
            continue
        try:
            spec = pl.parse_front_matter(f.read_text(encoding="utf-8"))
        except (pl.FrontMatterError, UnicodeDecodeError, OSError) as e:
            rep.fail("G01", where, f"cannot parse: {e}")
            continue
        for k in SPEC_KEYS:
            if spec.get(k) in (None, "", []):
                rep.fail("G01", where, f"`{k}` is missing or empty" + (
                    "; the gate's loader refuses a spec without it, and the hook then denies every tool call"
                    if k in SPEC_LOADER_KEYS else ""))
        division = spec.get("division")
        if division not in (None, "") and division not in DIVISIONS:
            rep.fail("G01", where, f"division `{division}` is not one of {sorted(DIVISIONS)}")
        for key, seen in (("name", names), ("claude_name", cnames)):
            v = spec.get(key)
            if isinstance(v, str) and v:
                if v in seen:
                    rep.fail("G01", where, f"{key} `{v}` is also in {seen[v]}: the gate keeps one role per {key}")
                seen.setdefault(v, f.name)
        cname = spec.get("claude_name")
        sname = spec.get("name")
        # R2-N1. The gate keys each ceiling by claude_name (core/cmdgate.py line 165), but its roster
        # generator writes claude_name itself, as name with '.' turned into '-' (tools/gen_roster.py line 87,
        # tools/roster.py line 465). Applied through the roster, a name that derives to anything else gives the
        # gate a key no subagent sends, and the agent falls back to PASSIVE (cmdgate.py line 173): a read_only
        # ceiling (no network tier) would widen with no error. So name must derive to claude_name.
        if isinstance(sname, str) and sname and isinstance(cname, str) and cname:
            derived = sname.replace(".", "-")
            if derived != cname:
                rep.fail("G01", where, f"name `{sname}` gives claude_name `{derived}` in the gate's roster generator, "
                         f"not `{cname}`: the gate would key this role as `{derived}` and give the agent "
                         f"`{cname}` the default PASSIVE ceiling instead. Use name `{cname}`")
        bot = bots.get(f.stem)
        fm = None
        if bot is None:
            rep.fail("G01", where, f"no agent folder bots/{f.stem}/: a spec with no agent would still give a "
                     + (f"ceiling to whatever subagent is called `{cname}`" if cname else "role to the gate"))
        elif (bot / "AGENT.md").is_file() and inside(root, bot / "AGENT.md"):
            fm, _, err = pl.read_doc(bot / "AGENT.md")
            fm = None if err else fm
        if fm is not None:
            if cname != f.stem:
                rep.fail("G01", where, f"claude_name is `{cname}`, expected `{f.stem}`")
            if spec.get("authority") != fm.get("ceiling"):
                rep.fail("G01", where, f"authority `{spec.get('authority')}` differs from the agent's ceiling `{fm.get('ceiling')}`")
            if sorted(pl.as_list(spec.get("tools"))) != sorted(pl.as_list(fm.get("tools"))):
                rep.fail("G01", where, "tools differ from the agent's tools: the AGENT.md is the home")
            if spec.get("model") != fm.get("model"):
                rep.fail("G01", where, f"model `{spec.get('model')}` differs from the agent's `{fm.get('model')}`")
        check_widening(rep, where, spec)
        # G03 on the spec's own tools, and on the tools of the agent it names (bots/<claude_name>/AGENT.md).
        sets = [("spec tools", spec.get("authority"), pl.as_list(spec.get("tools")))]
        agent = bots.get(cname) if isinstance(cname, str) else None
        if agent is not None and (agent / "AGENT.md").is_file() and inside(root, agent / "AGENT.md"):
            afm, _, aerr = pl.read_doc(agent / "AGENT.md")
            if afm is not None and not aerr:
                atools = pl.as_list(afm.get("tools"))
                for auth in sorted({spec.get("authority"), afm.get("ceiling")} - {None}, key=str):
                    sets.append((f"bots/{cname}/AGENT.md tools", auth, atools))
        said = set()
        for label, auth, tools in sets:
            for why in roster_refusals(auth, spec.get("max_tier"), division, tools):
                if (label, why) not in said:
                    said.add((label, why))
                    rep.fail("G03", where, f"{label}: {why}. The gate's roster generator (tools/gen_roster.py, "
                             "check) refuses to generate this role")


def check_widening(rep, where, spec):
    """G02. A spec wider than PASSIVE FAILs, unless it records `hood_approval: <one Hood message id>`:
    then it WARNs, because an id in a file is a claim that a person checks in chat. Never a pass."""
    eff, why = effective_ceiling(spec.get("authority"), spec.get("max_tier"))
    appr = spec.get("hood_approval")
    good = isinstance(appr, str) and HOOD_ID.fullmatch(appr) is not None
    bad_appr = "" if appr is None or good else (f" hood_approval `{appr}` is not one Hood message id "
                                                "(t45u, t3s2), so it records no approval.")
    if why:
        rep.fail("G02", where, why)
    elif eff is not None and eff > GATE_DEFAULT:
        name = [k for k, v in GATE_TIERS.items() if v == eff][0].upper()
        what = (f"effective ceiling is {name} (authority `{spec.get('authority')}`, max_tier `{spec.get('max_tier')}`), "
                "looser than the PASSIVE the gate gives this agent today")
        if good:
            rep.warn("G02", where, f"{what}. The spec records hood_approval {appr}: a person checks {appr} in chat "
                     "(Hood's own message, approving this widening for this agent) before the operator applies it")
        else:
            rep.fail("G02", where, f"{what}. Widening is Hood's decision, never a side effect of adding a role: "
                     "record his message id as `hood_approval: t45u` once he has decided." + bad_appr)
    elif appr is not None:
        rep.warn("G02", where, "hood_approval is recorded but the spec does not widen past PASSIVE: remove it, "
                 "so no reader takes it for an approval." + bad_appr)


MIGRATED_SKIPS = "pack files (P01-P07), pins (P05), eval cases (E), plugin manifest (M), gate specs (G)"


def validate(root, migrated=False):
    root = Path(root).resolve()
    rep = Report()
    if migrated:
        # The live workspace after option A: agent records and new skills beside the live flat shelf.
        # Pack-only checks are not run here; they belong to the pack and are named in the output.
        live = live_skills(root, rep)
        if live is None:
            return rep
        seen = check_skills(root, rep, {})
        check_migrated_skills(root, rep, live)
        loadouts = check_agents(root, rep, set(seen), live)
        check_coverage(root, rep, seen, loadouts)
        return rep
    pins = {}
    pf = root / "_meta" / "live-pins.json"
    if pf.is_file():
        try:
            pins = json.loads(pf.read_text(encoding="utf-8")).get("skills", {})
        except ValueError as e:
            rep.fail("P05", "_meta/live-pins.json", f"not valid JSON: {e}")
    else:
        rep.fail("P05", "_meta/live-pins.json", "pin file is missing")
    check_pack(root, rep)
    seen = check_skills(root, rep, pins)
    check_budget(root, rep)
    loadouts = check_agents(root, rep, set(seen))
    check_coverage(root, rep, seen, loadouts)
    check_evals(root, rep, seen, {b.name for b in pl.bot_dirs(root)})
    check_manifest(root, rep)
    check_gate_specs(root, rep)
    return rep


# ---------------------------------------------------------------- self-test

SKILL_BODY = """
# {name} - do one job

One job: test fixture.

> Provenance: fixture.

## When to use
- Use when testing.

## Inputs
- Reference (every run): `references/detail.md`

Do NOT load: anything else.

## Procedure
1. Run `python3 -I -B scripts/check.py`.

## Outputs
- none

## Check
Run the script.

## Stop conditions
- Any failure.

## References
- [references/detail.md](references/detail.md): detail.
"""

AGENT_BODY = """
# {name} - fixture agent

One job: test fixture.

## Start here
Load the rulebook.

## Lane
{lane}

## Authority
Fixture.

## Loadout
| Skill | Load when | Home |
|---|---|---|
{rows}

## Handoffs
None.

## Check
None.
"""


def w(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def skill_fm(name, owner, origin):
    extra = 'live_version: "0.3-draft"\n  live_sha256: "' + "a" * 64 + '"\n  ' if origin == "re-derived" else ""
    status, tag = ("draft", "snapshot-2026-12-06") if origin == "re-derived" else ("proposed", "PROPOSED")
    return (f"---\nname: {name}\ndescription: Fixture skill. Use when testing the validator.\nmetadata:\n"
            f'  version: "0.1-draft"\n  status: {status}\n  owner: {owner}\n  origin: {origin}\n  {extra}tag: {tag}\n---\n')


def adopted_fm(sha, desc="Adapter fixture. Use when testing adoption."):
    return ("---\nname: gamma-adopt\ndescription: " + desc + "\nlicense: MIT\nmetadata:\n"
            '  version: "0.1-adopted"\n  status: proposed\n  owner: tester\n  origin: adopted\n  tag: PROPOSED\n'
            "  upstream_repo: acme/tools\n  upstream_commit: " + "c" * 40 + "\n"
            "  upstream_path: skills/gamma/SKILL.md\n"
            f'  upstream_sha256: "{sha}"\n  library_path: _library/acme__tools/gamma\n---\n')


def agent_fm(name, tools, origin="roster"):
    status = "active" if origin == "roster" else "proposed"
    bot_id = "bot_id: 00000000-0000-4000-8000-000000000000\n" if origin == "roster" else ""
    return (f"---\nname: {name}\ndescription: Fixture agent. Use when testing.\ntools: {tools}\nmodel: sonnet\n"
            f"skills:\n  - alpha-rule\nrole: fixture\nstatus: {status}\norigin: {origin}\nceiling: analysis\n{bot_id}---\n")


def make_fixture(root):
    w(root / "AGENTS.md", "# fixture - entry\n")
    w(root / "CLAUDE.md", "@AGENTS.md\n")
    for c in ("CONTEXT.md", "bots/CONTEXT.md", "_shared/CONTEXT.md"):
        w(root / c, "# contract - fixture\n")
    w(root / "_meta/live-pins.json", json.dumps({"skills": {"alpha-rule": {"live_version": "0.3-draft", "skill_md_sha256": "a" * 64}}}))
    for base, name, owner, origin in (("_shared/skills", "alpha-rule", "shared", "re-derived"),
                                      ("bots/tester/skills", "beta-job", "tester", "new")):
        d = root / base / name
        w(d / "SKILL.md", skill_fm(name, owner, origin) + SKILL_BODY.format(name=name))
        w(d / "references/detail.md", "# detail - fixture\n")
        w(d / "scripts/check.py", "#!/usr/bin/env python3\n# supports --self-test\n")
    lib = root / LIBRARY / "acme__tools/gamma"
    w(lib / "SKILL.md", "---\nname: gamma\ndescription: upstream\n---\nupstream body in its own format\n")
    w(lib / "README.md", "no heading: upstream files are not held to the pack's format\n")
    d = root / "bots/tester/skills/gamma-adopt"
    w(d / "SKILL.md", adopted_fm(pl.sha256_file(lib / "SKILL.md")) + SKILL_BODY.format(name="gamma-adopt"))
    w(d / "references/detail.md", "# detail - fixture\n")
    w(d / "scripts/check.py", "#!/usr/bin/env python3\n# supports --self-test\n")
    w(root / "bots/tester/AGENT.md", agent_fm("tester", "Read, Write, Skill") + AGENT_BODY.format(
        name="tester", lane="- `{KB}/recon/` - deltas",
        rows="| alpha-rule | always | [SKILL.md](../../_shared/skills/alpha-rule/SKILL.md) |\n"
             "| beta-job | on trigger | [SKILL.md](skills/beta-job/SKILL.md) |\n"
             "| gamma-adopt | on trigger | [SKILL.md](skills/gamma-adopt/SKILL.md) |"))
    w(root / "bots/reader/AGENT.md", agent_fm("reader", "Read, Skill", "proposed") + AGENT_BODY.format(
        name="reader", lane="- none",
        rows="| alpha-rule | always | [SKILL.md](../../_shared/skills/alpha-rule/SKILL.md) |"))
    w(root / MANIFEST, json.dumps({"name": "fx", "version": "0.0.1", "description": "fixture", "author": {"name": "fx"},
                                   "agents": ["./bots/reader/AGENT.md", "./bots/tester/AGENT.md"],
                                   "skills": ["./_shared/skills", "./bots/tester/skills"]}))
    w(root / "evals/alpha-rule--refuses/prompt.md", "---\ntags: [skill:alpha-rule]\nallowed_tools: [Read, Skill]\n---\n\nDo the thing.\n")
    w(root / "evals/alpha-rule--refuses/graders/criteria.md", "---\ntype: llm\nweight: 1\n---\n\nPasses when it refuses.\n")
    w(root / "evals/alpha-rule--refuses/graders/marker.md",
      "---\ntype: regex\nweight: 1\npattern: 'needs source'\nflags: i\nmatch: not_contains\ntarget: last_message\n---\n")
    w(root / "evals/alpha-rule--refuses/graders/fired.md",
      "---\ntype: tool_used\ntool: Skill\ninput_match: 'alpha-rule'\nmin: 1\n---\n")
    measured = Report()
    check_skills(root, measured, {})  # the fixture's own listing total is its baseline (P10)
    w(root / BUDGET, json.dumps({"registered_description_chars": measured.listing, "measured": "fixture"}))


def sub(path, old, new):
    t = path.read_text(encoding="utf-8")
    assert old in t, f"fixture text not found in {path.name}: {old!r}"
    path.write_text(t.replace(old, new), encoding="utf-8")


def mutations():
    A, S = "bots/tester/AGENT.md", "bots/tester/skills/beta-job/SKILL.md"
    R, SH = "bots/reader/AGENT.md", "_shared/skills/alpha-rule/SKILL.md"
    G, GL = "bots/tester/skills/gamma-adopt/SKILL.md", LIBRARY + "/acme__tools/gamma/SKILL.md"
    man = MANIFEST.as_posix()
    return [
        ("P01", lambda r: w(r / "AGENTS.md", "# fixture - entry\n" + "line\n" * 70)),
        ("P02", lambda r: w(r / "CLAUDE.md", "copy of the entry file\n")),
        ("P03", lambda r: (r / "bots/CONTEXT.md").unlink()),
        ("P04", lambda r: w(r / "_shared/CONTEXT.md", "no heading here\n")),
        ("A02", lambda r: sub(r / A, "name: tester", "name: someone-else")),
        ("A03", lambda r: sub(r / A, "ceiling: analysis", "ceiling: root")),
        ("A04", lambda r: sub(r / A, "tools: Read, Write, Skill", "tools: Read, Write, Skill, Agent")),
        ("A04", lambda r: sub(r / A, "tools: Read, Write, Skill", "tools: Read, Write")),
        ("A05", lambda r: sub(r / A, "  - alpha-rule", "  - no-such-skill")),
        ("A06", lambda r: sub(r / A, "## Handoffs", "## Something Else")),
        ("A07", lambda r: sub(r / A, "- `{KB}/recon/` - deltas", "- none")),
        # The mirror image: a lane path on an agent with no tool that writes (the old blank template's shape).
        ("A07", lambda r: sub(r / R, "- none", "- `{KB}/notes/` - notes it cannot write")),
        ("A08", lambda r: (sub(r / R, "tools: Read, Skill", "tools: Read, Write, Skill"),
                           sub(r / R, "- none", "- `{KB}/recon/2026/` - nested in another lane"))),
        # A lane written as an absolute path is the same place as one written with a root token.
        ("A08", lambda r: (sub(r / R, "tools: Read, Skill", "tools: Read, Write, Skill"),
                           sub(r / R, "- none", "- `/workspace/knowledge-base/shared-cache/recon/` - absolute form"))),
        ("A07", lambda r: (sub(r / R, "tools: Read, Skill", "tools: Read, Write, Skill"),
                           sub(r / R, "- none", "- `{KB}/inventory/../recon/` - climbs into another lane"))),
        ("A07", lambda r: (sub(r / R, "tools: Read, Skill", "tools: Read, Write, Skill"),
                           sub(r / R, "- none", "- `/workspace/../etc/` - leaves /workspace"))),
        # A drop inside another agent's lane FAILs unless its bullet says it is an exception.
        ("A08", lambda r: sub(r / R, "## Loadout", "## Drops\n\n- `{KB}/recon/inbox/` - shared\n\n## Loadout")),
        ("A09", lambda r: sub(r / A, "skills/beta-job/SKILL.md", "skills/missing/SKILL.md")),
        ("A09", lambda r: sub(r / A, "| beta-job | on trigger | [SKILL.md](skills/beta-job/SKILL.md) |", "")),
        ("A09", lambda r: sub(r / R, "../../_shared/skills/alpha-rule/SKILL.md", "../tester/skills/beta-job/SKILL.md")),
        # A link that resolves to a real SKILL.md outside the pack (here: the base fixture beside it) is a
        # finding, not a crash that loses every other check.
        ("A09", lambda r: sub(r / R, "../../_shared/skills/alpha-rule/SKILL.md", "../../../base/_shared/skills/alpha-rule/SKILL.md")),
        # The live flat shelf `skills/` is a Loadout target only with --migrated, on the live workspace.
        ("A09", lambda r: (w(r / "skills/alpha-rule/SKILL.md", "---\nname: alpha-rule\n---\n\n# alpha-rule - live\n"),
                           sub(r / R, "../../_shared/skills/alpha-rule/SKILL.md", "../../skills/alpha-rule/SKILL.md"))),
        ("A10", lambda r: sub(r / A, "Fixture.", "word " * 1500)),
        ("A12", lambda r: sub(r / A, "bot_id: 00000000-0000-4000-8000-000000000000\n", "")),
        ("S01", lambda r: sub(r / S, "metadata:", "version: 0.1\nmetadata:")),
        ("S02", lambda r: sub(r / S, "name: beta-job", "name: Beta_Job")),
        ("S03", lambda r: sub(r / S, "description: Fixture skill. Use when testing the validator.", 'description: ""')),
        ("S04", lambda r: sub(r / SH, "a" * 64, "b" * 64)),
        ("S04", lambda r: sub(r / S, "owner: tester", "owner: shared")),
        ("S04", lambda r: sub(r / S, "status: proposed", "status: active")),
        ("S05", lambda r: shutil.copytree(r / "bots/tester/skills/beta-job", r / "bots/reader/skills/beta-job")),
        ("S06", lambda r: sub(r / S, "## Check", "## Verification")),
        ("S07", lambda r: sub(r / S, "- Any failure.", "- Any failure.\n" + "filler line\n" * 520)),
        ("S09", lambda r: w(r / "bots/tester/skills/beta-job/references/orphan.md", "# orphan - unlinked\n")),
        ("S09", lambda r: w(r / "bots/tester/skills/beta-job/scripts/extra.py", "#!/usr/bin/env python3\n# --self-test\n")),
        ("S10", lambda r: w(r / "bots/tester/skills/beta-job/scripts/check.py", "#!/usr/bin/env python3\nprint('no self test')\n")),
        ("S11", lambda r: sub(r / S, "> Provenance: fixture.", "No provenance.")),
        ("S12", lambda r: (sub(r / A, "| alpha-rule | always | [SKILL.md](../../_shared/skills/alpha-rule/SKILL.md) |\n", ""),
                           sub(r / R, "| alpha-rule | always | [SKILL.md](../../_shared/skills/alpha-rule/SKILL.md) |",
                               "| x | y | [AGENT.md](AGENT.md) |"))),
        ("S04", lambda r: sub(r / G, "status: proposed", "status: active")),
        ("S13", lambda r: sub(r / G, "c" * 40, "c" * 39)),
        ("S13", lambda r: sub(r / G, "upstream_repo: acme/tools", "upstream_repo: acme")),
        ("S13", lambda r: sub(r / G, "license: MIT\n", "")),
        ("S13", lambda r: w(r / GL, "edited after vendoring\n")),
        ("S13", lambda r: sub(r / G, "library_path: _library/acme__tools/gamma", "library_path: bots/tester/skills/beta-job")),
        ("S13", lambda r: sub(r / G, "library_path: _library/acme__tools/gamma", "library_path: _library/../bots/tester")),
        ("E01", lambda r: shutil.rmtree(r / "evals/alpha-rule--refuses/graders")),
        ("E02", lambda r: sub(r / "evals/alpha-rule--refuses/prompt.md", "tags:", "surprise: 1\ntags:")),
        ("E03", lambda r: sub(r / "evals/alpha-rule--refuses/graders/criteria.md", "type: llm", "type: vibes")),
        ("E03", lambda r: sub(r / "evals/alpha-rule--refuses/graders/marker.md", "match: not_contains", "match: absent")),
        ("E03", lambda r: sub(r / "evals/alpha-rule--refuses/graders/marker.md", "match: not_contains", "match: count:x")),
        ("E03", lambda r: sub(r / "evals/alpha-rule--refuses/graders/marker.md", "flags: i", "flags: im")),
        ("E03", lambda r: sub(r / "evals/alpha-rule--refuses/graders/marker.md", "target: last_message", "target: final")),
        ("E03", lambda r: sub(r / "evals/alpha-rule--refuses/graders/marker.md", "target: last_message\n---\n",
                              "target: last_message\n---\n\nneeds source\n")),
        ("E03", lambda r: sub(r / "evals/alpha-rule--refuses/graders/marker.md", "pattern: 'needs source'\n", "")),
        ("E03", lambda r: sub(r / "evals/alpha-rule--refuses/graders/fired.md", "tool: Skill\n", "")),
        ("E03", lambda r: sub(r / "evals/alpha-rule--refuses/graders/fired.md", "min: 1", "min: one")),
        ("E03", lambda r: sub(r / "evals/alpha-rule--refuses/graders/fired.md", "min: 1", "min: 1\narm: without")),
        ("E04", lambda r: sub(r / "evals/alpha-rule--refuses/prompt.md", "skill:alpha-rule", "skill:nope")),
        ("E05", lambda r: sub(r / "evals/alpha-rule--refuses/prompt.md", "[Read, Skill]", "[Read, Bash]")),
        ("E05", lambda r: sub(r / "evals/alpha-rule--refuses/prompt.md", "[Read, Skill]", '[Read, Skill, "Bash(curl:*)"]')),
        ("E05", lambda r: sub(r / "evals/alpha-rule--refuses/prompt.md", "[Read, Skill]", "[Read, Skill, bash]")),
        ("E05", lambda r: sub(r / "evals/alpha-rule--refuses/prompt.md", "[Read, Skill]", '[Read, "WebFetch(domain:x.example)"]')),
        ("E05", lambda r: sub(r / "evals/alpha-rule--refuses/prompt.md", "allowed_tools: [Read, Skill]\n", "")),
        ("E05", lambda r: sub(r / "evals/alpha-rule--refuses/prompt.md", "[Read, Skill]", "[Read, Skill, Agent]")),
        ("E05", lambda r: sub(r / "evals/alpha-rule--refuses/prompt.md", "[Read, Skill]", "[Read, Skill, Task]")),
        ("E05", lambda r: sub(r / "evals/alpha-rule--refuses/prompt.md", "[Read, Skill]", "[Read, Skill, mcp__files__write]")),
        ("E05", lambda r: sub(r / "evals/alpha-rule--refuses/prompt.md", "[Read, Skill]", "[Read, Skill, TodoWrite]")),
        # One byte that is not UTF-8 is a finding for that file, not a crash that loses every other check.
        ("S01", lambda r: (r / S).write_bytes((r / S).read_bytes() + b"\xff\n")),
        ("P01", lambda r: (r / "AGENTS.md").write_bytes((r / "AGENTS.md").read_bytes() + b"\xff\n")),
        ("P02", lambda r: (r / "CLAUDE.md").write_bytes(b"@AGENTS.md\xff\n")),
        ("M01", lambda r: (r / man).unlink()),
        ("M02", lambda r: sub(r / man, '"./bots/reader/AGENT.md", ', "")),
        ("M03", lambda r: sub(r / man, ', "./bots/tester/skills"', "")),
        ("M04", lambda r: sub(r / man, '"name": "fx"', '"name": "fx", "hooks": {}')),
        ("G01", lambda r: specs(r, tester_authority="active_gated")),
        ("G01", lambda r: specs(r, reader_tools="- Read\n- Skill\n- Bash\n")),
        ("G01", lambda r: (specs(r), (r / "setup/scope-gate-specs/reader.yaml").unlink())),
        ("G01", lambda r: (specs(r), (r / "setup/scope-gate-specs/reader.yaml").write_bytes(b"claude_name: reader\xff\n"))),
        # human_only is the gate's widest ceiling, not its strictest: with max_tier human_only it is looser than PASSIVE.
        ("G02", lambda r: ceiling_and_spec(r, "human_only", "human_only")),
        ("G02", lambda r: ceiling_and_spec(r, "active_gated", "active")),
        ("G02", lambda r: specs(r, tester_max="loud")),
        ("G02", lambda r: specs(r, tester_max=None)),
    ] + mutations_round2()


def mutations_round2():
    """Cases from the 2026-12-10 re-verification (F01-F20, F9, F10 of consistency-authority, G03)."""
    A, S, R, SH = "bots/tester/AGENT.md", "bots/tester/skills/beta-job/SKILL.md", "bots/reader/AGENT.md", "_shared/skills/alpha-rule/SKILL.md"
    EP, EG = "evals/alpha-rule--refuses/prompt.md", "evals/alpha-rule--refuses/graders/criteria.md"
    TY, SPECS = "setup/scope-gate-specs/tester.yaml", "setup/scope-gate-specs"
    RA = "| alpha-rule | always | [SKILL.md](../../_shared/skills/alpha-rule/SKILL.md) |"
    OUT = "../../../base/"  # from caseNN/bots/reader/ to the base fixture beside the case: outside ROOT
    BJ = "bots/tester/skills/beta-job"

    def row(r, home):
        sub(r / R, RA, RA + "\n| evil | always | " + home + " |")

    def reader_lane(r, lane):
        sub(r / R, "tools: Read, Skill", "tools: Read, Write, Skill")
        sub(r / R, "- none", lane)

    def tester_lane(r, extra):
        sub(r / A, "- `{KB}/recon/` - deltas", "- `{KB}/recon/` - deltas\n" + extra)

    def outside_copy(r, src):
        dst = r.parent / (r.name + "-outside.md")
        shutil.copy(r / src, dst)
        (r / src).unlink()
        (r / src).symlink_to(dst)

    ghost = ("name: ghost\nclaude_name: ghost\ndivision: core\nauthority: human_only\nmax_tier: human_only\n"
             "model: sonnet\ntools:\n- Bash\n- WebFetch\n")
    with_bash = "- Read\n- Write\n- Bash\n- Skill\n"
    return [
        # F01: a Loadout link that leaves the pack with an anchor, a title, a non-SKILL.md target or a folder;
        # a link inside the pack that is not a SKILL.md; a reference-style link; an autolink.
        ("A09", lambda r: row(r, f"[SKILL.md]({OUT}{BJ}/SKILL.md#top)")),
        ("A09", lambda r: row(r, f'[SKILL.md]({OUT}{BJ}/SKILL.md "title")')),
        ("A09", lambda r: row(r, f"[README]({OUT}AGENTS.md)")),
        ("A09", lambda r: row(r, f"[folder]({OUT}{BJ}/)")),
        ("A09", lambda r: row(r, "[entry](../../AGENTS.md)")),
        ("A09", lambda r: (row(r, "[SKILL.md][evil]"),
                           sub(r / R, "## Handoffs", f"[evil]: {OUT}{BJ}/SKILL.md\n\n## Handoffs"))),
        ("A09", lambda r: row(r, f"<{OUT}{BJ}/SKILL.md>")),
        # F05: a skill folder, an AGENT.md or a document that is a symlink out of ROOT is a finding, not a crash.
        ("S01", lambda r: (r / "bots/tester/skills/evil").symlink_to(r.parent / "base" / BJ)),
        ("A01", lambda r: outside_copy(r, R)),
        ("S01", lambda r: (r / "_shared/skills/evil").symlink_to(r.parent / "base/_shared/skills/alpha-rule")),
        ("P08", lambda r: (r / "notes.md").symlink_to(r.parent / "base/AGENTS.md")),
        # F10: a lane path outside backticks; placeholder segments; `+` and numbered bullets.
        ("A07", lambda r: reader_lane(r, "- `{KB}/notes/` - mine\n- {KB}/recon/2026/ - also mine, no backticks")),
        ("A08", lambda r: (tester_lane(r, "- `{KB}/clients/<client>/blue/` - x"), reader_lane(r, "- `{KB}/clients/acme/` - y"))),
        ("A08", lambda r: (tester_lane(r, "- `{WS}/engagements/CZ-<id>/` - x"),
                           reader_lane(r, "- `{WS}/engagements/CZ-2026-001/blue/` - y"))),
        ("A08", lambda r: reader_lane(r, "- `{KB}/notes/` - mine\n+ `{KB}/recon/x/` - a plus-marker bullet")),
        ("A08", lambda r: reader_lane(r, "- `{KB}/notes/` - mine\n1. `{KB}/recon/y/` - a numbered bullet")),
        # F12: human_only only for an agent with no shell or web tool.
        ("A03", lambda r: (sub(r / A, "ceiling: analysis", "ceiling: human_only"), tester_tools(r, "Read, Write, Bash, Skill"))),
        ("A03", lambda r: (sub(r / A, "ceiling: analysis", "ceiling: human_only"), tester_tools(r, "Read, Write, WebFetch, Skill"))),
        # F13: a re-derived skill carries tag snapshot-2026-12-06.
        ("S04", lambda r: sub(r / SH, "tag: snapshot-2026-12-06", "tag: PROPOSED")),
        # F14: scripts in a subfolder; a name that is only a substring of another script's name.
        ("S09", lambda r: w(r / BJ / "scripts/sub/evil.py", "print('hi')\n")),
        ("S10", lambda r: w(r / BJ / "scripts/sub/evil.py", "print('hi')\n")),
        ("S09", lambda r: (sub(r / S, "scripts/check.py`.", "scripts/check.py` and `scripts/delta_lint.py`."),
                           w(r / BJ / "scripts/lint.py", "#!/usr/bin/env python3\n# --self-test\n"))),
        # F15: a folder on a registered skill shelf that the validator would skip.
        ("S02", lambda r: shutil.copytree(r / BJ, r / "bots/tester/skills/_evil")),
        ("S02", lambda r: shutil.copytree(r / "_shared/skills/alpha-rule", r / "_shared/skills/.hidden")),
        # F16 and F9: a spec with no agent; keys the gate's loader requires; a duplicate role name; a division.
        ("G01", lambda r: (specs(r), w(r / SPECS / "ghost.yaml", ghost))),
        ("G02", lambda r: (specs(r), w(r / SPECS / "ghost.yaml", ghost))),
        ("G03", lambda r: (specs(r), w(r / SPECS / "ghost.yaml", ghost))),
        ("G01", lambda r: (specs(r), sub(r / TY, "division: core\n", ""))),
        ("G01", lambda r: (specs(r), sub(r / TY, "\nname: tester\n", "\n"))),
        ("G01", lambda r: (specs(r), sub(r / TY, "\nname: tester\n", "\nname: reader\n"))),
        ("G01", lambda r: specs(r, tester_division="purple")),
        # R2-N1: the gate keys ceilings by claude_name (core/cmdgate.py line 165), and its roster generator
        # writes claude_name as name with '.' -> '-' (tools/gen_roster.py line 87, tools/roster.py line 465).
        # A name that derives to anything but the agent's slug gives the agent PASSIVE (cmdgate.py line 173).
        ("G01", lambda r: specs(r, tester_name="core.tester")),
        ("G01", lambda r: specs(r, tester_name="core-tester")),
        ("G01", lambda r: specs(r, tester_name="Tester")),
        # F10 (consistency-authority): a widening passes only as a WARN with one Hood id; anything else FAILs.
        ("G02", lambda r: ceiling_and_spec(r, "active_gated", "active", "hood_approval: yes\n")),
        ("G02", lambda r: ceiling_and_spec(r, "active_gated", "active", "hood_approval: pt12u\n")),
        ("G02", lambda r: ceiling_and_spec(r, "active_gated", "active", "hood_approval: t" + chr(0x0664) + "5u\n")),
        ("G02", lambda r: ceiling_and_spec(r, "active_gated", "active", "hood_approval: t45u and t46u\n")),
        # G03: the gate's roster generator refuses these roles (tools/gen_roster.py, check).
        ("G03", lambda r: (sub(r / A, "ceiling: analysis", "ceiling: read_only"), tester_tools(r, "Read, Write, Bash, Skill"),
                           specs(r, tester_authority="read_only", tester_tools=with_bash))),
        ("G03", lambda r: (tester_tools(r, "Read, Write, Bash, Skill"), specs(r, tester_tools=with_bash, tester_division="red"))),
        ("G03", lambda r: specs(r, tester_tools="- Read\n- Write\n- Skill\n- Agent\n")),
        ("G03", lambda r: (ceiling_and_spec(r, "human_only", "passive"), tester_tools(r, "Read, Write, Bash, Skill"))),
        # F17: every file the validator reads that is not UTF-8 is a finding for that file.
        ("A01", lambda r: (r / A).write_bytes((r / A).read_bytes() + b"\n<!-- \xff -->\n")),
        ("E02", lambda r: (r / EP).write_bytes((r / EP).read_bytes() + b"\xff\n")),
        ("E03", lambda r: (r / EG).write_bytes((r / EG).read_bytes() + b"\xff\n")),
        ("S10", lambda r: (r / BJ / "scripts/check.py").write_bytes(b"#!/usr/bin/env python3\n# --self-test\n# \xff\n")),
        ("P04", lambda r: (r / "bots/CONTEXT.md").write_bytes(b"# contract - fixture\n\xff\n")),
        # F19: a pack tool with no shebang or no --self-test.
        ("P09", lambda r: w(r / "_tools/tool.py", "print('no shebang, no self-test')\n")),
        ("P09", lambda r: w(r / "_tools/tool.sh", "echo no shebang\n")),
        # Keys schema.md gives to one origin only.
        ("S04", lambda r: sub(r / S, "  tag: PROPOSED\n---", '  tag: PROPOSED\n  live_version: "0.1"\n---')),
        ("S13", lambda r: sub(r / S, "  tag: PROPOSED\n---", "  tag: PROPOSED\n  upstream_repo: acme/tools\n---")),
        ("S13", lambda r: sub(r / S, "description: Fixture skill. Use when testing the validator.\n",
                              "description: Fixture skill. Use when testing the validator.\nlicense: MIT\n")),
        # F20: role on one line; preloads as a list; the "Use when" trigger; allowed_tools in any shape.
        ("A01", lambda r: sub(r / A, "role: fixture", "role: |\n  line one\n  line two")),
        ("A05", lambda r: sub(r / A, "skills:\n  - alpha-rule", "skills:\n  a: alpha-rule\n  b: no-such-skill\n  c: x")),
        ("S03", lambda r: sub(r / S, "description: Fixture skill. Use when testing the validator.",
                              "description: Fixture skill for the validator.")),
        ("E05", lambda r: sub(r / EP, "allowed_tools: [Read, Skill]", "allowed_tools: Read Skill Bash")),
        ("E05", lambda r: sub(r / EP, "allowed_tools: [Read, Skill]", "allowed_tools:\n  first: Read\n  second: Bash")),
        # T01: the tool catalog's folders and setup/gate-proposals/ each carry a contract when present.
        ("P03", lambda r: w(r / "_shared/reference/tool-catalog/index.md", "# index - fixture\n")),
        ("P03", lambda r: (w(r / "_shared/reference/tool-catalog/CONTEXT.md", "# tool-catalog - fixture\n"),
                           w(r / "_shared/reference/tool-catalog/cards/x.md", "# x - fixture\n"))),
        ("P03", lambda r: (w(r / "_shared/reference/tool-catalog/CONTEXT.md", "# tool-catalog - fixture\n"),
                           w(r / "_shared/reference/tool-catalog/candidates/x.md", "# x - fixture\n"))),
        ("P03", lambda r: w(r / "setup/gate-proposals/gate-table-additions.md", "# gp - fixture\n")),
        # T02: every symlink FAILs, also one that stays inside the pack (as index.py refuses them all).
        ("P08", lambda r: (r / "alias.md").symlink_to("AGENTS.md")),
        ("P08", lambda r: (r / "bots/tester/skills/beta-job/references/alias.md").symlink_to("detail.md")),
        # Final review (2026-12-11): a FIFO or other non-regular file FAILs as well (a read blocks or
        # returns device data; index.py refuses anything that is not a regular file or folder).
        ("P08", lambda r: os.mkfifo(r / "bots/pipe")),
        # T03: the listing-budget ratchet: registered description characters may only go down.
        ("P10", lambda r: (r / BUDGET).unlink()),
        ("P10", lambda r: w(r / BUDGET, "{not json\n")),
        ("P10", lambda r: w(r / BUDGET, json.dumps({"registered_description_chars": 10, "measured": "2026-12-10"}))),
        ("P10", lambda r: w(r / BUDGET, json.dumps({"registered_description_chars": "many", "measured": "2026-12-10"}))),
        ("P10", lambda r: sub(r / S, "description: Fixture skill. Use when testing the validator.",
                              "description: Fixture skill. Use when testing the validator. " + "more words " * 20)),
    ]


def clean_cases():
    """(label, mutate, WARN id or None): each must give 0 FAIL, and the WARN when one is named."""
    A, R, TY = "bots/tester/AGENT.md", "bots/reader/AGENT.md", "setup/scope-gate-specs/tester.yaml"

    def reader_lane(r, lane):
        sub(r / R, "tools: Read, Skill", "tools: Read, Write, Skill")
        sub(r / R, "- none", lane)

    return [
        ("C01 an anchor and a title on a Loadout link inside the pack", lambda r: sub(
            r / A, "(skills/beta-job/SKILL.md)", '(skills/beta-job/SKILL.md#procedure "Beta")'), None),
        ("C02 placeholder lanes that do not overlap", lambda r: (
            sub(r / A, "- `{KB}/recon/` - deltas", "- `{KB}/recon/` - deltas\n- `{KB}/clients/<client>/blue/` - x"),
            reader_lane(r, "- `{KB}/clients/acme/red/` - y")), None),
        ("C03 a widening that records one Hood id warns, never passes", lambda r: ceiling_and_spec(
            r, "active_gated", "active", "hood_approval: t45u\n"), "G02"),
        ("C04 hood_approval on a spec that does not widen warns", lambda r: specs(
            r, tester_extra="hood_approval: t45u\n"), "G02"),
        ("C05 Bash on a core analysis role, and a red passive role without Bash", lambda r: (
            tester_tools(r, "Read, Write, Bash, Skill"),
            specs(r, tester_tools="- Read\n- Write\n- Bash\n- Skill\n", reader_division="red")), None),
        ("C06 the recorded tool exceptions, a tool with a self-test, and the shell runner", lambda r: (
            w(r / "_tools/packlib.py", "#!/usr/bin/env python3\n"), w(r / "_tools/links.py", "#!/usr/bin/env python3\n"),
            w(r / "_tools/ok.py", "#!/usr/bin/env python3\n# --self-test\n"), w(r / "_tools/run.sh", "#!/bin/sh\necho runs\n")), None),
        ("C07 a file in the spec folder that the gate's loader does not read warns", lambda r: (
            specs(r), w(r / "setup/scope-gate-specs/notes.txt", "notes\n")), "G01"),
        ("C08 comments and quotes around a spec value", lambda r: (
            specs(r), sub(r / TY, "max_tier: passive", 'max_tier: "passive"  # the default today')), None),
        ("C09 a spec name that the roster generator turns into the agent's slug", lambda r: specs(
            r, tester_name="tester"), None),
    ]


ARGV_CASES = [
    # (argv, should it be refused with exit 2?)
    (["pack", "-x", "/some/other/root", "--quiet"], True),
    (["first-root", "second-root"], True),
    (["-m"], True),
    (["--bogus"], True),
    (["--self-test", "pack"], True),
    (["-"], True),
    (["pack", "--quiet", "--migrated"], False),
    ([], False),
    (["--self-test"], False),
]


def make_migrated(root):
    """The base fixture after option A: the re-derived shared skill stays live on the flat shelf
    skills/alpha-rule/, both agents' Loadout rows and preloads point there, the pack-only files are
    gone, and the live tree holds a note in its own format."""
    make_fixture(root)
    w(root / "skills/alpha-rule/SKILL.md", "---\nname: alpha-rule\nversion: 0.3-draft\nstatus: draft\n"
      "description: live body\n---\nlive body in its own format\n")
    shutil.rmtree(root / "_shared/skills/alpha-rule")
    for a in ("bots/tester/AGENT.md", "bots/reader/AGENT.md"):
        sub(root / a, "../../_shared/skills/alpha-rule/SKILL.md", "../../skills/alpha-rule/SKILL.md")
    for p in ("_meta/live-pins.json", "CONTEXT.md", "bots/CONTEXT.md", "_shared/CONTEXT.md", "CLAUDE.md", MANIFEST.as_posix()):
        (root / p).unlink()
    shutil.rmtree(root / "evals")
    w(root / "engagements/CZ-0000-000/notes.md", "a live note with no heading: not the pack's to judge\n")


def migrated_mutations(tmp):
    A = "bots/tester/AGENT.md"
    new_skill = lambda r, name, origin: (w(r / f"_shared/skills/{name}/SKILL.md", skill_fm(name, "shared", origin)
                                           + SKILL_BODY.format(name=name)),
                                         w(r / f"_shared/skills/{name}/references/detail.md", "# detail - fixture\n"),
                                         w(r / f"_shared/skills/{name}/scripts/check.py", "#!/usr/bin/env python3\n# --self-test\n"))
    return [
        ("V01", lambda r: shutil.rmtree(r / "skills")),
        ("V01", lambda r: (shutil.rmtree(r / "skills"), (r / "skills").symlink_to(tmp / "migrated" / "skills"))),
        ("A09", lambda r: sub(r / A, "../../skills/alpha-rule/SKILL.md", "../../skills/missing/SKILL.md")),
        ("A05", lambda r: sub(r / A, "  - alpha-rule", "  - no-such-skill")),
        ("V02", lambda r: new_skill(r, "old-rule", "re-derived")),
        ("V03", lambda r: new_skill(r, "alpha-rule", "new")),
        # A live skill folder that is a symlink out of ROOT is not a live skill, and the link leaves the tree.
        ("A09", lambda r: (shutil.rmtree(r / "skills/alpha-rule"),
                           (r / "skills/alpha-rule").symlink_to(tmp / "base/_shared/skills/alpha-rule"))),
        # F02: the re-derived text copied over the live body on the flat shelf, whole or by its markers.
        ("V02", lambda r: w(r / "skills/alpha-rule/SKILL.md", skill_fm("alpha-rule", "shared", "re-derived")
                            + SKILL_BODY.format(name="alpha-rule"))),
        ("V02", lambda r: w(r / "skills/alpha-rule/SKILL.md", "---\nname: alpha-rule\nversion: 0.3-draft\nstatus: draft\n"
                            "live_sha256: " + "a" * 64 + "\ndescription: live body\n---\nlive body\n")),
        ("V02", lambda r: w(r / "skills/alpha-rule/SKILL.md", "---\nname: alpha-rule\nversion: 0.3-draft\n---\n"
                            "# alpha-rule\n\n> Provenance: re-derived on 2026-12-08 from the handoff brief.\n")),
        # F01 and F05 hold in --migrated too.
        ("A09", lambda r: sub(r / A, "| beta-job | on trigger | [SKILL.md](skills/beta-job/SKILL.md) |",
                              "| beta-job | on trigger | [SKILL.md](skills/beta-job/SKILL.md) |\n"
                              "| evil | always | [SKILL.md](../../../base/bots/tester/skills/beta-job/SKILL.md#x) |")),
        ("A01", lambda r: ((r / "bots/reader/AGENT.md").unlink(),
                           (r / "bots/reader/AGENT.md").symlink_to(tmp / "base/bots/reader/AGENT.md"))),
    ]


def specs(r, tester_authority="analysis", reader_tools="- Read\n- Skill\n", tester_max="passive",
          tester_tools="- Read\n- Write\n- Skill\n", tester_extra="", tester_division="core", reader_division="core",
          tester_name=None):
    """Write a gate spec for each fixture agent; the defaults agree with the AGENT.md files and carry
    every key the gate's loader requires (name, division, authority, max_tier)."""
    d = r / "setup/scope-gate-specs"
    mt = "" if tester_max is None else f"max_tier: {tester_max}\n"
    tname = "tester" if tester_name is None else tester_name
    w(d / "tester.yaml", f"# comment\nname: {tname}\nclaude_name: tester\ndivision: {tester_division}\n"
      f"authority: {tester_authority}\n{mt}model: sonnet\n{tester_extra}tools:\n{tester_tools}")
    w(d / "reader.yaml", f"name: reader\nclaude_name: reader\ndivision: {reader_division}\n"
      f"authority: analysis\nmax_tier: passive\nmodel: sonnet\ntools:\n{reader_tools}")


def ceiling_and_spec(r, authority, max_tier, extra=""):
    """Change the tester's AGENT.md ceiling and its spec together, so only the ceiling rule (G02) is tested."""
    sub(r / "bots/tester/AGENT.md", "ceiling: analysis", f"ceiling: {authority}")
    specs(r, tester_authority=authority, tester_max=max_tier, tester_extra=extra)


def tester_tools(r, tools):
    """Give the tester agent a new tools line."""
    sub(r / "bots/tester/AGENT.md", "tools: Read, Write, Skill", f"tools: {tools}")


def self_test():
    bad = 0
    tmp = Path(tempfile.mkdtemp(prefix="validate-selftest-"))
    try:
        base = tmp / "base"
        make_fixture(base)
        rep = validate(base)
        if rep.fails:
            bad += 1
            print("FAIL T00 a valid fixture should pass, but:")
            print("\n".join("     " + x for x in rep.fails))
        else:
            print("PASS T00 valid fixture: 0 FAIL")
        with_specs = tmp / "with-specs"
        shutil.copytree(base, with_specs)
        specs(with_specs)
        rep = validate(with_specs)
        bad += bool(rep.fails)
        print(("FAIL T00b agreeing gate specs should pass, but: " + "; ".join(rep.fails)) if rep.fails
              else "PASS T00b valid fixture with agreeing gate specs: 0 FAIL")
        # Warnings: a long adopted description, and a listing over budget. Neither may FAIL.
        long_desc = tmp / "long-desc"
        shutil.copytree(base, long_desc)
        g = long_desc / "bots/tester/skills/gamma-adopt/SKILL.md"
        sub(g, "description: Adapter fixture. Use when testing adoption.",
            "description: Adapter fixture. Use when testing adoption. " + "word " * 60)
        w(long_desc / BUDGET, json.dumps({"registered_description_chars": 435, "measured": "T00c"}))  # isolate S13 from P10
        rep = validate(long_desc)
        ok = any(x.startswith("WARN S13") for x in rep.warns) and not rep.fails
        bad += not ok
        print("PASS T00c long adopted description warns, does not fail" if ok
              else f"FAIL T00c expected WARN S13 and no FAIL, got {rep.fails + rep.warns}")
        saved = globals()["LISTING_WARN_CHARS"]
        globals()["LISTING_WARN_CHARS"] = 50
        try:
            rep = validate(base)
        finally:
            globals()["LISTING_WARN_CHARS"] = saved
        ok = any(x.startswith("WARN P06") for x in rep.warns) and not rep.fails
        bad += not ok
        print("PASS T00d listing over budget warns, does not fail" if ok
              else f"FAIL T00d expected WARN P06 and no FAIL, got {rep.fails + rep.warns}")
        no_pointer = tmp / "no-pointer"
        shutil.copytree(base, no_pointer)
        (no_pointer / "CLAUDE.md").unlink()
        rep = validate(no_pointer)
        ok = any(x.startswith("WARN P02") for x in rep.warns) and not rep.fails
        bad += not ok
        print("PASS T00e absent CLAUDE.md warns, does not fail" if ok
              else f"FAIL T00e expected WARN P02 and no FAIL, got {rep.fails + rep.warns}")
        ran = 5  # T00 to T00e above
        lower = tmp / "budget-shrunk"
        shutil.copytree(base, lower)
        w(lower / BUDGET, json.dumps({"registered_description_chars": 99999, "measured": "2026-12-10"}))
        rep = validate(lower)
        ok = any(x.startswith("WARN P10") for x in rep.warns) and not rep.fails
        bad += not ok
        ran += 1
        print("PASS T00j a listing below its recorded baseline warns to lower the baseline, does not fail" if ok
              else f"FAIL T00j expected WARN P10 and no FAIL, got {rep.fails + rep.warns}")
        dropped = tmp / "drop-exception"
        shutil.copytree(base, dropped)
        sub(dropped / "bots/reader/AGENT.md", "## Loadout",
            "## Drops\n\n- `{KB}/recon/inbox/` - tester's lane. OBSERVED exception: appends only.\n\n## Loadout")
        rep = validate(dropped)
        ok = any(x.startswith("WARN A08") for x in rep.warns) and not rep.fails
        bad += not ok
        ran += 1
        print("PASS T00f a drop marked as an exception warns, does not fail" if ok
              else f"FAIL T00f expected WARN A08 and no FAIL, got {rep.fails + rep.warns}")
        compiled = tmp / "bytecode"
        shutil.copytree(base, compiled)
        w(compiled / "bots/tester/skills/beta-job/scripts/__pycache__/check.cpython-313.pyc", "x")
        rep = validate(compiled)
        ok = any(x.startswith("WARN P07") for x in rep.warns) and not rep.fails
        bad += not ok
        ran += 1
        print("PASS T00g bytecode in the pack warns, does not fail" if ok
              else f"FAIL T00g expected WARN P07 and no FAIL, got {rep.fails + rep.warns}")
        mig = tmp / "migrated"
        make_migrated(mig)
        rep = validate(mig, migrated=True)
        bad += bool(rep.fails)
        ran += 1
        print(("FAIL T00h a valid migrated workspace should pass --migrated, but: " + "; ".join(rep.fails)) if rep.fails
              else "PASS T00h valid migrated workspace: 0 FAIL with --migrated")
        rep = validate(mig)
        ok = any(x.startswith("FAIL A09") and "live shelf" in x for x in rep.fails)
        bad += not ok
        ran += 1
        print("PASS T00i the same workspace without --migrated FAILs A09 on its live-shelf links" if ok
              else f"FAIL T00i expected FAIL A09 (live shelf) without --migrated, got {rep.fails[:3]}")
        for n, (cid, mutate) in enumerate(migrated_mutations(tmp), 1):
            case = tmp / f"mig{n:02d}"
            shutil.copytree(mig, case)
            ran += 1
            try:
                mutate(case)
                got = {x.split()[1] for x in validate(case, migrated=True).fails}
            except Exception as e:  # a crash is a wrong answer, not a pass
                bad += 1
                print(f"FAIL M{n:02d} expected {cid}, crashed: {type(e).__name__}: {e}")
                continue
            if cid in got:
                print(f"PASS M{n:02d} broken migrated workspace is caught by {cid}")
            else:
                bad += 1
                print(f"FAIL M{n:02d} expected {cid}, got {sorted(got) or 'no failure'}")
        for n, (cid, mutate) in enumerate(mutations(), 1):
            case = tmp / f"case{n:02d}"
            shutil.copytree(base, case)
            mutate(case)
            ran += 1
            try:
                got = {x.split()[1] for x in validate(case).fails}
            except Exception as e:  # a crash loses every other finding: it is a wrong answer, not a pass
                bad += 1
                print(f"FAIL T{n:02d} expected {cid}, validate crashed: {type(e).__name__}: {e}")
                continue
            if cid in got:
                print(f"PASS T{n:02d} broken fixture is caught by {cid}")
            else:
                bad += 1
                print(f"FAIL T{n:02d} expected {cid}, got {sorted(got) or 'no failure'}")
        for n, (label, mutate, want_warn) in enumerate(clean_cases(), 1):
            case = tmp / f"clean{n:02d}"
            shutil.copytree(base, case)
            mutate(case)
            ran += 1
            try:
                rep = validate(case)
            except Exception as e:
                bad += 1
                print(f"FAIL {label}: validate crashed: {type(e).__name__}: {e}")
                continue
            warned = not want_warn or any(x.split()[1] == want_warn for x in rep.warns)
            if rep.fails or not warned:
                bad += 1
                print(f"FAIL {label}: expected 0 FAIL{' and WARN ' + want_warn if want_warn else ''}, "
                      f"got {rep.fails + rep.warns}")
            else:
                print(f"PASS {label}: 0 FAIL" + (f", WARN {want_warn}" if want_warn else ""))
        for argv, refused in ARGV_CASES:
            ran += 1
            try:
                got_refused = parse_args(argv)[1] is not None
            except Exception as e:
                bad += 1
                print(f"FAIL argv {argv}: crashed: {type(e).__name__}: {e}")
                continue
            if got_refused == refused:
                print(f"PASS argv {argv}: {'refused, exit 2' if refused else 'accepted'}")
            else:
                bad += 1
                print(f"FAIL argv {argv}: expected {'refused' if refused else 'accepted'}, got the opposite")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"self-test: {ran} cases, {bad} wrong")
    return bad


OPTIONS = ("--quiet", "--migrated", "--self-test")


def parse_args(argv):
    """-> (options dict, None) or (None, why) when the command line must be refused with exit 2.
    Anything starting with `-` that is not a known option is unknown; one ROOT at most."""
    unknown = [a for a in argv if a.startswith("-") and a not in OPTIONS]
    if unknown:
        return None, f"unknown option(s): {' '.join(unknown)}"
    pos = [a for a in argv if not a.startswith("-")]
    if "--self-test" in argv and len(argv) > 1:
        return None, "--self-test takes no other argument"
    if len(pos) > 1:
        return None, f"one ROOT at most, got {len(pos)}: {' '.join(pos)}"
    return {"self_test": "--self-test" in argv, "quiet": "--quiet" in argv, "migrated": "--migrated" in argv,
            "root": Path(pos[0]) if pos else Path(__file__).resolve().parent.parent}, None


def main():
    opts, why = parse_args(sys.argv[1:])
    if why:
        print(why)
        sys.exit(2)
    if opts["self_test"]:
        sys.exit(min(self_test(), 100))
    quiet, migrated, root = opts["quiet"], opts["migrated"], opts["root"]
    rep = validate(root, migrated)
    for line in rep.fails + rep.warns:
        print(line)
    if migrated:
        print(f"note: --migrated checks agents (A), skills (S) and the live shelf (V) only; not run: {MIGRATED_SKIPS}")
    n_bots, n_skills, n_evals = len(pl.bot_dirs(root)), len(pl.skill_dirs(root)), len(pl.eval_dirs(root))
    if not quiet or rep.fails or rep.warns:
        print(f"{n_bots} agents, {n_skills} skills, {n_evals} eval cases checked")
    print(f"{len(rep.fails)} FAIL, {len(rep.warns)} WARN")
    sys.exit(min(len(rep.fails), 100))


if __name__ == "__main__":
    main()
