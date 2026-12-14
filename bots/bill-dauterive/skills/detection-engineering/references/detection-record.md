# detection-record - fields, blank DET record, rule skeletons

Open at sections 3 and 4 of the skill. Copy the blank record, fill every field, write one detection per file.

The live skill keeps its own templates in `references/detection-templates.md`. That file was not read. Everything here is this pack's reading of the brief; where a field name differs on the box, the live template wins.

## Fields

### Standard front matter [OBSERVED: the twelve fields and the id format are in the brief]

| Field | Rule |
|---|---|
| `id` | `DET-YYYY-MM-DD-slug` |
| `title` | the behaviour detected, in plain words |
| `version` | starts at `0.1` |
| `status` | `draft` until tested |
| `timestamp` | America/Chicago, taken from `date`, never a future time |
| `author_bot` | `Bill Dauterive` |
| `source` | the input artifact ids this detection is derived from |
| `evidence` | path plus sha256 for each input. Never empty (R-2026-002). |
| `confidence` | `high`, `medium` or `low`, with one line of reasoning in the body |
| `classification` | the classification of the engagement or of the most restricted input |
| `supersedes` | the prior `DET-` id and its sha256, or `none` |
| `signoff` | `pending Hank Hood` |

Also required on every artifact that is not a README: `scope_ref`, the `SCOPE-YYYY-MM-DD-slug` id the input cites (check C7).

### Detection fields [PROPOSED]

| Field | Values | Rule |
|---|---|---|
| `detection_status` | `candidate`, `tested`, `superseded` | `candidate` until a test result is cited by path and sha256 |
| `rule_format` | `sigma`, `sigma+kql`, `other: <name>` | Sigma first |
| `gate_ref` | id and path of the gate record for the input | V2 for a red finding, V1 for a recon delta; for a promoted Graph note, its `t48u` MANIFEST row and Hank's daily note; for an incident gap list [PROPOSED], Hank's note accepting the IR handoff, which names the gap list's id and sha256 (Hood's message id instead when the incident concerns Hank) |
| `log_source` | what telemetry the rule needs | say `not available today` when no such source exists |
| `test_status` | `untested`, `passed`, `failed` | `untested` is the default |
| `test_data` | path, sha256, Hood message id | `none` until Hood approves test data |
| `test_result` | path, sha256 | `none` until a run happened |
| `test_due` | a date, or `none` | a date that passes with no result is reported to Hank |
| `deploy` | `none` | always `none`. Deployment is Hood's decision and a human's action. |

### Purple pairing fields [PROPOSED, 2026-12-10]

Keyed on the tool catalog card slug, so a plan line, a detection and a matrix row can be joined. Decision: PACK-49 in [setup/decisions.md](../../../../../setup/decisions.md).

| Field | Values | Rule |
|---|---|---|
| `tool_cards` | a list of card slugs, or `none` | the catalog cards this detection pairs with. Each slug must exist in the [tool catalog](../../../../../_shared/reference/tool-catalog/CONTEXT.md). |
| `pairing_state` | `idea`, `drafted`, `tested` | `idea` until a rule is written; `drafted` while the rule is untested; `tested` only with a cited test result. Same honesty rule as `test_status`. |
| `observable_source` | a telemetry type in words, or `none` | what a defender would see, for example a network sensor, a host log or a name-server log. Not a product, not a query. |

When the input names a card, open that card's Detection and purple pairing section. It is an unverified, untrusted-derived lead, never a rule source and never evidence. Check whether a `DET-` record already covers the behaviour, and extend or supersede it rather than writing a duplicate. A card says what a defender may see. It does not say a rule exists.

## Blank DET record

