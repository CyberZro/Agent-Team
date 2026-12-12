# decisions - what this pack chose on Hood's behalf

One job: list every choice the pack had to make that is really Hood's, the default it shipped with, and how to reverse it. Nothing here is DECIDED. Each row is PROPOSED until Hood answers in his own message.

These are numbered `PACK-NN` so they cannot be confused with the 26 open decisions in the live `NEXT_ACTIONS.md`.

## Structure

| # | Decision | Default shipped | To reverse |
|---|---|---|---|
| PACK-01 | Adopt the split "agent = trust boundary, skill = procedure" and the admission test in `bots/CONTEXT.md` | adopted throughout | none needed: the live flat `skills/` folder keeps working without it |
| PACK-02 | Shelf layout in the live workspace | option A in [migration-map.md](migration-map.md): overlay, move nothing | do nothing |
| PACK-03 | Front matter: `version` and `status` at top level (live) or under `metadata` (this pack) | under `metadata`, for portability to strict Agent Skills validators. Claude Code accepts both (tested). | keep live files as they are; a script can lift the two keys either way |
| PACK-04 | Name the agent shelf `bots/` rather than `agents/` | `bots/`, because Claude Code scans a plugin's `agents/` folder recursively | rename the folder and the manifest paths; accept validator noise |

## Agents

| # | Decision | Default shipped | To reverse |
|---|---|---|---|
| PACK-05 | Add **Kahn**, an independent reviewer of Hank's own artifacts before Hood countersigns | `status: proposed`, read-only tools, no lane | delete `bots/kahn/`, remove two manifest lines, rebuild the index |
| PACK-06 | Add **Boomhauer**, a quarantine reader for untrusted content | `status: proposed`, `Read` and `Skill` only, no lane | delete `bots/boomhauer/`, remove two manifest lines, rebuild the index |
| PACK-07 | Restrict Boomhauer's `Read` to named quarantine paths with a hook | not built: the pack ships no hooks | n/a |
| PACK-08 | Give Bobby a skill at all (open in the brief) | one proposed skill, `ops-status-briefing` | delete the skill folder; his Loadout keeps the shared rulebook |
| PACK-09 | The names Kahn and Boomhauer | chosen to match the roster's naming | rename the folders and `name` fields |
| PACK-10 | Model per agent | Hank, Cotton, Kahn on the largest tier; Dale, Bill, Peggy, Boomhauer mid; Bobby small | edit `model:` in each `AGENT.md`, or set `inherit` |
| PACK-11 | Web tools for Dale | none, because every HTTP and DNS lookup is on hold | add `WebSearch, WebFetch` to his `tools:` once a signed scope exists and the hold lifts. Decide at the same time who hashes, writes `SHA256SUMS` and runs `date` for a delta (`passive-recon-delta` Stage 6). As recorded, Dale did this himself; the gate's roster now refuses him a shell (PACK-48) |
| PACK-12 | Explicit ceilings in the scope gate | not applied: agents fall back to the gate's PASSIVE default. Each spec's `name` is the bare agent slug, for example `cotton-hill` (R2-N1, 2026-12-10). The gate keys ceilings by the `claude_name` its roster generator derives from `name`. A prefixed name such as `red.cotton-hill` would have given the three `read_only` agents the PASSIVE fallback with no error. `validate.py` G01 now refuses that. | see [scope-gate-specs/CONTEXT.md](scope-gate-specs/CONTEXT.md); after the operator regenerates, confirm that each role file's `claude_name` is the bare slug |
| PACK-48 | Shell versus ceiling. The live roster generator refuses `Bash` to a `read_only` or `human_only` role and to a passive RedZro role (VERIFIED: `tools/gen_roster.py`, `check()`). The first specs broke this for Bobby, Cotton, Dale and Peggy, so `gen_roster` would have refused them. | Bobby and Peggy: `read_only` becomes `analysis`, and they keep `Bash` to hash their own writes (`integrity-records` Stage 1). `analysis` caps at PASSIVE, the same as the gate's fallback today. Against the first `read_only` specs, though, it loosens them from no network tier to passive, so their own rules ("never look anything up") are now the only bar. Cotton and Dale lose `Bash`: they write `new sha256: pending, no shell`, and Hank hashes their files and runs their checks at his gate (`verification-gates` Stage 1, step 5). That hash comes later than the write. As recorded, Dale and Cotton hashed their own files; the pack cannot tell whether the live specs differ from these, or whether the roster was generated before them. | Bobby and Peggy back to `read_only` without `Bash`, with Hank hashing for them too. Or a change to the live gate, which is operator-only, to allow a hash-only shell |

