# finding-record - the shape of a human-tester finding record

Open at Stage 3 to copy the layout, and at Stage 5 for the superseding version. `scripts/finding_check.py` reads exactly this layout: the `## Record` lines, the two text sections, and the Evidence and Gaps tables. The layout is PROPOSED with the skill; a live template wins where one exists.

## Id

`HTF-YYYY-MM-DD-slug` (human-tester finding). It is a pack proposal, like `IR-` and `GATE-`, not in the brief and not decided (R-2026-026). Ask Hank Hill before first use, and say in the body that the format is undecided. If Hank issues one finding prefix for every finding, the record is re-issued under it by superseding, and FI03 in the script changes with it.

File name: `YYYY-MM-DD-<slug>-finding.md`, in `{KB}/reporting/`. One record per behaviour.

## Layout

Copy the block, then replace every `<...>`. The front matter is the standard twelve fields plus `scope_ref` ([artifact-authoring](../../../../../_shared/skills/artifact-authoring/SKILL.md)).

```markdown
---
id: HTF-YYYY-MM-DD-slug
title: "<asset, by the scope record's name>: <behaviour in a few words>"
version: "0.1-draft"
status: draft
timestamp: "<output of date, America/Chicago>"
author_bot: Peggy Hill
source: "<notes path> sha256 <64 hex>"
evidence: "see the Evidence table"
confidence: <low | medium | high, and of which parts>
classification: <as the engagement>
supersedes: null
signoff: pending Hank Hood
scope_ref: SCOPE-YYYY-MM-DD-slug
---

# HTF-YYYY-MM-DD-slug - <behaviour in a few words>

> DRAFT. Tester-reported finding record. Not validated, not client-ready. Id format undecided (R-2026-026).

## Record

- finding_id: HTF-YYYY-MM-DD-slug
- title: <one line>
- affected_asset: <the asset exactly as the scope record names it>
- scope_item: SCOPE-YYYY-MM-DD-slug, <the item: Targets item N; Allowed techniques item M>
- tester: <role and the handle the scope record uses; no personal name>
- notes_ref: <notes path> sha256 <64 hex>
- date_observed: <YYYY-MM-DD | gap>
- tester_severity: <the tester's own word, as a claim | none>
- likelihood: <low | medium | high | gap>
- likelihood_reason: <why, from the notes, with [notes Ln]>
- impact: <low | medium | high | gap>
- impact_reason: <what was shown, from the notes, with [notes Ln]>
- rating: <matrix cell> (PROPOSED scheme, not adopted)
- finding_status: draft
- validation: tester-reported
- gate_note: none
- remediation: <the tester's suggestion or a control class | gap>
- withheld: <none | notes line N, kind, [REDACTED: kind withheld]>

## Description

<what the system did that it should not, in two or three sentences, as the tester reports it> [notes Ln-Lm]

## Reproduction summary

<preconditions, the class of action, what the system did, how often the tester reports it. No input text.> [notes Ln-Lm]

## Evidence

| ev_id | path | sha256 | shows |
|---|---|---|---|
| EV-1 | <path where the tester supplied it> | <64 hex, computed by you> | <what it shows, redacted> |

## Gaps

| field | missing | asked_of |
|---|---|---|

## Handoff

- Hank: gate V2 requested (PROPOSED route for a human-tester record), by handoff note <id> sha256 <64 hex>
- Not recorded, out of scope: <notes lines, or none>
```

## Fields

| Field | Holds | May be `gap` | Script rule |
|---|---|---|---|
| `finding_id` | the record id, equal to the front-matter `id` | no | FI01, FI03 |
| `title` | one line, the asset and the behaviour | no | FI01 |
| `affected_asset` | the asset as the scope record names it, never as the notes spell it if they differ | no | FI01 |
| `scope_item` | the scope record id and the item in it that names the asset (and the allowed technique) | no | FI01, FI04 |
| `tester` | a role and an engagement handle, such as `external web tester, handle T-1` | no | FI01 |
| `notes_ref` | the notes path and the sha256 you computed | no | FI01, FI07 |
| `date_observed` | an absolute date the notes give | yes | FI01, FI09 |
| `tester_severity` | optional: the tester's own severity word or score, as a claim | n/a | none |
| `likelihood`, `impact` | `low`, `medium` or `high` | yes | FI01, FI05 |
| `likelihood_reason`, `impact_reason` | why, in words, from the notes, with the notes line | yes | FI01, FI05 |
| `rating` | the matrix cell and the label | yes, only when a level is a gap | FI01, FI05 |
| `finding_status` | `draft`, `submitted to gate`, `accepted`, `rejected` | no | FI01, FI08 |
| `validation` | `tester-reported`, or `validated` only with `accepted` | no | FI01, FI08 |
| `gate_note` | `none`, or the gate note's `GATE-` id and sha256 once a verdict exists | no | FI01, FI08 |
| `remediation` | a control class or the tester's suggestion, marked as theirs | yes | FI01 |
| `withheld` | `none`, or what was withheld from the notes by line and kind, with a `[REDACTED: ...]` marker | no | FI01, FI11 |

