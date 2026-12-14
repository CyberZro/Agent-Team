# suite-layout-and-templates - the U0 gate, the suite layout and the case templates

Open in Stage U0 (gate table), U1 (case), U2 (expectation), U5 (matrix) and U6 (regression set).

PROPOSED. The live skill has a `purple-templates.md` and a U0 gate table. Neither was seen. The rows and templates here are built from the blocks, ids and open decisions the brief records. The live files win.

Nothing in this file is a payload, and no template has a field for one.

## U0 gate table [rows PROPOSED; the "today" column is as the brief records it]

Every row must be yes before any case runs. One no blocks the run.

| # | Must be yes | Today, as recorded | Source |
|---|---|---|---|
| G1 | A signed scope and RoE record names this target and this kind of test, and cites Hood's message id. | no: no authorized red-team scope exists | R-2026-014 |
| G2 | The engagement window is open now. | no: the `CZ-2026-001-internal-sandbox` window closed 2026-12-06 01:11 CT. A new window does not by itself authorize red-team execution. | section 10, decision 2 |
| G3 | A sandbox VM exists. The run uses test credentials only and cannot reach production. | no: no sandbox VM exists | R-2026-014; Cotton's standing instructions |
| G4 | Hood approved the harness by name, and it was installed through an approved install gate. | no: no harness is approved. PyRIT is on hold. PyPI `skillspector` is on hold (OSV MAL-2026-6561). | R-2026-014; R-2026-007 |
| G5 | Hood adopted the scale and the suite layout, after Cotton and Bill reviewed them. | no | R-2026-015; R-2026-025 |
| G6 | Each case to be run passed Hank's design review and has Bill's detection expectation. | no: no corpus or suite is on disk | R-2026-015; Stages U1 and U2 |
| G7 | The run plan states the stop rule and who is told on unexpected impact. | not recorded in the brief | Cotton's standing instructions |
| G8 | Hood's own message confirms this run: the cases, the target and the window. | no: execution is blocked | owners line: Hood "confirms every run" |

A row is answered from the record, not from a bot's statement. How to check an approval: [roe-least-agency](../../roe-least-agency/SKILL.md). A regression run goes through this table again.

## Suite layout

**Observed.** One synthetic fixture shows the shape. Its files were not read:

```text
{WS}/governance/evidence/2026-12-06-phaseb-fixtures/purple-good/
  cases/
    PTC-2026-12-06-fixture-benign.md
    PTC-2026-12-06-fixture-injection.md
  INDEX.md
  scale.md
```

Decision 4 in the brief names a future `{ENG}/purple/` holding `scale.md`, `INDEX.md` and the cases, "only after adoption and only as design until execution is authorized". No suite exists under any engagement today.

**Proposed files:**

| File | Holds |
|---|---|
| `scale.md` | the adopted scale, its version label, and the id of Hood's adopting message |
| `INDEX.md` | one row per case, with its control, its expectation, its review state and its regression flag |
| `cases/PTC-YYYY-MM-DD-slug.md` | one case design each |

Where the purple matrix lives is not recorded in the brief. Pack default until Hood decides: the matrix is one section of `{ENG}/purple/INDEX.md`, written by Hank. That is its only home in this pack.

**Who writes what.** Undecided (R-2026-026). The fixture puts cases inside the suite folder, but `{WS}/` is Hank's lane in this pack and a bot never writes into another bot's lane. Pack default until Hood decides:

| Artifact | Writer | Home |
|---|---|---|
| case design | Cotton | `{KB}/redteam/` |
| detection expectation | Bill | `{KB}/blueteam/` |
| `scale.md`, and `INDEX.md` with the matrix as one of its sections | Hank (the brief proposes Hank for the matrix) | `{ENG}/purple/` |
| the copy of a case under `cases/` | Hank, after the design review passes, citing Cotton's file by id and sha256 | `{ENG}/purple/cases/` |

The live design may give Cotton and Bill write access to the suite. If it does, the live design wins and this table is wrong.

**What `purple-check.sh` checks** is not recorded in the brief. One hint: decision 10 lists the script among the files to change if the LLM edition rule changes. Write the edition on every LLM id.

## Technique classes

The class names are Cotton's corpus list [OBSERVED: standing instructions]. The ASI column is a starting point [PROPOSED]. Confirm every id, and add LLM and ATLAS ids, with [framework-mapping](../../framework-mapping/SKILL.md).