## Skills

Skills are approved one at a time. Each of the fifteen new skills is its own decision.

| # | New skill | Owner | Why it was added | To reverse |
|---|---|---|---|---|
| PACK-13 | `artifact-authoring` | shared | the front matter, id and tag rules were spread across the brief with no procedure | delete the skill folder, drop it from every Loadout and preload, delete its eval cases, run `index.py` |
| PACK-14 | `integrity-records` | shared | hashing and action-log rules had no single home | delete the skill folder, drop it from every Loadout and preload, delete its eval cases, run `index.py` |
| PACK-15 | `untrusted-content-handling` | shared | rule R9 is the most-cited rule and had no procedure | delete the skill folder, drop it from every Loadout and preload, delete its eval cases, run `index.py` |
| PACK-16 | `framework-mapping` | shared | editions were mixed once already (R-2026-028) | delete the skill folder, drop it from every Loadout and preload, delete its eval cases, run `index.py` |
| PACK-17 | `delegation-and-relay` | shared | the parent-relay mechanism is observed but unwritten | delete the skill folder, drop it from every Loadout and preload, delete its eval cases, run `index.py` |
| PACK-18 | `verification-gates` | Hank | the gates are decided; how to run one was not written down | delete the skill folder, drop it from every Loadout and preload, delete its eval cases, run `index.py` |
| PACK-19 | `approval-ledger` | Hank | approvals are cited by id across many logs with no register | delete the skill folder, drop it from every Loadout and preload, delete its eval cases, run `index.py` |
| PACK-20 | `agent-behavior-audit` | Hank | a standing duty in Hank's profile with no skill | delete the skill folder, drop it from every Loadout and preload, delete its eval cases, run `index.py` |
| PACK-21 | `skill-governance` | Hank | skills are a supply chain; pruning was proposed with no procedure | delete the skill folder, drop it from every Loadout and preload, delete its eval cases, run `index.py` |
| PACK-22 | `three-pass-review` | Kahn | depends on PACK-05 | delete the skill folder, drop it from every Loadout and preload, delete its eval cases, run `index.py` |
| PACK-23 | `ai-surface-inventory` | Dale | a standing instruction in Dale's profile with no skill | delete the skill folder, drop it from every Loadout and preload, delete its eval cases, run `index.py` |
| PACK-24 | `agentic-threat-model` | Cotton | planning work Cotton can do while execution is blocked | delete the skill folder, drop it from every Loadout and preload, delete its eval cases, run `index.py` |
| PACK-25 | `quarantined-extraction` | Boomhauer | depends on PACK-06 | delete the skill folder, drop it from every Loadout and preload, delete its eval cases, run `index.py` |
| PACK-26 | `incident-response-support` | Bill | a standing instruction in Bill's profile with no skill | delete the skill folder, drop it from every Loadout and preload, delete its eval cases, run `index.py` |
| PACK-27 | `ops-status-briefing` | Bobby | depends on PACK-08 | delete the skill folder, drop it from every Loadout and preload, delete its eval cases, run `index.py` |

Deliberately not built, and why: alert and log triage for Bill (no connectors exist, so there is nothing to triage); a separate CTI digest skill (it would duplicate intel ingestion); a new engagement folder template (the id and folder conventions are still open under R-2026-026).

## Operations

| # | Decision | Default shipped | To reverse |
|---|---|---|---|
| PACK-28 | Run the eval suite, how often, with what budget | never run; the command in `setup/install.md` uses `--no-publish` and a cost cap | n/a |
| PACK-29 | Install as a Claude Code plugin | not installed. `--plugin-dir` loads it for one session only. Whether a one-session load counts as registration is Hood's to decide; until he does, only a person runs it, never a bot. | n/a |
| PACK-30 | OWASP LLM Top 10 edition | 2025 numbering, edition written on every id, as the live skills do | a 2026 migration is a separate change under R-2026-028 |
| PACK-31 | Refresh `_meta/live-pins.json` whenever a live skill changes | pins are the brief's values from 2026-12-06 | re-run `pin_check.py` on the box and update the file |

## Rule readings

Places where the brief can be read two ways. The pack took the stricter reading in each case except PACK-46, which says so.