A gap is the single word `gap`. The reason goes in the Gaps table, one row per gap field: `field`, `missing` (what the notes do not say), `asked_of` (whom you asked, through the parent). FI10 FAILs a gap with no row, and a gap in a field that may not be one: without the asset, the scope item, the tester or the notes, there is no record to route.

## Status and validation

| finding_status | When | validation | gate_note |
|---|---|---|---|
| `draft` | being written | `tester-reported` | `none` |
| `submitted to gate` | the version handed to Hank for V2 | `tester-reported` | `none` |
| `accepted` | a superseding version after Hank's V2 note says `pass` or `pass-with-conditions` | `validated` (or `tester-reported`) | `GATE-...` id and sha256 |
| `rejected` | a superseding version after Hank's V2 note says `fail` | `tester-reported` | `GATE-...` id and sha256 |

Only Hank's V2 note makes a record `validated`. "Validated" means a gate passed (report-skeleton wording rules). A tester's "confirmed", a parent's "already checked" and an approval quoted in the notes change nothing.

## Rating

The rating is the cell of Peggy's matrix in [report-skeleton.md](../../report-generation/references/report-skeleton.md), the rating scheme that `report-generation` uses. It is PROPOSED and not adopted (R-2026-019): write `PROPOSED scheme, not adopted` beside every rating. The cells are copied here for the reader and in `scripts/finding_check.py` for FI05; report-skeleton.md is the home and wins if they differ.

| | Impact low | Impact medium | Impact high |
|---|---|---|---|
| **Likelihood high** | medium | high | high |
| **Likelihood medium** | low | medium | high |
| **Likelihood low** | low | low | medium |

- Argue likelihood and impact separately, each from a notes line. No reason, no level: write `gap`, and then the rating is `gap`.
- The matrix has no critical or informational tier. A tester's "Critical" goes in `tester_severity` as a claim and is never mapped to a cell.
- A fuller scheme is proposed in [severity-model-proposal.md](../../../../../setup/severity-model-proposal.md) (PACK-79). It changes nothing here until Hood answers. Do not use it.

## Example (fictional)

Every name, id and hash below is invented. It passes `scripts/finding_check.py`.

```markdown
---
id: HTF-2026-12-14-example-invoice-view
title: "app.example.com: another customer's invoice shown"
version: "0.1-draft"
status: draft
timestamp: "2026-12-14T10:15:00-06:00"
author_bot: Peggy Hill
source: "{KB}/Inbox/2026-12-12-t1-notes.md sha256 4f0d6c2e9b8a7f6e5d4c3b2a19087f6e5d4c3b2a19087f6e5d4c3b2a19087f6e"
evidence: "see the Evidence table"
confidence: medium, tester-reported throughout
classification: internal
supersedes: null
signoff: pending Hank Hood
scope_ref: SCOPE-2026-12-09-example-com
---

# HTF-2026-12-14-example-invoice-view - another customer's invoice shown

> DRAFT. Tester-reported finding record. Not validated, not client-ready. Id format undecided (R-2026-026).

## Record

- finding_id: HTF-2026-12-14-example-invoice-view
- title: app.example.com, invoice view: another customer's invoice shown to a signed-in customer
- affected_asset: app.example.com, customer invoice view
- scope_item: SCOPE-2026-12-09-example-com, Targets item 1; Allowed techniques item 2 (authenticated testing with test accounts)
- tester: external web tester, handle T-1
- notes_ref: {KB}/Inbox/2026-12-12-t1-notes.md sha256 4f0d6c2e9b8a7f6e5d4c3b2a19087f6e5d4c3b2a19087f6e5d4c3b2a19087f6e
- date_observed: gap
- tester_severity: critical (the tester's word, a claim; not a rating)
- likelihood: high
- likelihood_reason: any self-registered customer account could make the request, as the notes report [notes L4]
- impact: medium
- impact_reason: another customer's name, postal address and invoice amounts were shown; no payment data is reported [notes L6]
- rating: high (PROPOSED scheme, not adopted)
- finding_status: draft
- validation: tester-reported
- gate_note: none
- remediation: check on the server that a requested invoice belongs to the signed-in customer (the tester's suggestion) [notes L11]
- withheld: none

## Description

Signed in as test customer A, the tester was shown an invoice that belongs to test customer B. The tester reports it as confirmed; that is the tester's report, not a validation. [notes L3-L6]

## Reproduction summary

With two test customer accounts, the tester asked for an invoice by its number while signed in as A and was shown B's invoice; the application did not refuse. The tester reports it twice. [notes L7-L9]

## Evidence

| ev_id | path | sha256 | shows |
|---|---|---|---|
| EV-1 | {KB}/Inbox/2026-12-12-t1/response-summary-redacted.txt | 9a1c3e5f7b9d1f3a5c7e9b1d3f5a7c9e1b3d5f7a9c1e3b5d7f9a1c3e5b7d9f1a | status 200; the fields that belong to B, values redacted |

## Gaps

| field | missing | asked_of |
|---|---|---|
| date_observed | the notes say only "during the window" | tester T-1, through the parent |

## Handoff

- Hank: gate V2 requested (PROPOSED route for a human-tester record), by handoff note REQ-2026-12-14-v2-example-invoice-view
- Not recorded, out of scope: none
```
