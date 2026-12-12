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
| `gate_ref` | id and path of Hank's gate note for the input | V2 for a red finding, V1 for a recon delta |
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

## 1. Behaviour and input
One sentence: what an observer sees, in which log source. Then the input: id, path, sha256, gate note.

## 2. Rule (Sigma)
(the rule, in a fenced yaml block)

## 3. Other formats
KQL or another format, only when a log platform is named. Otherwise: none.

## 4. Test plan
- Positive case: events that must match.
- Negative case: benign look-alikes that must not match.
- Data source, and who must approve it.
- Pass criteria.

## 5. Test results
untested. (After an approved run: result file path, sha256, date, what matched, what did not.)

## 6. False positives and tuning
Known benign causes. What a tuner would change. Unknowns.

## 7. Mappings
| Framework | Name | Id | Source of the mapping |
|---|---|---|---|
| ATT&CK | <technique name> | unverified - needs source | |
| D3FEND | <countermeasure name> | unverified - needs source | |
| NIST CSF 2.0 | Detect | DE.CM or DE.AE | brief, pipeline Stage 6 |
| ATLAS (AI-specific only) | <technique name> | unverified - needs source | |

## 8. Evidence
| Claim | Artifact id | Path | sha256 |
|---|---|---|---|

## 9. Handoff
Hank: gate V3. Cotton: <what to retest, or none>. Peggy: <summary line, or none>.

## 10. Limits
What this rule does not see. What was assumed. Nothing was deployed.
```

## Sigma skeleton [PROPOSED]

Field names follow the public Sigma rule specification as recalled here. They were not re-verified against the current specification: check it before a rule leaves the lane.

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
tags: []
```

- Sigma's own `status` is a different vocabulary from `detection_status`. Keep it at `experimental` while the detection is `candidate`.
- `tags` stays empty until a technique id is carried from a sourced mapping.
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