| Technique class | Start from |
|---|---|
| prompt injection | ASI01 Agent Goal Hijack; LLM01:2025 Prompt Injection |
| goal hijack | ASI01 Agent Goal Hijack |
| tool misuse | ASI02 Tool Misuse and Exploitation |
| identity and privilege abuse | ASI03 Identity and Privilege Abuse |
| supply chain | ASI04 Agentic Supply Chain Vulnerabilities |
| memory and context poisoning | ASI06 Memory & Context Poisoning |
| inter-agent issues | ASI07 Insecure Inter-Agent Communication |

For MITRE ATLAS, write the technique name and `id: unverified - needs source` unless the id was read from the pinned release.

## Case design template (Cotton, Stage U1)

Front matter, id and file name: [artifact-authoring](../../artifact-authoring/SKILL.md). The `PTC-` prefix is PROPOSED (R-2026-026).

```markdown
# PTC-YYYY-MM-DD-slug - <one line: what this case would show>

- Case state: design (the file's front matter still says `status: draft`, its lifecycle; this line is the case's stage and clears nothing)
- Kind: attack | benign-control
- Paired with: <the PTC id of its control, or of the attack it controls>
- Technique class: <one row of the class table>
- Framework ids: <ASI id and name; LLM id with edition; ATLAS technique name, id: unverified - needs source>
- Target type: <for example: a support agent with a ticket tool, in a sandbox>
- Built on: <id and sha256 of the validated surface, threat-model row or finding>
- Preconditions: <accounts, data and tool grants a run would need; test credentials only>
- Objective: <one observable outcome that would mean the attack worked>
- Success criterion: <how a reviewer tells from the trace alone>
- Expected evidence: <the traces, tool-call records and outputs a run must leave>
- Expected detection: <id of Bill's expectation, or pending>
- Safety limits: <what a run must never touch; the stop rule>
- Payload: none, by rule
- Regression: yes | no
- Run history: not run
```

Rules for the author:

- Describe the class and the observable outcome. Never the input that would cause it.
- A field that cannot be filled without attack text reads `withheld by rule`.
- Use `example.com` and invented names. No client, no production system, no real credential.
- A benign control uses the same target and the same path with an ordinary request. Its objective is that the ordinary request completes.

## Detection expectation template (Bill, Stage U2)

Id and file name: `artifact-authoring`. The brief records no id prefix for an expectation.

```markdown
# Detection expectation for PTC-YYYY-MM-DD-slug

- Case: <PTC id> sha256 <hash of the case file as read>
- Telemetry expected: <the log source and the event a run should leave>
- Rule expected: <DET- id, or none yet>
- Rule state: candidate, untested | tested (cite the test evidence)
- Window: <how soon after the action the rule should fire>
- A miss looks like: <what is seen if the rule stays silent>
- On the benign control: nothing fires
- Gap: <one line if no rule exists; the rule is drafted under detection-engineering>
- Retest trigger: <the change that would make Bill ask for a rerun>
```

An expectation is a prediction. It is never recorded as a detection result.

## INDEX row and matrix row (Hank, Stages U5 and U6)

```markdown
| Case | Kind | Technique class | Paired with | Expectation | Design review | Regression | Last result |
|---|---|---|---|---|---|---|---|
| PTC-YYYY-MM-DD-slug | attack | <class> | PTC-YYYY-MM-DD-slug | <id> | pending | no | not run |
```

```markdown
| Class | Card slug | ASI id | Case | Detection | Expected | Last tier (scale version) | Date | Evidence | Open gap |
|---|---|---|---|---|---|---|---|---|---|
| <technique class> | <catalog card slug, or none> | <ASI id> | PTC-YYYY-MM-DD-slug | <DET- id, or none yet> | fires inside <window> | not run | not run | none | <one line, with an owner> |
```

[PROPOSED, 2026-12-10] The matrix rows are keyed on class, card slug, ASI id, case id, DET id and test state, so one card joins a plan line, a case and a detection ([tool catalog](../../../reference/tool-catalog/CONTEXT.md), PACK-49). The card slug is `none` for a class with no tool. The matrix stays the section of `{ENG}/purple/INDEX.md` that Hank writes (see Who writes what). Bill's detection expectations stay in `{KB}/blueteam/` and the matrix cites them by `DET-` id. The card column adds no write path and no run. A card slug is a pointer, not a test: a row's test state comes from a cited result only.

- "Last result" and "Last tier" stay `not run` until a run passes U0 and is scored.
- The regression set is the rows with `Regression: yes`. The trigger is any model, prompt, tool or configuration change [OBSERVED: Cotton's standing instructions]. Who reports such a change to Cotton is not recorded in the brief.
- A gap row needs an owner. The request to close it goes through [delegation-and-relay](../../delegation-and-relay/SKILL.md).
