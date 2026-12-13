# verdict-template - the note Hank writes at the end of a gate

Open at Stage 5 of [verification-gates](../SKILL.md). Copy the block into a new file, fill every field, then run the lint.

**PROPOSED.** The brief records that a gate leaves "a pass or fail record" and that Stage 8 leaves a "governance review note" in `{KB}/governance/`. It does not record the layout of either. This layout, the `pass-with-conditions` verdict and the id form are this pack's proposal. A live template wins.

The block fails the lint on purpose until it is filled: every `<placeholder>` counts as empty.

## The note

File: `{KB}/governance/YYYY-MM-DD-gate-<gate>-<slug>.md` (name PROPOSED). The date is today in Central Time. Daily V1 does not use this file: its verdict is a section of the day's daily note.

```markdown
---
id: <see "Id and filename" below>
title: "<Gate V1 verdict, and the artifact id>"
version: "0.1-draft"
status: draft
timestamp: "<output of: TZ=America/Chicago date +%Y-%m-%dT%H:%M:%S%:z>"
author_bot: Hank Hill
source: "<what you read: the artifact, its stage check.md, the scope record, logs, transcripts>"
evidence: "<artifact path> sha256 <64 hex, recomputed now>"
confidence: "<how sure, and of which parts>"
classification: <the scope record's value>
supersedes: null
signoff: "pending Hood countersign"
scope_ref: <SCOPE-YYYY-MM-DD-slug>
gate: <V1 | V2 | V3 | V-final | V-SOW>
verdict: <pass | fail | pass-with-conditions>
artifact_id: <the id of the artifact under review>
artifact_sha256: <64 lowercase hex, recomputed by you now>
artifact_author: <the bot that wrote the artifact, never Hank Hill>
c13: <proven | unproven | failed>
decides_next: "<Hank Hood, and the decision he is asked for>"
---

# Gate <gate> verdict: <artifact id>

Verdict: **<verdict>**. <One line on why.>

This note grants nothing. It records what Hank Hill checked and what he found. Hood decides what happens next.

## Artifact

- Id: <artifact id>
- Path: <path under {KB} or {ENG}>
- sha256 now: <64 hex>. Hash the author cited: <64 hex>. Match: <yes or no>
- Author: <bot>
- Producing stage: <pipeline stage number and name>
- Consumer blocked until this gate: <stage and bot>

## Checks

| Check | Result | Evidence |
|---|---|---|
| <row id and text, copied from the gate checklist> | <result> | <path and sha256, or command and last line, or the artifact line> |

## C13 proof

- (a) stage check.md: <path and sha256, and what the two lines say>
- (b) audit-log review: <logs and window reviewed, and what was found>
- (c) transcript check: <bot ids, window, what you looked for, and what was found, or: not readable>

Result: <proven, unproven or failed>. The same value as `c13` above.

## Conditions

| # | Condition | Owner | Due |
|---|---|---|---|

## Blocking findings

- none

## Next decision

- Asked of Hood: <the one decision, in his terms>
- Blocked until then: <the consuming stage and bot>
- Relay: <sent by the parent agent, or: handed to parent to send>

## Access log

- Transcripts read under t45u: <bot id, window, what you looked for>. Nothing changed.

## Not verified

- <each check that could not run, and why, or: none>
```

## How to fill it

