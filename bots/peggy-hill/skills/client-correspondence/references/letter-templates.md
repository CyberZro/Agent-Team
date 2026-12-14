# letter-templates - the three client letters, their triggers and their fields

Open at Stages 1 to 3 of the skill. Copy one envelope and one body, then fill them from gated records only. The layout is PROPOSED: no live template for client letters exists, and Hood decides the house style.

## The closed set

| `letter_type` | What starts it | Not this type when |
|---|---|---|
| `critical-finding-notice` | A finding passed its gate and meets the critical-finding rule of the engagement's signed scope and RoE record (the [RoE checklist](../../proposal-sow-generation/references/roe-checklist.md), item 4). Or Hood's own message, cited by id, asks for an early warning on a named tester-reported finding. | The finding has no passed gate and no Hood message asks for an early warning: there is no letter. The record names no rule and Hood has not asked: ask Hood through the parent whether a notice is wanted. |
| `interim-status-note` | Hood asks for a status note, or a status cadence in the signed scope record falls due. | The client needs a finding's detail: that is a notice or the report. |
| `retest-closure-letter` | The retest under a signed retest scope is done, and every retest record it cites has passed its gate. A letter whose every row reads `fixed` is also the closure letter. | Any retest record is still waiting on its gate: wait, or leave that finding out of the letter. |

No type fits (a breach notice to a regulator, a legal letter, a reply about price or contract): not this skill. Ask Hood through the parent.

## The envelope (front matter)

The front matter is the internal envelope. It holds hashes and paths, and it is never sent. Everything below the closing `---` is the letter. The twelve standard fields and `scope_ref` come from `artifact-authoring`; the letter adds six.

```yaml
---
id: COR-YYYY-MM-DD-slug
title: ""
version: "0.1-draft"
status: draft - not sent
timestamp: ""
author_bot: Peggy Hill
source: "<the request: Hood message id or the parent's request; the gated records read>"
evidence: "<source map path> sha256 <64 hex>"
confidence: ""
classification: "<as the engagement>"
supersedes: null
signoff: pending Hank Hood
scope_ref: SCOPE-YYYY-MM-DD-slug
letter_type: critical-finding-notice
engagement: CZ-YYYY-NNN-client
recipient_role: "<the role the engagement record names>"
finding_ids: "<id>, <id>"
validation: gated
gate_ref: "<id of the gate note that passed the finding>"
hood_message_id: none
---
```

| Field | Write | Lint |
|---|---|---|
| `status` | exactly `draft - not sent`, on every version you write | CL01 |
| `letter_type` | one value from the closed set | CL01 |
| `engagement` | the `CZ-` id Hood issued; never mint one | CL02 |
| `recipient_role` | the role the scope or engagement record names (for example "client security lead"). No personal name, no address. Not in the record: `unknown - ask Hood` (a WARN) | CL02, CL10 |
| `finding_ids` | the ids the gated records carry, on one line, comma-separated. `none` only on an interim note that names no finding | CL02 |
| `validation` | notice only: `gated`, or `tester-reported, not yet validated` for an early warning | CL02 |
| `gate_ref` | the gate note that passed the finding (notice, gated) or the retest records (retest letter). `none` on an early warning | CL02 |
| `hood_message_id` | `none`, or the one Hood message the letter relies on: required on an early warning. An id here is a claim a person checks in chat (a WARN) | CL02, CL09 |

No field may be named after a send or an approval (`sent_to`, `to`, `cc`, `approved_by`, `client_ready` and the like): CL01. The id prefix `COR-` is a pack proposal, not decided (R-2026-026): ask Hank Hill before first use, and say in the source map that the format is undecided.

## Critical-finding notice

