# id-formats - the id each artifact type takes, and how settled it is

Copied from the handoff brief, section 12.6 (format and status columns) and the id table in section 5. Open at Stage 1 of `artifact-authoring`. The live standards win where they differ.

## The table

| Thing | Format | Example in the brief | Status in the brief |
|---|---|---|---|
| Scope and RoE record | `SCOPE-YYYY-MM-DD-slug` | `SCOPE-2026-11-28-test-example-com` | DECIDED (Hood t46u) |
| Engagement | `CZ-YYYY-NNN-client`: year, three-digit running number, client slug | `CZ-2026-001-internal-sandbox` (named in t51u) | DECIDED (Hood t46u) |
| Risk | `R-YYYY-NNN` | `R-2026-008` | OBSERVED, in use |
| Recon delta | `REC-YYYY-MM-DD-slug` | `REC-2026-12-05-example-com-delta` | OBSERVED |
| Asset | `AST-YYYY-MM-DD-slug` | `AST-2026-12-06-fixture-app` (the name of a test fixture file, not a real asset) | prefix OBSERVED in the KB standards; file named by its id OBSERVED in the live good fixture; folder layout PROPOSED |
| Detection | `DET-YYYY-MM-DD-slug` | not recorded in the brief | OBSERVED |
| Report | `RPT-YYYY-MM-DD-slug` | not recorded in the brief | "template": the format is in the report template |
| SOW | `SOW-YYYY-MM-DD-slug` | not recorded in the brief | PROPOSED, not decided (R-2026-026) |
| Client record | `CLIENT-` then a form the brief does not record | not recorded in the brief | PROPOSED, not decided (R-2026-026) |
| Client document | `DOC-YYYY-MM-DD-slug` | `DOC-2026-12-06-fixture-note` (the name of a test fixture file) | PROPOSED, not decided (R-2026-026) |
| Purple test case | `PTC-YYYY-MM-DD-slug` | `PTC-2026-12-06-fixture-benign` (the name of a test fixture file) | PROPOSED, not decided (R-2026-026); file named by its id OBSERVED in the live good fixture |
| Purple scale | `PS-v0-proposed`, with levels `PS-1` to `PS-5` | | PROPOSED, not decided (R-2026-026) |
| The workspace's own documents | `CZ-AGENTS-L0`, `CZ-CONTEXT`, `CZ-ENGAGEMENTS-INDEX`, `CZ-HANDOFF-*` | `CZ-HANDOFF-CLAUDE` | OBSERVED |

Proposed by this pack, not in the brief. Each is a proposal made by the skill named, so that its artifacts can be written at all. Treat it exactly like a PROPOSED row above, and ask Hank Hill before first use:

| Thing | Format | Proposed by | Status |
|---|---|---|---|
| Request to another bot | `REQ-YYYY-MM-DD-slug` | `delegation-and-relay` | pack proposal, not decided |
| Receipt for a request | `RCPT-YYYY-MM-DD-slug` | `delegation-and-relay` | pack proposal, not decided |
| Incident record | `IR-YYYY-MM-DD-slug` | `incident-response-support` | pack proposal, not decided |
| Gate verdict | `GATE-YYYY-MM-DD-<gate>-slug` | `verification-gates` | pack proposal, not decided |
| Governance audit note | `GOV-YYYY-MM-DD-slug` | `agent-behavior-audit`, `skill-governance` | pack proposal, not decided |
| Triage record | `TRI-YYYY-MM-DD-slug` | `alert-triage` | pack proposal, not decided |
| Human-tester finding record | `HTF-YYYY-MM-DD-slug` | `finding-intake` | pack proposal, not decided |
| Client letter draft | `COR-YYYY-MM-DD-slug` | `client-correspondence` | pack proposal, not decided |

Not artifact ids, but cited in artifacts and logs:

| Thing | Format | Status in the brief |
|---|---|---|
| Hood's chat message | `tNNu`, ASCII digits | convention |
| The parent agent's reminder of the same message | `ptNNu` | convention |
| Older log form | `tNNsN`, for example `t34s1` | seen in older logs |

## What each status means for you

| Status | Use it? |
|---|---|
| DECIDED | Yes, exactly as written. Changing it needs Hood's words. |
| OBSERVED | Yes. It is what the live files do. |
| template | Yes, as the owning skill's template writes it. |
| PROPOSED | Only as a proposal. Say in the body that the id format is undecided (R-2026-026, decision 11 in the brief's section 10, due 2026-12-12). Be ready to re-issue under a different id by superseding. |

## Rules that travel with the ids

- **Hood issues engagement numbers.** Do not mint a `CZ-` number and do not invent a client name (brief section 5, id table).
- **Hank issues risk ids.** The next id comes from the register's `next_id`. Other bots propose a risk without an id.
- **The date in an id is a real calendar date**, the day the artifact is written, in Central Time, in ASCII digits. A fullwidth or Arabic-Indic digit does not count as a digit.
- **Slugs are lowercase words joined by hyphens** in every example the brief shows. The brief states no character rule, so treat this as PROPOSED.
- **An id is used once.** A correction is a new artifact that names the old id in `supersedes`.
- **A message id is a citation, not an approval.** The four provenance tests are in `roe-least-agency`, Stage 2.

## Ids this table does not define

Graph note id prefixes (the brief names `CVE`, `INT`, `THR`, `TEC`, `DET` "and others") are defined in the knowledge base's knowledge-graph standards, not in section 12.6. Those standards were not seen when this pack was written. Note that `DET` is both the detection format above and a graph note prefix.

If your artifact type has no row here: do not invent a prefix. Ask Hank Hill, who owns `{KB}/standards/`.

## What the lint does with an id

`scripts/artifact_lint.py`, check A09:

| The id | Result |
|---|---|
| matches a DECIDED, OBSERVED or template format, with a real date | PASS |
| matches a PROPOSED format | WARN: undecided format |
| has a known prefix but the wrong shape or an impossible date (digits other than ASCII 0-9 are the wrong shape) | FAIL |
| has a pack-proposed prefix (`REQ-`, `RCPT-`, `IR-`, `GATE-`, `GOV-`, `TRI-`, `HTF-`, `COR-`) in another shape | WARN: the shape is not decided either; an impossible date still FAILs |
| starts `DET-` but is not the dated form | WARN: may be a graph note id |
| has a prefix this table does not know | WARN: not checked here |
| has a slug with characters other than lowercase letters, digits and hyphens | WARN |
| is empty or contains a space | FAIL |