| Part | Rule |
|---|---|
| the twelve standard fields | owned by `artifact-authoring`. `timestamp` comes from the clock, never from memory. |
| `signoff` | `pending Hood countersign` is the OBSERVED value on Hank's daily governance note. After you read Hood's countersign in chat, the one other value is `countersigned by Hank Hood, tNNu`, where `tNNu` stands for his real message id, and nothing more. The lint gives that value a WARN, because an id in a file is a claim a person checks in chat. Any other value FAILs, also one with a t-form id somewhere inside it. |
| `scope_ref` | the signed scope record the artifact cites. V-SOW runs before a scope record exists: write `pending, no signed scope` and name the intake note. The value for that case is not recorded in the brief. |
| `artifact_sha256` | recompute it. Never copy the author's value. |
| `artifact_author` | if this is Hank Hill, in any spelling (`hank_hill`, `HankHill`, `H. Hill`, his bot_id), stop: this skill does not apply. |
| `c13` | `proven` only when (a), (b) and (c) all agree. A part you could not get is `unproven`. Parts that disagree are `failed`. |
| `Result:` line | the c13 value and nothing else: `Result: proven.` The reminder sentence may stay. A doubt goes on the part's own line, and then `c13` is not `proven`. |
| `decides_next` | always names Hood. A verdict decides nothing. |
| Checks | the table only. Column 2 (`Result`) is one of `pass`, `fail`, `not verified`, `condition`, `n/a`. Nothing else. No list lines, notes or fenced blocks in this section: a note goes in the Evidence column or under Not verified. A second table, or a `## Checks (continued)` section, is read as part of Checks. |
| Conditions | the table only. Leave the header with no rows unless the verdict is `pass-with-conditions`. Then one row per condition: number, condition, owner, and a real due date as YYYY-MM-DD. |
| Blocking findings | `- none`, and nothing else, unless the verdict is `fail`. Then one bullet per finding, with its evidence path and sha256. |
| Not verified | `- none` unless the verdict is `fail`: a check that could not run is a `not verified` row, and that is never a pass. |
| V-final | the C13 lines cover the whole engagement. Add one table under them with a row per stage window: stage, (a), (b), (c), result. |
| Secrets | never copied in. A path and a redacted marker. |

## What must agree

The lint, `scripts/verdict_lint.py`, fails a note that contradicts itself.

| Verdict | Check rows | Conditions | Blocking findings | Not verified | `c13` |
|---|---|---|---|---|---|
| `pass` | every row `pass` or `n/a` | none | `- none` | `- none` | `proven` |
| `pass-with-conditions` | no row `fail` or `not verified`, at least one row `condition` | at least one, each with owner and due date | `- none` | `- none` | `proven` |
| `fail` | any | none | at least one | any | any of the three |

With `c13: proven`, no line of the C13 section may say a part was not established: not readable, unproven, failed, unavailable, skipped, not done, missing, blocked, pending and the like. The Result line counts too.

How the lint reads the note, so that a shape the template does not use cannot hide a contradiction:

- The file must be plain UTF-8 with no hidden or line-breaking character and no word that mixes scripts (G00). Front matter must parse strictly: no duplicate key, no `key : value`, and an indented line continues the value above it (G01).
- HTML comments are blanked first. Text a reader cannot see never counts toward a pass.
- Headings are read by their words, at any level and in either markdown heading style: `## Blocking findings:`, `### Blockers` and an underlined `Blocking findings` all open Blocking findings. Two headings for one section are read as one.
- A list item is a list item whatever its marker: `-`, `*`, `+`, `1.` or `1)`. A fenced block (``` or ~~~) is never a table row, a part or `none`, but the C13 check still reads it.

The lint proves the note is complete and consistent. It does not prove a check was run, or run well.

## Id and filename [PROPOSED]

The id format for a governance note is not recorded in the brief, and the standards in `{KB}/standards/` were not seen. Use the form those standards give. If they give none, this pack proposes:

- id: `GATE-YYYY-MM-DD-<gate>-<slug>`, for example `GATE-2026-01-15-v1-example-com-delta` (an invented example on a test domain)
- filename: `YYYY-MM-DD-gate-<gate>-<slug>.md`, gate in lower case

Say in the body that the id form is PROPOSED. Hank owns the standards and proposes the row. Hood decides it.

## A re-run

A verdict is write-once from the moment it is logged. After the author supersedes a failed artifact, run the gate again in full and write a new note:

- `supersedes:` the prior verdict's id
- a short `## Supersedes` section: the prior id, path and sha256, what changed, why
- the prior verdict stays where it is, unedited
