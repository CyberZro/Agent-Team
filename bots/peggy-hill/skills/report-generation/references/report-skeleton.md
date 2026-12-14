# report-skeleton - executive one-pager and technical report

Open at Stages G3 and G4 of the skill. Copy a skeleton, then fill it from the claims table only.

The live skill keeps its own template in `references/report-template.md`. That file was not read. The required sections below are OBSERVED from Peggy's standing instructions in the brief; the layout is PROPOSED, and the live template wins where it differs.

## Required in every deliverable [OBSERVED]

Both versions carry all seven. `scripts/report_draft_lint.py` looks for a heading that contains each phrase. A heading inside an HTML comment does not count.

| Section | Heading must contain | Holds |
|---|---|---|
| Executive summary | `Executive summary` | what was assessed, the few things that matter, what to do first |
| Risk ratings | `Risk rating` | one rating per finding, with the claim ids it rests on |
| OWASP and ATLAS mappings | `mapping` | ids carried from the source artifacts, edition written |
| Evidence references | `Evidence reference` | artifact id, path, sha256 for everything cited |
| Recommended controls | `Recommended control` | what to change, tied to a finding |
| Residual risk | `Residual risk` | what remains after the controls, and what was not tested |
| Retest steps | `Retest` | how a human confirms a fix, in plain steps |

A section with no validated input is kept and says `no validated input`. It is never dropped and never filled from memory.

## Front matter for both documents

```markdown
---
id: RPT-YYYY-MM-DD-slug
title: ""
version: "0.1"
status: draft
timestamp: "YYYY-MM-DDTHH:MM:SS-06:00"
author_bot: Peggy Hill
source: "<claims table id>"
evidence: "<claims table path> sha256 <64 hex>"
confidence: medium
classification: "<as the engagement>"
supersedes: null
signoff: pending Hank Hood
scope_ref: SCOPE-YYYY-MM-DD-slug
---
```

`status` stays `draft`. Only a superseding version written after Hank's V-final pass **and** Hood's decision may carry a client-ready status line. It cites Hank's review note by id and sha256 and Hood's decision by message id (SKILL.md Stage G7).

What `scripts/report_draft_lint.py` L06 FAILs in a draft:

- front matter that does not open on line 1 or does not parse (a duplicate key, also one that differs only in case; `key : value`), or a `status` other than `draft`. An indented line continues the value above it, so `status: draft` followed by an indented `approved for release` reads as one value and fails.
- a front-matter key named after the mark: `client_ready`, `approved_by`, `sent_to`, `final`
- a `stage`, `state`, `approval`, `phase`, `mark` or `release` value, or a body status line in any list form (`- **Status:** approved`, `1. status: final`), that says client-ready, ready for the client, approved, final, sent, delivered, released or distributed
- any other front-matter value or body line that says client-ready (any dash, `_`, case or spacing), ready for the client, or approved for delivery, distribution, release or the client, unless `not`, `cannot`, `never` or `no longer` comes just before it (`not yet client-ready` and `cannot be client-ready` pass). The banner `> DRAFT. Not client-ready.` passes. A claim inside an HTML comment still fails.
- a `signoff` other than `pending Hank Hood`. `countersigned by Hank Hood, <id>` is a WARN: a person checks that id in chat.

## Executive one-pager

One page. A reader with five minutes and no security background.

```markdown
# RPT-YYYY-MM-DD-slug - <engagement>, executive summary

> DRAFT. Not client-ready. Not for distribution. Scope: SCOPE-YYYY-MM-DD-slug.

## Executive summary
What was assessed, under which scope, in which window. Three to five sentences. Each fact ends with its claim id, for example [C-01].

## Risk ratings
| Finding | Rating (PROPOSED scheme, not adopted) | Rests on |
|---|---|---|

## Framework mappings
One line per finding: the ids carried from the source, edition written.

## Recommended controls
The first three actions, in order, each tied to a finding.

## Residual risk
What remains if those actions are taken. What was out of scope or not tested.

## Retest steps
What will be checked again, by whom, after which change.

## Evidence references
The claims table id, path and sha256. The technical report id.

## Unsupported and flagged
Count of cut and flagged claims, with a pointer to the technical report.
```

## Technical report

