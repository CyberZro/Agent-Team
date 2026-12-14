# plan-layout - the recon plan file, and the lint ids

Open at Stage 7 of [recon-plan](../SKILL.md), or when reviewing a plan. PROPOSED, the pack's own words. No live template for a recon plan was read. If the live workspace has one, it wins.

## The file

| Element | Value |
|---|---|
| Location | `{KB}/recon/YYYY-MM-DD-<slug>-recon-plan.md`, a new file each time |
| Id | `REC-YYYY-MM-DD-<slug>-recon-plan`. The `REC-` prefix is observed for recon deltas. Its use with this kind is this skill's proposal (R-2026-026): say so in the body. |
| Front matter | the twelve fields from [artifact-authoring](../../../../../_shared/skills/artifact-authoring/SKILL.md), plus `scope_ref` |
| `signoff` | exactly `pending Hank Hood` |
| Correction | a new plan whose `supersedes` names the old id and sha256 (R7). Never an edit. |

## The layout

Copy the block into a new file and replace every `<...>`. Keep every section. Write `none` in an empty one, as visible text and not inside an HTML comment.

```
---
id: REC-<YYYY-MM-DD>-<slug>-recon-plan
title: "Passive recon plan: <slug>, <YYYY-MM-DD>"
version: "1"
status: draft
timestamp: "<artifact-authoring, Stage 2, step 2. Never typed from memory.>"
author_bot: Dale Gribble
source: "<scope id>; <ids of the deltas, plans and notes read>"
evidence: "<each evidence file read> sha256 <64 hex>"
confidence: <low, medium or high>
classification: <as the scope record says>
supersedes: <null, or the id and sha256 of the plan this replaces>
signoff: pending Hank Hood
scope_ref: <SCOPE-YYYY-MM-DD-slug>
---

# Passive recon plan: <slug>, <YYYY-MM-DD>

Plan only. Nothing in it has run. A row runs only when Hood's own words name its service and its identifiers, and a human runs it.
The REC- id kind recon-plan is a proposal (R-2026-026).

## Scope items

| item | identifier | kind | scope line |
|---|---|---|---|
| S1 | <name exactly as the scope record writes it> | <host, domain or address> | "<the scope record's line, quoted>" |

## Source matrix

| row | scope_item | source_class | service | yields | record_types | mode | touches_target | executor | scope_status |
|---|---|---|---|---|---|---|---|---|---|
| R1 | <S1, or S1, S2> | <source class> | <service the scope names, or: to be named by Hood> | <what the row yields> | <record types> | passive | no | human | <named or proposed> |

## Out of lane

- <class>: <why it is not a row>

## Baseline and refresh

Baseline: <path> sha256 <64 hex>, or: none yet
Refresh: <the trigger that would replace it, from baseline-and-refresh.md>
Renewal noise: <the suppression rule in use, and its window>

## Hosting and ownership

| item | hosting_class | asn | source | evidence | sha256 | confidence |
|---|---|---|---|---|---|---|
| S1 | <hosting class> | <ASnnnnn or unknown> | <source class, or none> | <evidence file, or none> | <64 hex, or none> | <low, medium or high> |

## Dangling DNS candidates

<none, or the candidate table from dangling-candidates.md>

## Scope questions for Hood

- <each proposed row, each sighting sent to the amendment draft, each apex or wildcard question>

## Handoff

- Hank: plan for review at his gate (PROPOSED for this artifact). Lint: recon_plan_lint.py, 0 FAIL.
- Timestamp: <as written, or: pending, no shell>
```

## Values the lint accepts

| Column | Values |
|---|---|
| `item` | `S` and digits, each used once. Its `identifier` is filled, used once and holds no `*`. |
| `row` | `R` and digits, each used once |
| `scope_item` | one or more `S` ids from Scope items, joined by commas |
| `source_class` | `ct-log`, `passive-dns`, `rdap-whois`, `search-engine`, `code-hosting`, `asn-routing` ([source-matrix.md](source-matrix.md)) |
| `record_types` | `none`, or a list from `A`, `AAAA`, `CNAME`, `MX`, `NS`, `TXT`, `CAA` |
| `mode` | `passive`, exactly. No cell of a source row holds the word active, intrusive or human_only. |
| `touches_target` | `no`, exactly |
| `executor` | `human`, exactly |
| `scope_status` | `named` (the scope record's Allowed list names the source) or `proposed` (a WARN each: a scope question for Hood) |
| any source cell | no URL (`://`). A plan names classes and services, never a request. |
| `hosting_class` | `cloud`, `cdn`, `saas`, `self-hosted`, `unknown` ([baseline-and-refresh.md](baseline-and-refresh.md)) |
| `asn` | `AS` and 1 to 10 digits, or `unknown` |
| `sha256` | 64 hex, or `none` when `evidence` is `none` (hosting rows only) |

Every table with a `source_class` column is read as a source table, under any heading. A line that names `source_class` inside a code fence, or a table with no delimiter row, FAILs: a reader would see a row the lint did not check.

## Lint

`python3 -I -B scripts/recon_plan_lint.py <file> [<file> ...]`, run from the skill folder. PROPOSED, form only. It reads the kind of each file from its id and checks the plan, the amendment draft and the asset input. Exit code: the FAIL count, capped at 100.

| Id | Level | Finding |
|---|---|---|
| RP00 | FAIL | not strict text, or the front matter does not parse |
| RP01 | FAIL | id is not `REC-YYYY-MM-DD-<slug>-<kind>` with a real date and kind `recon-plan`, `scope-amendment-draft` or `asset-input`. Nothing else is checked. |
| RP02 | FAIL | `scope_ref` is not a `SCOPE-` id with a real date. `none - <why>` FAILs here: this skill needs a signed scope. |
| RP03 | FAIL | `signoff` is not pending. WARN for `countersigned by Hank Hood, tNNu` only. |
| RP04 | FAIL | Scope items missing, empty, a duplicate or a wildcard |
| RP05 | FAIL | no readable source table, a column missing or doubled, a short row, a bad or doubled row id, a source line the lint could not read |
| RP06 | FAIL | `source_class` not one of the six |
| RP07 | FAIL | `touches_target` not `no` |
| RP08 | FAIL | `executor` not `human` |
| RP09 | FAIL | `scope_item` names an item the plan does not list |
| RP10 | FAIL | `mode` not `passive`, or a cell says active, intrusive or human_only |
| RP11 | FAIL | a record type outside the seven |
| RP12 | FAIL | a URL in a source row |
| RP13 | FAIL / WARN | `scope_status` not `named` or `proposed`. WARN for each `proposed`. |
| RP14 | FAIL | no Dangling DNS candidates section, or an empty one |
| RP15 | FAIL | a candidate row breaks [dangling-candidates.md](dangling-candidates.md) |
| RP16 | FAIL | the candidates section claims a confirmation |
| RP17 | FAIL | no hosting table in a plan, or a bad hosting class, ASN or sha256 in any hosting table |
| RP18 to RP20 | FAIL | the amendment draft: [scope-inputs.md](scope-inputs.md) |
| RP21, RP22 | FAIL | the asset input: [scope-inputs.md](scope-inputs.md) |
| RP23 | WARN | a `<placeholder>` is still in the file |

A pass means the pieces are in place. It does not prove a row is in the scope record, that a hash matches, or that nothing was looked up. Hank reads the plan against the scope record at his gate.