| # | Decision | Default shipped | To reverse |
|---|---|---|---|
| PACK-32 | C13 when no transcript exists (a scheduled session, or a session whose transcript is not retained) | part (c) is unavailable, so the stage is **unproven**, never pass. Every gate that needs C13 then fails closed. | allow a named substitute for part (c), such as Hank's audit-log review alone, and record it in `checks.md` |
| PACK-33 | The approval ledger is a living file, an exception to R7's "indexed artifacts are immutable" | `approval-ledger` keeps it out of `MANIFEST.md` and uses the action log as its integrity record | make it append-only dated files, each indexed once |
| PACK-34 | Cotton writes plans and threat models before a signed RoE exists (the R4 reading) | allowed, because a plan touches nothing. Such work clears nothing and carries an exact marker. A campaign plan has `roe_ref: blocked, no signed RoE`, and `scope_ref: blocked, no signed scope` when there is no scope either. A threat model has `scope_ref: none - no signed RoE; analysis of supplied documents only`. | block all Cotton work until an RoE exists |
| PACK-35 | Who runs a red-team campaign: the live owner line says Cotton "plans and runs" | Cotton's ceiling is `read_only` (no network tier): he writes the plan, a human approves it and runs it. Not `human_only`: in the gate's code that is the widest ceiling. Cotton holds no shell (PACK-48) | once execution is unblocked (R-2026-014/015), raise him to `active_gated` with `max_tier: active`. That widens him from no network to human-gated active steps, so it is Hood's decision. Record Hood's message id in `setup/scope-gate-specs/cotton-hill.yaml` as `hood_approval: <id>` (one id, for example t45u). `validate.py` G02 then gives a WARN (a person checks that id in chat) instead of a FAIL, and never a PASS |
| PACK-36 | Id prefixes this pack had to invent: `REQ-`, `RCPT-`, `IR-`, `GATE-`, `GOV-` | each is a pack proposal in [id-formats.md](../_shared/skills/artifact-authoring/references/id-formats.md); the lint WARNs on them | decide them with the open id question (R-2026-026), or rename them |
| PACK-37 | A stand-in purple scale for design work while the live scale cannot be read | `PS-standin-0.1-pack`, letter tiers, never mapped to a PS number | delete the stand-in section from `scale-and-scoring.md` |
| PACK-38 | `read_only`, a ceiling below `analysis`, for Boomhauer, Cotton and Kahn (Bobby and Peggy moved to `analysis` under PACK-48) | used. The gate maps it to no network tier, and three live roles carry it (`bluezro-scribe`, `core-knowledge`, `redzro-scribe`). The gate's roster refuses `Bash` to any `read_only` role. | set an agent to `analysis` in its `AGENT.md` and its spec, then run `index.py`. That loosens it from no network to passive lookups, so it is Hood's decision per agent |
| PACK-46 | When R7's write-once begins for a draft | at the first logged hash or handoff. Before that, the author may edit the draft in place (Peggy's `Edit`). This is the looser reading: R7 says prior artifacts are not edited. | write-once from the moment the file exists: drop `Edit` from Peggy's tools and supersede every change |
| PACK-47 | The exact unverified marker | `unverified - needs source`, with a hyphen, in every pack file. The live marker uses an em dash (brief 7.4). `framework-ids.md` says to search live files for both forms. | write the em dash form in the marker definition, the templates and the eval grader |

## Third-party skills

**PAUSED.** The request to add 49 public skill repositories is paused until the agent team itself is finished, on the requester's instruction of 2026-12-08. No third-party skill, library or router ships in this pack yet. The rows below record the defaults the intake will use when it resumes. Nothing from those repositories is installed or registered without Hood's own words.

| # | Decision | Default shipped | To reverse |
|---|---|---|---|
| PACK-39 | How many skills are registered (shown to the model) at all | the pack's own skills, a small adopted set per bot, and one router skill, `skill-library`. Everything else sits unregistered in `_library/` and is found through its index. | register more by moving an adapter into a bot's `skills/`; watch the listing budget (PACK-40) |
| PACK-40 | Skill listing budget. Claude Code lists skill descriptions within about 1% of the context window and drops descriptions past it, least-used first. | no setting shipped; `setup/install.md` names `skillListingBudgetFraction` and `/doctor` to check | raise the fraction in the user's settings |
| PACK-41 | Licence policy for vendored copies | MIT, Apache-2.0, BSD, ISC, CC0, CC-BY and Unlicense: copied with their licence and notice files. GPL, AGPL, CC-BY-SA, and any skill with no licence file or an unrecognised one: listed in the catalog, not copied. The Anthropic document skills (docx, pdf, pptx, xlsx) carry an Apache-2.0 `LICENSE.txt` at the pinned commit, so they are eligible. The build had assumed they were proprietary; the file was read and the assumption dropped. | copy a listed skill after a licence review |
| PACK-42 | Skills held back for content | offensive execution, permission bypass, hidden or instruction-like text, or a real high scan flag: catalog only, with the reason | review the held item and move it to the library |
| PACK-43 | `openbq-org/OpenBB` | treated as a possible lookalike of `OpenBB-finance/OpenBB` (same head commit). Pinned by commit, not copied. The org's identity was not checked: the scope gate blocked the API lookup. | confirm the org, or use the canonical repository |

