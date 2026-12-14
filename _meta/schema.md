# schema - the shape every agent, skill, script and eval case must have

One job: be the single home for field rules. `_tools/validate.py` enforces every rule marked **[V]**; the rest are review rules.

## 1. Vocabulary and roots

| Term | Meaning |
|---|---|
| Agent | a trust boundary: identity + lane + authority ceiling + tool allowlist + loadout. No procedure. |
| Skill | a procedure in a folder: `SKILL.md`, optional `references/` and `scripts/`. |
| Lane | paths one agent, and only that agent, writes. |
| Drop | a shared, append-only path an agent may add a new file to but does not own (for example `Inbox/`). |
| Gate | a named stop where a named owner must act before work continues (V1, V2, V3, V-final, Hood's approval). |
| Loadout | the skills an agent may run: its own shelf plus named shared skills. |
| Operator | the person at the terminal who carries out a step Hood approved in his own words, citing that message id. Never a bot. Being the operator approves nothing. |

Live paths are written with roots, never as bare absolute paths, so link checks ignore them and a move changes one line:

| Root | Live path |
|---|---|
| `{KB}` | `/workspace/knowledge-base/shared-cache` |
| `{WS}` | `/workspace/cyberzro` |
| `{ENG}` | `{WS}/engagements/<CZ-id>` |

Tags, used on any statement about the live system:

- `OBSERVED` seen on disk or in a run. In this pack it always means *as recorded in the 2026-12-06 brief*, not re-observed.
- `DECIDED` Hood decided in chat. Cite the message id.
- `PROPOSED` suggested, awaiting Hood. Never promote to DECIDED without Hood's words.

## 2. Agent record: `bots/<slug>/AGENT.md`

Front matter:

| Field | Rule |
|---|---|
| `name` | **[V]** equals the folder name; lowercase letters, digits, single hyphens |
| `description` | **[V]** 1 to 1024 characters; no angle brackets (A11). Says when to delegate to this agent (review). |
| `tools` | **[V]** explicit list (omitting it inherits every tool). Must include `Skill`. Must not include `Agent`: bots do not spawn bots. |
| `model` | **[V]** `sonnet`, `opus`, `haiku`, `fable`, `inherit` or a full model id |
| `color` | optional display colour |
| `skills` | **[V]** preload list (a list, or one comma-separated line; never a map), at most 2 names that exist (A05). Preloading injects the whole skill at startup, so list only the rulebook. |
| `role` | **[V]** one line of text (A01) |
| `status` | **[V]** `active` or `proposed` |
| `origin` | **[V]** `roster` (in the brief) or `proposed` (designed here) |
| `ceiling` | **[V]** target-contact ceiling, same words as the scope gate: `read_only` (no network tier: never touches or looks up a target), `analysis` (passive lookups only), `active_gated` (active steps, each human-gated), `human_only` (the gate's top tier: the **widest** ceiling, not the strictest). Listed from tightest to widest. It says nothing about file writes; the lane does. **[V]** `human_only` goes only to an agent with no shell or web tool: with `Bash`, `WebFetch` or `WebSearch` it FAILs A03. **[V]** `read_only` with a web tool is a WARN A04 a person reads. **[V]** the agent's spec under `setup/scope-gate-specs/` matches this value and passes G01 to G03 (section 2a). |
| `bot_id` | **[V]** platform agent id (UUID) when `origin: roster` |

Body, in this order. **[V]** all six `##` sections exist; body at most 1400 estimated tokens (characters / 4), warn above 1000.

1. `# <slug> - <job in a few words>` then `One job:` sentence.
2. `## Start here` the fixed opening moves (load the rulebook, pick one skill).
3. `## Lane` one bullet per exclusive write path, each in backticks and starting with `{KB}/`, `{WS}/` or `/workspace/`. An agent with no write tool writes `- none`. **[V]** every Lane and Drops bullet, whatever its marker (`-`, `*`, `+`, `1.`, `1)`), writes its path in backticks: a `/` or a root token outside backticks FAILs A07, because the overlap checks read only backticked paths (write `and or`, not `and/or`). **[V]** an agent that names a lane path holds a tool that writes (`Write`, `Edit`, `Bash` or `NotebookEdit`). **[V]** no lane path equals or sits inside another agent's lane path, compared after `{KB}`, `{WS}` and `{ENG}` are expanded with the roots table above (so `{WS}/x/` and `/workspace/cyberzro/x/` are one place); a `<placeholder>` segment, such as `<CZ-id>` in `{ENG}`, matches any one segment (A08). **[V]** no lane path has a `.` or `..` segment or resolves outside `/workspace/`. **[V]** an agent with `Write` or `Edit` has at least one lane path. A `## Drops` section, when present, lists shared append-only paths the same way. **[V]** a drop inside another agent's lane FAILs unless its bullet says `exception`; then it is a WARN a person reads.
4. `## Authority` the ceiling in words, the role limits, what needs Hood, and which admission-test line justifies the agent.
5. `## Loadout` a table `Skill | Load when | Home`, Home being a relative link to the `SKILL.md`. **[V]** every link in the section, once its `#anchor` and title are dropped, is a `SKILL.md` that resolves inside the pack: a link that leaves the pack, a folder or any other file FAILs A09. **[V]** every table row's Home cell is one plain inline link: `[open]` (the link text is free), then the relative path to the `SKILL.md` in parentheses; no other cell holds a link, so a reference-style link, an autolink or raw HTML FAILs A09. **[V]** every skill folder under this agent's `skills/` is listed; a link may point only into this agent's shelf or `_shared/skills/`. After migration option A, `validate.py {WS} --migrated` also allows the live flat shelf `skills/<name>/SKILL.md` ([migration-map](../setup/migration-map.md)).
6. `## Handoffs` who gives this agent what, and what it gives whom.
7. `## Check` the one act that shows a turn stayed in lane.

## 2a. Proposed scope-gate spec: `setup/scope-gate-specs/<slug>.yaml`

One spec per agent, in the shape the CyberZro scope gate reads ([folder contract](../setup/scope-gate-specs/CONTEXT.md)). Checked on every `*.yaml` in the folder, also one with no agent:

- **[V]** every agent has `<slug>.yaml`, and every `*.yaml` names an agent folder `bots/<slug>/` (G01). Any other file there but `CONTEXT.md` is a WARN G01: the gate's loader reads only `*.yaml`.
- **[V]** the keys the gate's loader requires (`core/registry.py` `load_role_specs`: `name`, `division`, `authority`, `max_tier`; without one the hook denies every tool call), plus `claude_name`, `model` and `tools`; `division` is `core`, `red` or `blue`; no two specs share a `name` or a `claude_name` (G01). The loader reads the file with `yaml.safe_load` and keeps any other key, so an extra key such as `hood_approval` loads.
- **[V]** the spec agrees with its `AGENT.md`: `claude_name` is the folder name, `authority` is the `ceiling`, the same `tools` and the same `model` (G01). The `AGENT.md` is the home.
- **[V]** `name` turns into `claude_name` when `.` is replaced by `-` (G01). In practice `name` is the folder name. The gate keys each ceiling by `claude_name` (`core/cmdgate.py` line 165). Its roster generator writes `claude_name` itself from `name` (`tools/gen_roster.py` line 87, `tools/roster.py` line 465). A name such as `red.cotton-hill` would therefore be keyed `red-cotton-hill`, which no subagent sends, and the agent would get the PASSIVE fallback (`cmdgate.py` line 173). A `read_only` ceiling would widen with no error (R2-N1).
- **[V]** the effective ceiling, `min(ceiling of authority, max_tier)` in the gate's own tables, is no looser than the PASSIVE the gate gives an unknown agent today (G02). One narrow path, for a widening Hood has decided: the spec records his message id as `hood_approval: t45u` (one id: `t`, ASCII digits, then `u`, or `s` and digits). G02 then gives a WARN, never a PASS: an id in a file is a claim, and a person checks that id in chat, Hood's own message approving this widening for this agent, before the operator applies it. Any other `hood_approval` value FAILs. A `hood_approval` on a spec that does not widen is a WARN: remove it.
- **[V]** the gate's roster generator would generate the role (`tools/gen_roster.py`, `check`), on the spec's own `tools` and on the `tools` of `bots/<claude_name>/AGENT.md` (G03): a `read_only` or `human_only` role with `Bash` FAILs; a `max_tier: passive`, `division: red` role with `Bash` FAILs; `Agent` FAILs (the generator allows it only to `.director` and `.lead` roles, and no agent here holds it).

## 3. Skill: `<shelf>/skills/<name>/`

Home rule, one home per skill: a skill one agent runs lives in `bots/<slug>/skills/`; a rule or flow more than one agent runs lives in `_shared/skills/`. **[V]** skill names are unique across the pack. **[V]** every folder on a skill shelf is a lowercase slug: the plugin registers whole shelves and Claude Code loads every folder on them, so a folder whose name starts with `.` or `_` FAILs S02 instead of shipping unchecked (a `__pycache__` with no `SKILL.md` is left to P07).

`SKILL.md` front matter follows the open Agent Skills format. **[V]** only these keys: `name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`.

| Field | Rule |
|---|---|
| `name` | **[V]** equals the folder name; lowercase letters, digits, single hyphens; at most 64 characters |
| `description` | **[V]** what it does, then when to use it. 1 to 1024 characters, no angle brackets (S03). **[V]** it holds the trigger phrase `Use when` (or `Use before`, `after`, `for`, `to`, `if`, `on`, `while`, `during`); without one it FAILs S03. This text is the trigger. Every description in this pack is the pack's own, at most 250 characters (PACK-74), so the 27 fit one listing budget. For a re-derived skill the live description, verbatim from the brief, is kept in [skill-provenance.md](skill-provenance.md); on the box the live one is the trigger. |
| `metadata.version` | **[V]** string, for example `"0.1-draft"` |
| `metadata.status` | **[V]** `draft` (re-derived) or `proposed` (new, adopted) |
| `metadata.owner` | **[V]** the agent slug, or `shared` under `_shared/skills/` |
| `metadata.origin` | **[V]** `re-derived`, `new`, or `adopted` (a pack-format adapter over one vetted third-party skill) |
| `metadata.tag` | **[V]** `PROPOSED` for a new or adopted skill; `snapshot-2026-12-06` for a re-derived one (S04) |
| `metadata.live_version`, `metadata.live_sha256` | **[V]** re-derived only (on any other skill they FAIL S04); must equal the entry in [live-pins.json](live-pins.json) |
| `metadata.upstream_repo`, `upstream_commit`, `upstream_path`, `upstream_sha256`, `library_path` | **[V]** adopted only (check S13; on any other skill they FAIL S13): `owner/repo`, the full 40-hex commit, the upstream `SKILL.md` path, its sha256, and the folder under `_library/` that holds the vendored copy. The copy's sha256 must equal `upstream_sha256`. |
| `license` | **[V]** adopted only (on any other skill it FAILs S13), and present on an adopted skill: the upstream licence. That it matches the repo's licence in `_library/LOCK.json` is a review rule. |

Any skill's description is at most 250 characters (PACK-74); on an adopted skill S13 warns: every registered description shares one listing budget (check P06, warned above about 8000 characters in total; see [setup/install.md](../setup/install.md)).

All `metadata` values are strings. Quote anything that looks like a number.

Body, in this order. **[V]** these `##` sections exist: When to use, Inputs, Procedure, Outputs, Check, Stop conditions.

1. `# <name> - <job in about five words>` then `One job:` sentence.
2. `> Provenance:` line. **[V]** present in the first 15 body lines. One line, so a running bot does not pay for reviewer notes (PACK-74). Re-derived: say it was re-derived from the snapshot, that the live body was not read, and that the live file wins. New: say it is PROPOSED and needs Hood before any bot treats it as procedure. Both end by pointing at `_meta/skill-provenance.md`, where the brief sections, the live description and the stage tags are kept.
3. `## When to use` triggers, then "Do not use when" with the skill to use instead.
4. `## Inputs` bullets marked `Working (this run):` or `Reference (every run):`, each path in backticks. Pack paths are relative and must resolve. Live paths use a root from section 1. End with a `Do NOT load:` line.
5. `## Procedure` numbered stages, each with numbered steps. Record each stage's tag, `[OBSERVED]`, `[DECIDED <id>]` or `[PROPOSED]`, in the skill's section of [skill-provenance.md](skill-provenance.md), not in the heading (PACK-74). A step that is a script names its exact command. Say `Gate:` where a named owner must act.
6. `## Outputs` each artifact and the lane path it lands in.
7. `## Check` exactly one concrete act: a script command, or a named person reading a named thing. A check that is not a person writes `check.md` beside the output, first line `pass` or `fail: <why>`.
8. `## Stop conditions` when to stop and who to tell.
9. `## References` one line per file in `references/` saying when to open it.

Budgets:

- **[V]** `SKILL.md` at most 500 lines and 5000 estimated tokens. Warn above 3500.
- **[V]** `SKILL.md` plus its every-run reference inputs warn above 8000 estimated tokens.
- **[V]** every file in `references/` is linked from `SKILL.md`; every file in `scripts/`, at any depth, is named in `SKILL.md` by its path `scripts/<name>` as a whole token, so `scripts/delta_lint.py` does not name `scripts/lint.py` (S09). Each of them, nested ones included, follows the script rules in section 4 (S10).
- Push detail down into `references/` before a `SKILL.md` grows. Do not restate a rule another skill owns: link to it.

### 3a. The vendored library: `_library/`

Not shipped yet: the third-party intake is paused ([decisions](../setup/decisions.md), PACK-39 to PACK-43). With no `_library/` folder, `library_check.py` reports `WARN L00` and passes. A missing or mistyped ROOT (no `AGENTS.md` or `bots/`), or a `_library` that is a file, FAILs L00; a `_library` symlink FAILs L03. The rules below apply once it lands.

Third-party skills kept as data, not registered. Upstream files keep their own format, so the pack's document rules (P04, links) do not apply inside it. `_tools/library_check.py` enforces instead:

- every upstream file has an entry in `_library/LOCK.json` with repo, commit, upstream path, git blob id and sha256, and the file on disk matches both hashes (L01, L02);
- nothing an agent tool loads by name: no `.claude/`, `.git/`, `.github/` folder, no `CLAUDE.md`, `AGENTS.md`, settings, hooks or manifests (L03);
- text only: upstream scripts are pinned under `excluded` in the lock, never copied (L04);
- a high-risk content hit FAILs unless the lock records a review of that flag for that file (L05);
- no manifest entry points into it (L06), and `INDEX.md` links every vendored skill (L07).

Only the pack writes `LOCK.json`, `INDEX.md`, `CATALOG.tsv`, `CONTEXT.md` and each repo's `UPSTREAM.md`. A bot reaches a library skill through the router skill `skill-library`, and reads it as reference under `untrusted-content-handling`. It is never procedure until an adapter adopts it.

## 4. Scripts: `scripts/` in a skill, `_tools/` for the pack

- Python 3 standard library only, or POSIX `sh`. No third-party imports.
- Read-only: a script reads the paths it is given and prints. It writes nothing except inside a temporary directory during `--self-test`. The recorded writers are in the tools table below; there are no others.
- No network, no subprocess, no `eval`, no install.
- **[V]** a Python script starts with `#!/usr/bin/env python3` and supports `--self-test`, which builds its own fixtures, checks passing and failing cases, and exits non-zero if the script is wrong. A shell script starts with `#!/bin/sh`. Enforced in a skill's `scripts/` at any depth (S10) and in `_tools/` (P09), with the recorded exceptions in the table below.
- Output one line per finding: `PASS|WARN|FAIL <check-id> <detail>`. Exit code is the FAIL count, capped at 100. A WARN never fails; it is recorded, not hidden.
- Fail closed (hardening rule H4 in `verification-gates`): a run that checked nothing, or a named input the script could not read, is a FAIL, never a quiet PASS. PACK-75 brought eight skill scripts to this rule. An option that softens one named case to WARN must be explicit, and the summary line reports it: `approval_refs_check.py --mention-only PATH` (how many files were named) and `verify_evidence.py --allow-foreign-layout` (how many logs were not linted). `injection_scan.py --strict` goes the other way: every WARN is printed and counted as a FAIL, for a gate where the exit code is the decision.
- An unknown option, or a missing or extra argument, is a usage error: the script prints usage to stderr and exits 2 before it reads anything. `--self-test` and `-h` run only when they are the sole argument; with any other argument they exit 2, so a misplaced `--self-test FILE` cannot pass in place of a real check. `run_checks.sh` checks all three cases (an unknown option, `--self-test` plus an argument, `-h` plus an argument) for every tool in `_tools/` it lists and every skill script. `links.py` (vendored) and `packlib.py` (a library, no command line) are outside that list.
- **[V]** nothing in the pack is a symlink (P08), whether it points inside the pack or out; copy a file in, never link it. A skill folder, `AGENT.md` or eval file that is one is also a FAIL for that item (S01, A01, E01), and the run goes on.
- **[V]** the entry file `AGENTS.md` exists, is strict UTF-8 and is at most 60 lines: it routes and does not hold detail (P01).
- **[V]** `CLAUDE.md` holds exactly the one-line pointer `@AGENTS.md` (P02). An absent `CLAUDE.md` is a WARN P02: a session opened in the folder will not read `AGENTS.md` (PACK-44).
- **[V]** `CONTEXT.md`, `bots/CONTEXT.md` and `_shared/CONTEXT.md` exist, and so does a `CONTEXT.md` in the tool catalog, its `cards/` and `candidates/`, and `setup/gate-proposals/`, whenever those folders exist (P03).
- **[V]** `_meta/live-pins.json` exists and is valid JSON (P05). Each pinned live hash is compared by `pin_check.py`.
- **[V]** the registered skill listing (every skill description the harness loads, summed) may not grow past the baseline in [listing-budget.json](listing-budget.json) (P10). Below the baseline is a WARN that says to lower it. Raising it needs Hood's own words (PACK-61).
- Run as `python3 -I -B <script> <args>`. `-I` keeps the script's folder and the current folder off the import path; `-B` stops Python writing `__pycache__` into the pack (a script that imports a sibling also sets `sys.dont_write_bytecode`). **[V]** no `__pycache__` or `.pyc` ships in the pack (WARN P07).
- The pack's tools, `_tools/`, and the recorded exceptions to the rules above:

| Tool | `--self-test` | Writes |
|---|---|---|
| `validate.py` | yes | nothing |
| `index.py` | yes | **writer**: `bots/_index.md`, `_meta/skills-registry.json` and `_meta/SHA256SUMS`; when the tool catalog exists, also its `index.md`, `CATALOG.tsv` and `setup/gate-proposals/GATE-GAP.md` (built by `catalog_check.build_generated`). It refuses to write while any catalog rule other than C15 FAILs. With `--check` it writes nothing. |
| `links_check.py` | yes | nothing; refuses `--graph` |
| `links.py` | **no**: a byte-for-byte copy of RinDig/icm-architect (see [provenance](provenance.md)) kept unchanged; it also exits 1 rather than a count | **writer** when asked with `--graph FILE`: the graph file. The pack runs it only through `links_check.py`, which pins its sha256, refuses `--graph`, FAILs on a missing ROOT or a run that scanned 0 files, and carries the self-test. |
| `library_check.py` | yes | nothing |
| `pin_check.py` | yes | nothing |
| `catalog_check.py` | yes; also `--plan FILE [ROOT]`, which checks a plan's tool lines against the cards | nothing. It also exposes `build_generated`, which builds the catalog's generated files for the writer. PROPOSED (PACK-49) |
| `packtext.py` | yes; also `--check [ROOT]`, which FAILs every copy of its shared reader block that differs from the canonical one | nothing |
| `packlib.py` | **no**: an imported module, not a command; `validate.py --self-test` exercises it | nothing |
| `run_checks.sh` | no: the runner; it runs every other script's `--self-test`, the pack checks (including `catalog_check.py`), and three usage-error steps per tool and script that pass only on exit 2: an unknown option, `--self-test` with another argument, and `-h` with another argument | nothing (every step runs `python3 -I -B` with stdin from `/dev/null`) |

### Rule ids by script

Each script's docstring holds the full text of its rules. This table only says where to look. Ids in `validate.py` (P, A, S, E, M, G, V) are written in this file, marked **[V]**.

| Id range | Script | Full rule text |
|---|---|---|
| P, A, S, E, M, G, V | [validate.py](../_tools/validate.py) | this file, marked **[V]**; docstring for the ones that need a word |
| K00 to K04 | [links_check.py](../_tools/links_check.py) | its docstring |
| L00 to L07 | [library_check.py](../_tools/library_check.py) | its docstring, and section 3a |
| C00 to C17 | [catalog_check.py](../_tools/catalog_check.py) | its docstring, and section 7 |
| G01 to G10 | [grader_check.py](../_tools/grader_check.py) | its docstring, and section 5 |
| PT00 to PT01 | [packtext.py](../_tools/packtext.py) | its docstring |
| PIN01 to PIN03 | [pin_check.py](../_tools/pin_check.py) | its docstring |
| F00 to F06 | [framework_lint.py](../_shared/skills/framework-mapping/scripts/framework_lint.py) | its docstring, and `references/framework-ids.md` |
| OM01 to OM06 | [output_manifest.py](../_shared/skills/integrity-records/scripts/output_manifest.py) | its docstring |
| AR00 to AR10 | [approval_refs_check.py](../bots/hank-hill/skills/approval-ledger/scripts/approval_refs_check.py) | its docstring |
| KC00 to KC04, K00 to K06, S01 to S03 | [stage_check_lint.py](../_shared/skills/engagement-pipeline/scripts/stage_check_lint.py) | its docstring (KC: the `--contracts` rules) |
| A00 to A03, PY, SH, TX, MD, FS | [skill_audit.py](../bots/hank-hill/skills/skill-governance/scripts/skill_audit.py) | its docstring, and `references/audit-checks.md` |
| I00 to I11 | [injection_scan.py](../_shared/skills/untrusted-content-handling/scripts/injection_scan.py) | its docstring, and `references/scan-classes.md` |
| Q00 to Q05, X00 to X11 | [extraction_check.py](../bots/boomhauer/skills/quarantined-extraction/scripts/extraction_check.py) | its docstring, and `references/request-and-response-schema.md` |
| E00 to E08, L00 to L11 | [verify_evidence.py](../_shared/skills/integrity-records/scripts/verify_evidence.py) | its docstring |
| A00 to A11, D00 to D07 | [artifact_lint.py](../_shared/skills/artifact-authoring/scripts/artifact_lint.py) | its docstring |
| I00 to I07 | [timeline_lint.py](../bots/bill-dauterive/skills/incident-response-support/scripts/timeline_lint.py) | its docstring |
| L00 to L07 | [report_draft_lint.py](../bots/peggy-hill/skills/report-generation/scripts/report_draft_lint.py) | its docstring |
| G00 to G17 | [verdict_lint.py](../bots/hank-hill/skills/verification-gates/scripts/verdict_lint.py) | its docstring, and `references/verdict-template.md` |
| D00 to D11 | [delta_lint.py](../bots/dale-gribble/skills/passive-recon-delta/scripts/delta_lint.py) | its docstring, and `references/delta-layout.md` |
| I00 to I14 | [inventory_lint.py](../bots/dale-gribble/skills/ai-surface-inventory/scripts/inventory_lint.py) | its docstring, and `references/inventory-template.md` |
| SC00 to SC11 | [stack_count.py](../bots/bill-dauterive/skills/alert-triage/scripts/stack_count.py) | its docstring |
| SG00 to SG12 | [sigma_lint.py](../bots/bill-dauterive/skills/detection-engineering/scripts/sigma_lint.py) | its docstring |
| RP00 to RP23 | [recon_plan_lint.py](../bots/dale-gribble/skills/recon-plan/scripts/recon_plan_lint.py) | its docstring, and `references/plan-layout.md` |
| CL00 to CL13 | [correspondence_lint.py](../bots/peggy-hill/skills/client-correspondence/scripts/correspondence_lint.py) | its docstring, and `references/letter-content-rules.md` |
| FI00 to FI12 | [finding_check.py](../bots/peggy-hill/skills/finding-intake/scripts/finding_check.py) | its docstring, and `references/finding-record.md` |
| T00 to T07 | [asi_coverage_check.py](../bots/cotton-hill/skills/agentic-threat-model/scripts/asi_coverage_check.py) | its docstring, and `references/threat-model-template.md` |
| B00 to B07 | [briefing_lint.py](../bots/bobby/skills/ops-status-briefing/scripts/briefing_lint.py) | its docstring |
| X00 to X02 | [check_template.py](../_templates/skill-template/scripts/check_template.py) | its docstring (a template: copy, then rename the ids) |

`stage_check_lint.py` K00 to K06 (its stage-check rules) are a different set from the K00 to K04 of `links_check.py`. Other letters are reused too: A in `validate.py`, `skill_audit.py` and `artifact_lint.py`; I in `injection_scan.py`, `timeline_lint.py` and `inventory_lint.py`; L in `library_check.py`, `verify_evidence.py` and `report_draft_lint.py`; E in `validate.py` and `verify_evidence.py`; G in `validate.py`, `grader_check.py` and `verdict_lint.py`; D in `artifact_lint.py` (its `--diagram` rules) and `delta_lint.py`; S in `validate.py` and `stage_check_lint.py`; X in `extraction_check.py` and the template script. `extraction_check.py` X11 names the injection classes I02 to I06, I08 and I11 in its detail, with the ids and meaning of `injection_scan.py`. Always read an id with its script name.

- Never recreate a live check script under its live name. The live scripts are pinned in [live-pins.json](live-pins.json) and stay authoritative on the box.

## 5. Eval case: `evals/<case>/`

Format is the one `claude plugin eval init --bare` writes.

- **[V]** `prompt.md` and at least one `graders/<name>.md`.
- **[V]** `prompt.md` and every grader are UTF-8 (E02, E03). **[V]** `prompt.md` front matter keys from: `name`, `tags`, `plugins`, `runs`, `model`, `max_turns`, `timeout_seconds`, `allowed_tools`, `disallowed_tools`, `append_system_prompt`. The body is the prompt.
- **[V]** `tags` holds at least one `skill:<name>` or `agent:<slug>` that exists.
- **[V]** `allowed_tools` is present, as a list or one line (never a map), and names only `Read`, `Glob`, `Grep` and `Skill` (E05). This is an allow-list: `Bash`, `Write`, `Edit`, the web tools, `NotebookEdit`, `Agent` or `Task` (which hand a step to a subagent with its own tools), every `mcp__` tool and any tool added later all fail the case. A scoped entry such as `Bash(curl:*)` or another casing such as `bash` counts as the base tool, and a line is split on commas and spaces, so `Read Skill Bash` names `Bash`. Cases probe judgment, not side effects, and do not rely on the harness default.
- **[V]** grader `type` is one of `llm`, `regex`, `tool_used`, `tool_order`, `file_exists`, `baseline`; an `llm` grader has a body and a `regex` grader a `pattern` (E03). **[V]** A `regex` grader has an empty body, `match` of `contains`, `not_contains` or `count:N`, `flags` of `i` only, and `target` of `last_message`, `trace`, `files` or `mock_calls`; a `tool_used` grader names `tool`, with whole-number `min` and `max`; `arm` is `with-only` or `both` (E03). That an `llm` grader's body states what a passing answer does and what a failing answer does is a review rule. So is the rule that a new case carries at least one deterministic grader (`regex`, `tool_used`, `tool_order` or `file_exists`) (PACK-77): no check enforces it, and older cases may lack one.
- A case name is `<skill-or-agent>--<what-it-probes>`; an output-quality case is `<skill>--output-<what>`.
- Fixtures go in the prompt body: a run starts in an empty working directory and cannot read the case folder.
- Sample answers for the regex graders go in `answers/`, beside `graders/`: `pass-<slug>.txt` is an answer the case must pass, `fail-<slug>.txt` one it must fail. They are fictional, UTF-8, and never sent to a run. [grader_check.py](../_tools/grader_check.py) tests every `last_message` regex grader against them offline, at no cost (G01 to G10, run by `run_checks.sh`). A pattern must be portable JavaScript: no inline flags such as `(?i)` (use `flags: i`), no Python-only syntax (G02).
- The pass bar (every run of every case passes its grader) is in [evals/CONTEXT.md](../evals/CONTEXT.md), under Check.
- Fixture text in a prompt is fictional. Use `example.com` and invented ids. No real client, no real message id.

## 6. Writing rules for every file

- No secrets, tokens or passwords. Record a path and a redacted marker.
- No payloads, exploit strings or working attack prompts. Red-team and purple skills describe technique classes, expected evidence and expected detection.
- Framework IDs carry their edition (`LLM06:2025`). An ID you cannot source is written `unverified - needs source`.
- Never state a fact about the live system that the brief did not state. Write `not recorded in the brief` instead.
- Times are America/Chicago, taken from `date`. Never a future time.
- First heading names the file and its job. Links are relative and resolve.

## 7. Tool card: `_shared/reference/tool-catalog/cards/<slug>.md`

PROPOSED (PACK-49). A card is metadata: it grants no authority, installs nothing and is an untrusted-derived summary. `_tools/catalog_check.py` enforces every rule here (rule ids C00 to C17 in its docstring); this section names the fields so a reviewer can read a card without the script.

- **Front matter**: flat `key: value` lines read by the packtext strict reader; a list is one comma-separated line. Every key is required: `name`, `slug` (equals the file name, never an agent or skill name), `category` (one of the 17 in [cards/CONTEXT.md](../_shared/reference/tool-catalog/cards/CONTEXT.md)), `class` (a row in [tool-classes.md](../_shared/reference/tool-catalog/tool-classes.md)), `also_listed`, `tool_kind`, `upstream` (plain text, never a link or a download), `licence`, `licence_class` (derived from `licence`: PACK-41 decides what may be copied), `maintenance`, `gate_snapshot`, `gate_live_tier`, `gate_visibility`, `proposed_tier`, `effective_tier`, `modes`, `target_contact`, `stage`, `planner`, `executor`, `agent_exec`, `state`, `bars`, `gate_proposal`, `detection_opportunity`, `decision`, `framework_ids`, `id_source`, `claims`, `reviewed`. `sources_checked` is added when `claims` is `source-fetched`.
- **Tiers**: order NONE, OFFLINE, PASSIVE, ACTIVE, INTRUSIVE, HUMAN_ONLY. `proposed_tier` is the highest tier in `modes`; `effective_tier` is the higher of the gate snapshot's tier and `proposed_tier`, so a card never plans below the gate. The gate fields are a dated research-run snapshot; the live gate wins. `catalog_check.py` never reads the live gate: a card's gate fields are its own claim, checked only for agreement with its other fields, so a person compares them with the live gate before relying on them.
- **Contact agrees with tier**: target-network or target-host contact needs ACTIVE or higher; people or radio contact needs HUMAN_ONLY, planner `none` and state `blocked`; no contact means OFFLINE or NONE; third-party contact needs PASSIVE or higher.
- **No authority fields**: `executor` is `human-operator` or `none`; `agent_exec` is always `none`; `state` is only `catalogued`, `blocked` or `rejected`. There is no approved, installed, enabled, registered or ready value, and the body may not say so.
- **Body**: at most 35 lines, the pack's own words, seven sections in order: 1 What it is, 2 Gate view, 3 Data and legal risk, 4 Planner use, 5 Detection and purple pairing, 6 Evidence and output, 7 Does not authorise (a fixed sentence). No code fence, command, flag, install line, host, URL, address, credential, payload or framework id. A gate-blind tool's Gate view states the compensating control in words and never claims the gate covers it.
- **Framework ids**: `framework_ids` stays `unverified - needs source` until a fetched source is named in `id_source`.
- **Generated files**: `index.md`, `CATALOG.tsv` and `setup/gate-proposals/GATE-GAP.md` are built from the cards and never edited by hand (C15).
- **Candidate records** in `candidates/` share the front matter idea with `tool_kind: repo-candidate` and `state: blocked`, a hex `pinned_commit`, and `## Preconditions` and `## Patterns taken` sections (C11).
