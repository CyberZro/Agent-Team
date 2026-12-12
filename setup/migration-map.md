# migration-map - from the flat live skills folder to agent shelves

One job: say what would move where in the live workspace, what points at each thing, and in what order to do it safely. This is a proposal. **Nothing here has been done, and no step may be done without Hood's own words naming it.** Writes under `{WS}` are Hank Hill's.

Roots: `{WS}` = `/workspace/cyberzro`, `{KB}` = `/workspace/knowledge-base/shared-cache`.

## Inventory (from the brief, not re-observed)

| Live path | Role in ICM terms | Note |
|---|---|---|
| `{WS}/AGENTS.md` | catalog | v0.11; section 4a lists the skills |
| `{WS}/CONTEXT.md` | catalog and rules | 0.9-draft |
| `{WS}/skills/<name>/` (twelve, flat) | factory | each `SKILL.md`, some `references/`, ten check scripts |
| `{WS}/engagements/` | product | not touched by this pack |
| `{WS}/governance/` | product | risk register, action logs, evidence; not touched |
| `{WS}/handoff/` | catalog | `CLAUDE.md` router, `STATUS.md`, `NEXT_ACTIONS.md` |

## Target homes

| Live skill | Proposed home | Why |
|---|---|---|
| `roe-least-agency` | `_shared/skills/` | every bot loads it |
| `engagement-pipeline` | `_shared/skills/` | every bot reads it before a stage |
| `intel-ingestion-graph-promotion` | `_shared/skills/` | Dale and Bill write notes, Hank promotes |
| `purple-scale-and-test-suite` | `_shared/skills/` | Cotton, Bill and Hank each run part of it |
| `risk-register` | `bots/hank-hill/skills/` | single writer |
| `daily-governance-integrity-audit` | `bots/hank-hill/skills/` | Hank only |
| `client-asset-record-library` | `bots/hank-hill/skills/` | Hank owns and verifies; others read or draft |
| `passive-recon-delta` | `bots/dale-gribble/skills/` | Dale only |
| `red-team-campaign` | `bots/cotton-hill/skills/` | Cotton only |
| `detection-engineering` | `bots/bill-dauterive/skills/` | Bill only |
| `report-generation` | `bots/peggy-hill/skills/` | Peggy only |
| `proposal-sow-generation` | `bots/peggy-hill/skills/` | Peggy only |

The fifteen new skills have no live path. Each is added, not moved, and each needs its own approval.

## Referrers: what points at the live skill paths

A file with a live referrer is held, or moved only if every referrer changes in the same step.

| Referrer | Known from the brief | Must be checked on the box |
|---|---|---|
| `{WS}/AGENTS.md` section 4a and the routing paragraph | yes | exact text |
| `{WS}/handoff/CLAUDE.md` | yes: exact check commands with skill paths | every command line |
| `{WS}/handoff/STATUS.md` | yes: embeds hashes of `AGENTS.md` and `CONTEXT.md`, and script results | regenerate and re-validate after any change |
| The ten check scripts | yes: invoked by absolute path | whether any script hardcodes a sibling skill path; `daily-audit-check.sh` reads `CZ_SKILLS`, `CZ_GOV`, `CZ_AGENTS` |
| The daily audit's skills-per-bot spot check | yes: stage 4 of the audit | what layout it assumes |
| Recorded routines (06:00, 23:00, 6 PM, 8 PM, 9:30 AM, roll call) | yes: they exist | whether a routine prompt names a skill path. Changing a routine needs Hood (R11). |
| Bot profiles | yes: standing instructions | whether a profile names a skill path. Do not modify profiles. |
| Bobby's second-brain SOP | yes: `Workflows/Engagement-Lifecycle.md` | whether it links into `{WS}/skills/` |
| `{KB}/MANIFEST.md` | not known to index `{WS}/skills/` | confirm before any move |
| Consumers outside both trees | unknown | only the owner can list them. Ask Hood. |

## Options