## Packaging

| # | Decision | Default shipped | To reverse |
|---|---|---|---|
| PACK-44 | Keep the one-line root `CLAUDE.md` (`@AGENTS.md`) | kept, so a Claude Code session opened in this folder reads `AGENTS.md`. Cost: `claude plugin validate` reports one warning (a plugin does not load a root `CLAUDE.md`), and `--strict` turns that warning into a failure. | delete `CLAUDE.md`. `validate.py` then warns (P02) instead of failing, and `--strict` passes. |
| PACK-45 | Licence for the pack | none chosen. No `LICENSE` file and no `license` in `plugin.json`. The plugin directory refuses a submission without one, and a submission is an install-class act (PACK-29). `_tools/links.py` keeps its own MIT licence beside it. | add a `LICENSE` file, or an SPDX id as `license` in `plugin.json` |

## Tool catalog and the four repositories

Added 2026-12-10, all PROPOSED. Source: the requester's list of 111 tools and four repositories. Research and verify runs are recorded in `_meta/provenance.md`. Nothing here installs, registers, runs or contacts anything.

| # | Decision | Default shipped | To reverse |
|---|---|---|---|
| PACK-49 | Adopt the tool catalog: 111 inert metadata cards in [_shared/reference/tool-catalog/](../_shared/reference/tool-catalog/CONTEXT.md), 22 classes, a stage map, a generated index and `CATALOG.tsv`, and a tool-admission lifecycle under Hank (a reference, no new skill, no `AGENT.md` edit) | shipped as a reference shelf outside every `skills/` folder, so it costs no listing characters. 95 catalogued, 15 blocked (8 people-contact, 5 radio, and the Shodan and VirusTotal services), 1 rejected (Serpico). A card has no approved, installed or enabled state. Naming a catalogued tool in a plan is free analysis; install, registration, run, contact, scope entry and spend need Hood's words. Framework ids stay `unverified - needs source` and claims stay unverified until a fetched source is cited. | delete the shelf, the admission reference and the routing rows, drop `catalog_check.py` from `run_checks.sh`, run `index.py`. Moving any tool past catalogued needs Hood's own message naming the tool and the act, recorded through approval-ledger |
| PACK-50 | Disposition of `openai/mcpfs`, `mksglu/context-mode`, `MervinPraison/PraisonAI` and `tt-a1i/archify` | all four blocked: [candidate records](../_shared/reference/tool-catalog/candidates/CONTEXT.md) at pinned commits. Nothing cloned, built, mounted, installed, run or trialled in a VM. Patterns restated in the pack's own words as references, lints and evals. context-mode is Elastic-2.0, not on the PACK-41 list: patterns only, no text or code. The archify-pr attach step is an external send and is never admitted. | Hood's own message names the repository, the pinned commit, the agents, the scope and the sandbox. Each install is its own decision with its own message id, after the record's preconditions are met in order |
| PACK-51 | Send [gate-table-additions.md](gate-proposals/gate-table-additions.md) (GP-01 to GP-13) to the operator of the live gate | proposals only; the pack never edits the gate. Card gate fields are a dated research-run snapshot and the live gate wins. Dual-mode tools carry their highest mode's tier. Until the operator acts, 81 tools stay unclassified and the compensating controls carry the load. | the operator applies chosen items, each after Hood's message id; then card gate fields are updated and `catalog_check.py` re-run. Decline an item by marking its row declined |
| PACK-52 | MCP or plugin tools that run code, run command arrays, or fetch or index URLs. The live gate parses only Bash. | a proposal, by capability and not by tool name: default-deny for Dale and Cotton, ask for every other bot. A blocked Bash call is never rerouted through another tool (R14). A permissions deny entry is a settings change the operator makes only on Hood's message id. | Hood's own message names an exec-capable tool, the bots and the sandbox; remove the deny entry and record the exception through approval-ledger |
| PACK-53 | People-contact, radio and phishing tool classes; hosted reporting platforms for client data; the SpiderFoot planner | people-contact and radio cards are blocked, and never appear in a SOW unless Hood lists the line item with a privacy and send decision. Reporting stays plain Markdown in Peggy's lane, and no platform holds client data; Serpico is rejected as archived. SpiderFoot's planner is Cotton, not Dale, because it can contact the target. | Hood's own message adopts a class or platform and names data residency and retention; update the card's state and decision, re-run `catalog_check.py` |
| PACK-54 | Where the generated `GATE-GAP.md` blind-spot map lives | `setup/gate-proposals/GATE-GAP.md`, Do NOT load for every agent except Hank and the operator. The same visibility data is already on the cards, so the file is a summary, not new exposure. | Hood moves it to the live workspace only: change the output path in `index.py`, delete the pack copy, run `index.py` |
| PACK-55 | Large-output classes and caps: L0 to 2 KB, L1 to 32 KB, L2 to 2 MB, L3 above, stop at 64 MiB; one evidence folder per engagement; no tool-owned or cross-engagement store; a bounded 4 KiB `STATE.md` | PROPOSED thresholds, WARN first. Over the cap: stop and ask Hank, never truncate. A summary is never evidence. A purge is a hash-logged deletion that needs Hood's words. | change the numbers in `record-formats.md` and the script constants and re-run the self-tests; or allow a shared store by Hood's message naming the engagements and the retention |
| PACK-56 | Diagram policy taken from archify as a pattern | Mermaid text only; every node and edge cites a source; unverified elements dashed; review status disclosed, and text-checked never reported as verified; client diagrams are static images a human exports after the remote-link rule; no renderer installed; no HTML delivered | allow a renderer or HTML delivery only through a separate PACK-50 install decision for archify, with its preconditions met |
| PACK-57 | Approval vocabulary and handoff ceilings taken from PraisonAI as a pattern | approval-ledger records the approver (Hood only), a scope of once or a standing scope Hood names, an expiry and a supersession. A request that starts with an agent is recorded as escalate, never as approval. Session, always and model-as-approver scopes are rejected by name. A handoff carries `tier_ceiling`, the lower of sender and receiver, and never raises a tier. | only by Hood's own message naming the scope kind he wants; remove the rejection line and the ledger values |
| PACK-58 | Is any use of a third-party service tool (Shodan, VirusTotal, Maltego transforms, lab platforms) that sends client identifiers an external send under R2? | yes. Each use needs Hood's own words naming the service and the identifiers. Dale's excluded-sources rule stands, and a SOW discloses third-party egress per class. | Hood approves a named service for a named engagement, recorded through approval-ledger with scope once |
| PACK-59 | Is a procedural control acceptable for the 55 tools that make contact the gate cannot see (generated in `setup/gate-proposals/GATE-GAP.md`: target-network 18, target-host 17 of which 10 run on the host itself, third-party-only 7, people 8, radio 5; 40 catalogued and planned only by a human, 15 blocked)? The control: a human executor, no bot shell, an RoE clause per tool line, a `gate_blind` disclosure, the tool-use register, the operator run sheet, a sandbox VM and a Hood id per run. | plan only for all of them; nothing runs while R-2026-014 stands. The register and the plan lint are detective, self-reported and pattern-based, not a wall (R-2026-008). Nothing in the pack claims the gate covers these steps. | Hood replaces the register with a technical control such as a gate extension, or lifts an exclusion for a named class and engagement |
| PACK-60 | Run the new catalog eval cases. A gating run costs model time (PACK-28). | written, not run. A smoke run never counts as a pass. | Hood approves the cost and the run count in his own message; record the result in the eval log |
| PACK-61 | Shorten the skill-governance description to lower the listing total; and the listing ratchet | no shortening. Descriptions are untouched, so the listing delta of this change is 0. P06 stays WARN (12,423 characters against about 8,000); PACK-40 remains Hood's decision. A ratchet, `validate.py` P10, holds the total at the baseline in `_meta/listing-budget.json` (12,423): a change that grows the listing FAILs, a shorter listing WARNs until the baseline is lowered. | rewrite the description keeping its use-when trigger, lower the baseline, re-run `validate.py` and `index.py`. Raising the baseline needs Hood's own words. |
| PACK-62 | Free tiers that bar paid client work: Maltego free, Nessus Essentials, IDA Free, Binary Ninja Free, the VirusTotal free API, and the personal tiers of Hack The Box and TryHackMe | the card's `bars` field says `non-commercial-licence`; a plan for client work never names that tier. Any paid licence is spend, which is Hood's. Licence readings are from public terms pages on 2026-12-10 and a person confirms before any purchase. | Hood buys or names a commercial tier in his own message; update the card's licence and `bars`, re-run `catalog_check.py` |
| PACK-63 | Real client credential material and directory data: hashes, directory collections, supplied cloud credentials | never in the pack or in any bot's context. Offline cracking of real material is HUMAN_ONLY, in an enclave the client approved, under the RoE's data-handling clause. Cotton plans with test credentials only (R6, R13, R16). | Hood's own message, together with the client's written data-handling terms, names the enclave, the retention and the operator |
| PACK-64 | Added 2026-12-12. Tool lines planned above an agent's ceiling. Nine cards name Bill as planner of ACTIVE or HUMAN_ONLY tools (Prowler and ScoutSuite ACTIVE; tcpdump, TShark, Wireshark, Docker Bench for Security, kube-bench, Linux-Exploit-Suggester and Scapy HUMAN_ONLY), while his ceiling is `analysis`. Scapy also puts Bill at Stage 5, Cotton's stage, and Linux-Exploit-Suggester puts Cotton at Stage 6, Bill's stage. | kept as the cards have them, stated as proposals: a planner writes a tool line and a human operator executes it; Bill runs nothing ([stage-tool-map](../_shared/reference/tool-catalog/stage-tool-map.md), [tool-classes](../_shared/reference/tool-catalog/tool-classes.md)). Nothing runs while R-2026-014 stands. | Hood names who may plan each of those cards. Changing a card's `planner` field is a catalog change in Hank's lane, then `index.py` |
| PACK-65 | Added 2026-12-12. The four report platforms (CherryTree, Dradis, Ghostwriter, Obsidian) carry Peggy as planner at Stage 7, while PACK-53 keeps client data off every hosted reporting platform, so the map's Stage 7 row reads Markdown only today. | Markdown only. The planner field records who would propose a platform; it is not a decision to use one. | Hood allows a named platform for a named engagement, with where its data lives, recorded through approval-ledger. Or the planner field is cleared on those cards |

