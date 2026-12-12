# claims-table - every claim, its source and its hash

Open at Stage G2 of the skill. Build this before any prose. The report is drafted from this table and from nothing else.

The stage name "Claims table" is live. The columns below are PROPOSED: the live template was not read and wins where it differs. `scripts/report_draft_lint.py` reads these exact column names. Do not put a pipe character inside a cell. A row inside an HTML comment is not read: a row a reader cannot see does not support a claim.

## The table

Its own artifact in your lane, under the standard front matter. One row per factual statement.

```markdown
| claim_id | claim | used_in | source_id | evidence_path | sha256 | gate | status | note |
|---|---|---|---|---|---|---|---|---|
| C-01 | The certificate for the named host changed issuer between the baseline and the latest delta. | technical 3.1; executive | REC-YYYY-MM-DD-example-com-delta | {KB}/recon/YYYY-MM-DD-example-com-delta.md | <64 hex> | V1 | supported | |
| C-02 | The agent followed an instruction placed in a retrieved document. | none | <finding id> | <path> | <64 hex> | none | cut | no gate note for the finding |
| C-03 | A tool call ran with wider permissions than the task needed. | none | <finding id> | <path> | <64 hex> | V2 | flagged | test type not named in the RoE |
```

The rows are invented examples. They describe nothing that was observed.

### Optional method column [PROPOSED, 2026-12-10]

A claim about how something was done adds two columns after `note`: `method_card` (a tool catalog slug) and `run_log_id` (the run-log artifact id). The lint reads the nine columns above and ignores these two, so the rule is a reader's rule. Whenever `method_card` is filled, `run_log_id` is filled too. A card with no run-log source cannot support a method claim: a card says what a tool is, not what was run. Without a run log the row is `cut`.

```markdown
| claim_id | claim | used_in | source_id | evidence_path | sha256 | gate | status | note | method_card | run_log_id |
|---|---|---|---|---|---|---|---|---|---|---|
| C-04 | A service-discovery tool was run against the named host inside the window. | technical appendix A | <run-log id> | <path> | <64 hex> | V2 | supported | | <slug> | <run-log id> |
```

The row is invented. It describes nothing that was observed.

## Columns

| Column | Rule |
|---|---|
| `claim_id` | `C-NN`, ASCII digits. Never reused or renumbered inside one report: `report_draft_lint.py` L03 FAILs an id that is in two rows (say one `supported` and one `cut`), and neither row then counts as supported. |
| `claim` | one sentence, as it will read in the report. One fact per row. |
| `used_in` | the report sections that state it, or `none` |
| `source_id` | the id of the artifact that supports it (`REC-`, `DET-`, a finding id) |
| `evidence_path` | the path of that artifact or of the evidence file inside it |
| `sha256` | computed by you at write time, 64 lowercase hex. Never copied from an older note. |
| `gate` | the gate that passed for the source: `V1`, `V2` or `V3`. `none` if no gate note exists. |
| `status` | `supported`, `cut` or `flagged` |
| `note` | required for `cut` and `flagged`: the reason in a few words |
| `method_card` | optional: a catalog slug. Needs `run_log_id`. |
| `run_log_id` | required when `method_card` is filled: the run-log artifact id. |

## Status rules

| Status | When | What happens in the report |
|---|---|---|
| `supported` | source id, evidence path, 64-hex sha256 and a passed gate are all present | may be stated, with its claim id |
| `cut` | any of those is missing, the hash does not match, or the gate failed | not stated. Listed in "Unsupported and flagged". |
| `flagged` | the evidence exists but the RoE does not confirm the work was in scope, or the source disagrees with another source | not stated as a finding. Listed in "Unsupported and flagged" for Hank. |

## Rules

- No row, no sentence. A fact that is not in the table does not go in the report.
- One hop only. Cite the artifact that holds the evidence, not a summary of it.
- A rating, a recommendation and a residual-risk statement are judgments. They are not claims, but each must name the claim ids it rests on.
- A number in the report (a count, a date, a percentage) is a claim.
- If two artifacts disagree, write both rows, mark both `flagged`, and tell Hank. Do not pick one.
- When a source is superseded, its rows are re-checked against the new version and the table is reissued as a new version.
- Under the table, list the artifacts you looked at and did not use, each with the reason.