**Option A, recommended first: overlay, move nothing.**
Add `bots/` (agent records plus the new per-agent skills) and `_shared/` (new shared skills and the pack's reference snapshots) beside the live `skills/` folder, plus `_meta/schema.md` and `_templates/`. Every link from a copied file into a live skill points at its existing flat path. No live file moves, so no referrer breaks. `AGENTS.md` gains a pointer to the `bots/` folder, and `STATUS.md`, which embeds the hash of `AGENTS.md`, is regenerated (step A6). Nothing else is regenerated.
Measured, not assumed: a scratch run on 2026-12-10 copied all eight agents and the 15 new skills next to stub live skills. Copying only the agents and skills left 60 links dead. With the reference files copied too (A4) and 53 links repointed (A5), 0 were dead. The stubs held only `SKILL.md`, so on the box some links will point at a live file rather than at its `SKILL.md` fallback.
Cost: two shelf layouts until option B. Rollback: delete the added folders and files, and revert one line.

**Option B, later and only if A proves out: move, one skill at a time.**
For each skill: copy to the new home, verify parity, update every referrer in the same change, leave a one-line pointer file at the old path, re-run the skill's check script, regenerate `STATUS.md`.
Cost: every referrer above must be found and changed. Rollback: restore the old folder from the copy, revert the referrers.

Do not do B for the four skills with the most referrers (`roe-least-agency`, `engagement-pipeline`, `daily-governance-integrity-audit`, `risk-register`) until the other eight have moved cleanly.

## Steps for option A

Each step is one change with one action-log entry: path, prior sha256, new sha256, Central Time, Hood message id.

| # | Step | Gate before it | Check after it |
|---|---|---|---|
| A1 | On the box, run `python3 -I -B _tools/pin_check.py --require-present` from this pack | none (read-only) | 26 pins `MATCH` and `0 FAIL` (a FAIL line means the pins file itself is broken: fix it before trusting any MATCH). Any `DRIFT`: read the live file and reconcile the re-derived skill first. |
| A2 | Reconcile each re-derived skill against its live body | none (read and propose) | a diff note per skill: what the live file has that the re-derived one lacks, and the reverse |
| A3 | Hood chooses which agent records and which new skills to adopt | **Hood's words, naming them** | the list is written in an action log with the message id |
| A4 | Hank copies the approved `bots/<name>/AGENT.md` files and approved new skills into `{WS}`, unchanged. With them he copies the pack files those skills cite: `_shared/reference/`, `_meta/schema.md` and `_templates/` (the last two are `skill-governance` inputs). Re-derived skills are not copied | Hood's words from A3 | each copied file's sha256 matches its line in this pack's `SHA256SUMS`: a copy, not an edit. Links into re-derived skills do not resolve yet, so do A5 in the same sitting |
| A5 | Hank repoints every link in a copied file that leads into a re-derived skill's folder, at the same file on the flat shelf, `skills/<name>/...`. That covers the Loadout rows in `AGENT.md` and the links in new skill bodies and their references. Where the live skill has no such file, the link points at the live skill's `SKILL.md`, and the A2 diff note records what the new skill loses. Each repointed file is an edit: log its prior and new sha256 | same | (1) `python3 -I -B _tools/validate.py {WS} --migrated`, run from this pack, prints 0 FAIL: every Loadout link resolves inside `{WS}`, every preload exists, no re-derived skill was copied (V02), no name sits on both shelves (V03). It names the pack-only checks it skips. (2) `python3 -I -B _tools/links_check.py {WS}/bots` and the same for `{WS}/_shared` each end `0 broken`: the Loadout check alone misses links in skill bodies. If either fails, revert A5 and A4 |
| A6 | Hank adds one routing line to `{WS}/AGENTS.md` that points at the `bots/` folder, and regenerates `STATUS.md`. Not at `bots/_index.md`: the pack's index lists all eight agents, and running `index.py` on `{WS}` would write `_meta/skills-registry.json` and a `SHA256SUMS` over the whole live tree | same | `STATUS.md` re-validates; all live check scripts still print 0 FAIL |
| A7 | Indexing any of it in `{KB}/MANIFEST.md` | **Hood's words again**: there is no standing approval to index | head hash recorded with the message id |

Stop at the first failed check. Do not repair forward: revert the step and report.

## What is not migrated

- The re-derived `SKILL.md` bodies. On the box the live body is the skill; the re-derived text is a second reading to reconcile against, then discard or merge by superseding.
- Front matter style. Live skills carry `version` and `status` at the top level; this pack carries them under `metadata` for portability. Claude Code accepts both. Changing the live files' front matter changes their hashes: decide once, in [decisions.md](decisions.md).
- Anything in `engagements/`, `governance/` or the knowledge base.

## Check

Hood reads this map against the referrer table and names the option. Until then the live tree is unchanged.