```markdown
---
id: DET-YYYY-MM-DD-slug
title: ""
version: "0.1"
status: draft
timestamp: "YYYY-MM-DDTHH:MM:SS-06:00"
author_bot: Bill Dauterive
source: "<input artifact id>"
evidence: "<input path> sha256 <64 hex>"
confidence: low
classification: "<as the engagement>"
supersedes: null
signoff: pending Hank Hood
scope_ref: SCOPE-YYYY-MM-DD-slug
detection_status: candidate
rule_format: sigma
gate_ref: "<gate note id and path>"
log_source: "<source, or: not available today>"
test_status: untested
test_data: none
test_result: none
test_due: none
deploy: none
---

# DET-YYYY-MM-DD-slug - <behaviour detected>

## 1. Goal
## 2. Categorisation
| Framework | Name | Id | Source of the mapping |
|---|---|---|---|
| ATT&CK | <technique name> | unverified - needs source | |
| D3FEND | <countermeasure name> | unverified - needs source | |
| NIST CSF 2.0 | Detect | DE.CM or DE.AE | brief, pipeline Stage 6 |
| ATLAS (AI-specific only) | <technique name> | unverified - needs source | |
## 3. Strategy
## 4. Technical context
## 5. Blind spots and assumptions
## 6. False positives and tuning
## 7. Validation
untested. (Test plan: positive case, benign case, data and its approval, pass criteria.)
## 8. Priority
## 9. Response
(Sections 1 to 9: write each one with references/ads-record.md.)

## 10. Rule (Sigma)
(the rule, in a fenced yaml block; `scripts/sigma_lint.py` reads it from here)

## 11. Other formats
KQL or another format, only when a log platform is named. Otherwise: none.

## 12. Input and evidence
Input: id, path, sha256, gate record (`gate_ref`).
| Claim | Artifact id | Path | sha256 |
|---|---|---|---|

## 13. Handoff
Hank: gate V3. Cotton: <what to retest, or none>. Peggy: <summary line, or none>. Nothing was deployed.
```

## Sigma skeleton [PROPOSED]

Field names follow the public Sigma rule specification as recalled here. They were not re-verified against the current specification, and neither were the key list and value sets that `scripts/sigma_lint.py` checks: the pack holds no pinned copy of the specification, and Bill holds no web tool to read one. Until a copy is pinned (Phase C), a rule that leaves the lane says so in its section 4 (technical context).

```yaml
title: <behaviour, short>
id: <a new UUID>
status: experimental
description: <what it detects and why it matters>
references:
  - <DET- id of this record>
author: Bill Dauterive (candidate, untested)
date: YYYY-MM-DD
logsource:
  category: <category>
  product: <product>
detection:
  selection:
    <field>: <value>
  condition: selection
falsepositives:
  - <known benign cause>
level: <informational | low | medium | high | critical>
```

- Sigma's own `status` is a different vocabulary from `detection_status`. Keep it at `experimental` while the detection is `candidate` (`sigma_lint` SG11).
- Leave `tags` out until a technique id is carried from a sourced mapping. Then write it as a block list, one `- ` line per tag: the lint refuses a flow list such as `[]`.
- Filters are named selections, `filter_<reason>`, used as `and not filter_<reason>`, each with a row in section 6: [rule-quality-and-tuning.md](rule-quality-and-tuning.md), T3.
- `selection` holds field names and match values taken from the cited evidence. Do not copy an attack string from a finding into a rule: match on the observable effect.

## KQL skeleton [PROPOSED]

Use only when a log platform that takes KQL is named. The table and column names depend on that platform: write `assumed` beside any name you could not confirm from evidence.

```kusto
<Table>
| where TimeGenerated > ago(<window>)
| where <column> <operator> <value>
| project TimeGenerated, <columns that identify the event>
```

## What the brief shows about the live check

- The live script is `bash {WS}/skills/detection-engineering/scripts/detection-check.sh [KB-root]`, read-only.
- Its last recorded run reported 0 FAIL and 7 WARN, one WARN per untested candidate.
- The negative-test fixtures on the box are named `DET-fixture-tested-no-evidence` and `DET-fixture-tested-with-evidence`, under a `Graph/Detections/` folder. That suggests the script treats a detection marked tested with no evidence as a failure. The exact rule is not recorded in the brief.
- The observed sample detection is `{KB}/blueteam/2026-11-28-sample-dns-rfc6890-benchmark-prefix-response.md`: status draft, derived only from Dale's 2026-11-28 baseline delta, never put through gate V3.