```markdown
# RPT-YYYY-MM-DD-slug - <engagement>, technical report

> DRAFT. Not client-ready. Not for distribution. Scope: SCOPE-YYYY-MM-DD-slug.

## 1. Executive summary
As the one-pager, same claim ids.

## 2. Scope and method
What the scope and RoE record names: targets, allowed techniques, window. What was done under it, stage by stage, by artifact id. What was not done.

## 2a. System and attack path
[PROPOSED, 2026-12-10] Order: the conclusion in one or two sentences, then one diagram, then the evidence table. The diagram follows [diagrams](../../../../../_shared/skills/artifact-authoring/references/diagrams.md): Mermaid text, every node and edge citing a claim id, unverified elements dashed. Its `review_status` is stated as the file records it, and `text-checked` is never called verified. A client diagram line reads: `review_status: <value>; no remote references, confirmed by the diagram lint run through Hank`. A client diagram is a static image a human exports.

## 3. Findings
One subsection per finding:
- What was observed, by technique class and effect. [C-NN]
- Where: the asset, named as the scope names it. [C-NN]
- Evidence: artifact id, path, sha256.
- Impact, stated without exaggeration.

## 4. Risk ratings
| Finding | Likelihood | Impact | Rating (PROPOSED scheme, not adopted) | Rests on |
|---|---|---|---|---|

## 5. Framework mappings (OWASP, ATLAS)
| Finding | Framework and edition | Id | Name | Carried from |
|---|---|---|---|---|

## 6. Detections
Detections that passed gate V3, by `DET-` id, with test status. An untested detection is called a candidate.

## 7. Recommended controls
| Control | Addresses | Effort and dependency | Owner on the client side |
|---|---|---|---|

## 8. Residual risk
Per finding: what remains after the control. Then: what was not tested and why.

## 9. Retest steps
Per finding: the plain steps a human follows to confirm the fix, and the expected result.

## 10. Evidence references
| Claim | Artifact id | Path | sha256 | Gate |
|---|---|---|---|---|

## 11. Unsupported and flagged
Every `cut` and `flagged` row of the claims table, with its reason. Nothing here is a finding.

## 12. Limits
What this report cannot say. Which stages never ran. The honest limit from the rulebook.

## Appendix A. Methods
[PROPOSED, 2026-12-10] Built only from the run-log artifact: its id and sha256. List what the log records was run, by tool class and card slug, with the window. Then one line headed `tools planned and not used`, taken from the plan. Nothing here comes from the plan alone, a card or memory. With no run log write `no run log: no method stated`. A card is not a method claim.
```

## Rating scheme [PROPOSED, not adopted]

The brief records that no rating scheme is defined, that Peggy has proposed a likelihood and impact matrix, and that Hood decides (R-2026-019). The cells of her matrix are not recorded in the brief. Until Hood decides, use these working labels and write `PROPOSED scheme, not adopted` beside every rating. A full scheme for him to decide on (a CVSS v4.0 vector, client risk from this matrix, an SSVC-style priority) is in [severity-model-proposal.md](../../../../../setup/severity-model-proposal.md) (PACK-79); it changes nothing here until he answers.

| | Impact low | Impact medium | Impact high |
|---|---|---|---|
| **Likelihood high** | medium | high | high |
| **Likelihood medium** | low | medium | high |
| **Likelihood low** | low | low | medium |

- Likelihood and impact are each argued from claim ids. No claim, no rating.
- Do not map a purple-scale tier to a rating: that mapping is a separate decision for Hood.
- Do not use "5-tier outcomes" or "TTCJ" as measures. The brief says neither is defined on disk.

## Mapping rules

- Carry ids from the source artifacts. Do not add one the source does not carry.
- Write the edition on every OWASP LLM id, for example `LLM06:2025`. Never mix editions in one report: `scripts/report_draft_lint.py` L07 FAILs a draft with `LLM06:2025` and `LLM01:2026` in it, even when one sits in an HTML comment. Ids inside a URL are skipped.
- A mapping you need but cannot source: write the name and `unverified - needs source`.
- The brief records NIST CSF 2.0 `GV.OC` and `RS.CO` in the one observed summary. Carry others only from a source.

## Wording rules

- Precise and professional. No exaggeration, no reassurance the evidence does not support.
- A technique is described by class and effect. No payloads, prompts or exploit strings, in either version.
- Delivery rule: a diagram or Methods appendix that has not passed Hank's V-final and Hood's decision stays in the draft. The Methods appendix is for the technical report only; the one-pager carries none.
- No secrets. A credential is named by where it lives.
- No real client name appears until Hood has named the client and the engagement.
- "Tested" means a test result exists. "Validated" means a gate passed. "Client-ready" is never yours to write in a draft.