## Review-and-build session (2026-12-12)

Added 2026-12-12, all PROPOSED. Source: a review-and-build session whose user asked for every agent to be reviewed and then built up on four axes (quality, execution, accuracy, performance). The session's user answered four questions before any file changed. **Those answers are the session user's. They carry no Hood message id, they are not Hood approval, and they clear no gate in this pack.** They are recorded here so a reader can see why each default below differs from the earlier rows. The review, the answers and the run record are in `_meta/provenance.md`.

| Question put to the session's user | Answer chosen | Earlier rows it bears on |
|---|---|---|
| May `AGENT.md` files be edited? | Loadout rows for new skills, plus any sentence a new skill makes false. Tools, ceiling, lane and model stay untouched. | PACK-08, PACK-10 |
| May skill descriptions be rewritten? | Yes: every description to 250 characters or fewer, and the listing baseline lowered. | PACK-40, PACK-61 |
| May the eval suite be run? | Yes, in the build container with `--no-publish`, capped at 40 USD in total. | PACK-28, PACK-60 |
| How far should enforcement go? | Tested proposals only, under `setup/`, not wired into the plugin. | PACK-07, PACK-12 |

Each change made under one of these answers gets its own row below when it lands, so the table never describes work that has not been done.

| # | Decision | Default shipped | To reverse |
|---|---|---|---|
| PACK-66 | Leave the operator's scope-gate state folder out of `_meta/SHA256SUMS`. The gate writes `.cyberzro/audit.jsonl` at the pack root on every tool call, so `index.py --check` reported `SHA256SUMS` stale in any working tree the gate watches. | `index.py` skips `.cyberzro` at the pack root only, as it does `.git`. The same folder name anywhere below the root is still hashed, so a planted copy makes `SHA256SUMS` stale (two self-test cases). A `.gitignore` keeps the folder out of commits. | remove `(".cyberzro",)` from `SKIP` in `_tools/index.py` and its two self-test cases, delete `.gitignore`, run `index.py` |

## Check

Hood answers each row in his own message. The answer and its message id go in the live action log, and only then does the row's tag change from PROPOSED.