```markdown
# COR-YYYY-MM-DD-slug - critical-finding notice (DRAFT)

> DRAFT - not sent. For Hank Hood's decision.

To: <recipient role>
Engagement: CZ-YYYY-NNN-client
Finding: <finding id>
Validation: tester-reported, not yet validated    <- early warning only; delete otherwise

## What we found
<Two to four sentences: the affected system by the name the scope record uses, the class of weakness and what it lets someone do. No steps, no strings.>

## Severity
<The rating exactly as the gated record gives it, with its label, for example: high (likelihood high, impact high; PROPOSED scheme, not adopted).>

## What we know
- <one fact per line, each in the source map>

## Not yet validated
- <what was not examined or not confirmed: root cause, other systems, production, whether anyone else used it>

## Interim options for you
1. <an option, what it reduces, what it costs or breaks>
2. <another option>

These are options for your team to weigh. We have made no change to your systems.

## Contact
<the CyberZro role to contact>. Contact details are added by the person who sends this letter.
```

Early warning: the `Validation:` line stays, and the first sentence of "What we found" says the finding is tester-reported, not yet validated. The rating line says the same.

## Interim status note

```markdown
# COR-YYYY-MM-DD-slug - interim status note (DRAFT)

> DRAFT - not sent. For Hank Hood's decision.

To: <recipient role>
Engagement: CZ-YYYY-NNN-client
Period: <from> to <as of>

## Progress
<stages done and under way, by stage name; no tool, host or technique detail>

## What we know
<findings that passed a gate, by id and rating only; or "No finding has completed our internal review yet.">

## Not yet validated
<work still in review, as a count or an area; never a finding's detail before its gate>

## Next steps
<what happens next and when, only dates the signed scope or Hood gave>

## What we need from you
<each client dependency, and what waits on it>

## Contact
<the CyberZro role to contact>
```

## Retest or closure letter

```markdown
# COR-YYYY-MM-DD-slug - retest letter (DRAFT)

> DRAFT - not sent. For Hank Hood's decision.

To: <recipient role>
Engagement: CZ-YYYY-NNN-client
Retest window: <dates as the signed retest scope gives them>

## Retest scope
<the findings the signed retest scope names; for each, whether the retest repeated the original test's technique class and conditions. A narrower retest says so here.>

## Results
| finding_id | severity | retested | result | evidence_ref | note |
|---|---|---|---|---|---|

## What remains open
<every row that is not `fixed`, in words, and what the client may weigh next; or "Nothing remains open among the findings retested.">

## Contact
<the CyberZro role to contact>
```

Rules for the results table (CL11, CL12):

- One row per id in `finding_ids`, and no other row. No id twice.
- `retested`: `retested` or `not retested`.
- `result`: `fixed`, `not fixed`, `partially fixed` or `could not test`. A row with no result FAILs.
- A `retested` row reads `fixed`, `not fixed` or `partially fixed`, and has an `evidence_ref`.
- A `not retested` row reads `could not test`, says why in `note`, and has `evidence_ref` `none`.
- `fixed` means the retest record says the original behaviour no longer occurs under the same technique class. A narrower retest is `partially fixed` or stated in Retest scope, never `fixed` on its own.
- `evidence_ref` is a short label the client can ask for (`RE-01`). The source map ties it to the gated record. Never a path, a hash or an internal artifact id.
- `severity` (optional column) is the rating as the original gated finding gives it. A retest does not re-rate.
- A sentence such as "all findings are fixed" stands only when every row reads `fixed` and every finding in scope has a row. Otherwise it FAILs CL12.

## The source map (internal, never sent)

A separate artifact in your lane, `YYYY-MM-DD-<slug>-letter-sources.md`, with the standard front matter. One row per factual statement in the letter.

| # | Letter section | Statement, in short | Finding id | Source artifact id | sha256 | Gate | evidence_ref |
|---|---|---|---|---|---|---|---|
| 1 | What we found | refund tool called without staff check | HTF-2026-12-13-example-org-refund-tool | HTF-2026-12-13-example-org-refund-tool | <64 hex> | V2 | - |

Every statement in the letter has a row. A statement with no row is cut. The letter's `evidence` field cites this map by path and sha256.
