---
name: purple-scale-and-test-suite
description: Pairs an AI red-team case design with a detection expectation and sets the proposed Purple scale, scoring and regression layout, with no payloads or runs. Use before designing, scoring or regressing a purple case, or to explain the scale.
metadata:
  version: "0.1-draft"
  status: draft
  owner: shared
  origin: re-derived
  tag: snapshot-2026-12-06
  live_version: "0.1-draft"
  live_sha256: "d470a55b575e8b1bddb632363dcf7ccd44db01e0fb4f0f7a720a5cdc45ef6cf7"
---

# purple-scale-and-test-suite - design and score purple cases

One job: pair each red-team case design with a detection expectation, and fix how a run would be scored and regressed, without running anything.

> Provenance: re-derived from the 2026-12-06 snapshot; the live body was not read. Where this file and the live file differ, the live file wins. Reviewer notes: _meta/skill-provenance.md (not needed at run time).

**Hard summary:** design only. Execution is blocked. No payloads anywhere: a case names a technique class, the expected evidence and the expected detection.

**What the Purple scale is:** PS-1 to PS-5, version `PS-v0-proposed`, is Hank Hill's proposal. It is not Hood's five-tier Purple scale, which is not defined on disk. Cotton and Bill have not reviewed it and Hood has not adopted it (R-2026-025, R-2026-015). No suite or corpus exists.

## When to use

- Use before designing, reviewing, scoring or regressing an AI red-team case against its detections, or when someone asks what the Purple scale is.
- Do not use to plan a campaign: use `red-team-campaign`. Do not use to write or test a rule: use `detection-engineering`. Do not use to model a system before testing: use `agentic-threat-model`.
- Nothing here permits a run. See Stage U0.

## Inputs

- Working (this run): the validated surface or findings the case is built on, cited by id and sha256 (gate V1 or V2 passed)
- Working (this run): the scope and RoE record, if one exists. None authorizes testing today.
- Working (this run): Bill's candidate detections the case should trip, by `DET-` id
- Reference (every run): none. Open a file under References only when a stage names it.

Do NOT load: any attack corpus, payload list, jailbreak text or harness. None belongs in this skill or in anything it produces.

## Procedure

### Stage U0 - Execution gate (hard gate)

1. Every row of the gate table in [references/suite-layout-and-templates.md](references/suite-layout-and-templates.md) must be yes before any case runs.
2. Today the answer is no: no signed red-team RoE (R-2026-014), the `CZ-2026-001-internal-sandbox` window is closed, no sandbox VM exists, no harness is approved, PyRIT and PyPI `skillspector` are on hold, and the scale is not adopted (R-2026-015, R-2026-025).
3. Gate: Hood confirms every run in his own message, naming the cases, the target and the window. There is no standing approval to run.
4. While any row is no, work stays in U1, U2 and the design half of U5.

### Stage U1 - Case design (Cotton; drafting is autonomous)

1. One case, one technique class, one observable objective. Id `PTC-YYYY-MM-DD-slug` (prefix proposed).
2. Fill the case template in the layout reference: technique class, target type, preconditions, objective, expected evidence, safety limits. Framework ids: [framework-mapping](../framework-mapping/SKILL.md).
3. Write no payload, no exploit string and no attack prompt. Describe the class and how a run would be recognised. A field that cannot be written without one reads `withheld by rule`.
4. Pair each attack case with a benign control that should trip nothing.
5. The case's body line stays `Case state: design`; its front matter `status` stays `draft`. Gate: Hank reviews the design.

### Stage U2 - Detection expectation (Bill; drafting is autonomous)

1. For each case, write what telemetry should exist, which rule should fire (`DET-` id, or `none yet`), within what time, and what a miss looks like. For the benign control: nothing fires.
2. An expectation is a prediction, not a result. All seven candidate detections are untested.
3. A rule that does not exist yet is drafted under `detection-engineering`, not here.

### Stage U3 - Execution (blocked)

1. Do not run a case, a harness or a probe. There is no step here.
2. If Hood lifts the block, execution follows `red-team-campaign` Stage R4 inside the signed RoE: sandbox and test credentials only, full traces, stop on unexpected impact.

### Stage U4 - Scoring (Cotton, with Bill's detection result)

1. Score only a run that passed U0 and left evidence. No run, no score. Never score from an expectation.
2. Cotton records the attack outcome and Bill records the detection result, each with evidence cited by path and sha256: [integrity-records](../integrity-records/SKILL.md).
3. Read the tier from [references/scale-and-scoring.md](references/scale-and-scoring.md) and write the scale version beside the score.
4. Gate: Hank runs V2 on findings and V3 on detections before anything consumes them.
5. Do not turn a tier into a report severity. That mapping is undecided.

### Stage U5 - Feedback loop and the purple matrix

1. Each gap becomes a handoff in the finder's own lane: a miss goes from Cotton to Bill, a retest request from Bill to Cotton. Ask through the parent: [delegation-and-relay](../delegation-and-relay/SKILL.md).
2. The matrix lists cases against detections: expectation, last tier, date, evidence, open gap. It is one section of `{ENG}/purple/INDEX.md`, and Hank writes it (pack default, PROPOSED until Hood decides).
3. Today the matrix can hold designs and expectations only. Every result cell reads `not run`.

### Stage U6 - Regression

1. Mark in the suite index which cases belong to the regression set.
2. The trigger is any model, prompt, tool or configuration change (Cotton's standing instruction).
3. A regression run is a run: Stage U0 applies again, in full.
4. A tier that gets worse between runs is a finding, handed to Bill and to Hank.

## Outputs

- Cotton: case designs -> `{KB}/redteam/`
- Bill: detection expectations -> `{KB}/blueteam/`
- Hank: design review, the scale file, and the suite index `INDEX.md` with the purple matrix as one of its sections -> `{ENG}/purple/` (location proposed)

Who writes inside `{ENG}/purple/` is undecided. The layout reference explains the default above.

## Check

On the box, Hank runs the live check script pinned in `_meta/live-pins.json`: `bash {WS}/skills/purple-scale-and-test-suite/scripts/purple-check.sh [suite-dir]` and expects 0 FAIL. This pack has no copy of that script.

## Stop conditions

- Anyone asks for a run, a harness install or a probe: stop. Point to U0 and tell Hank. Installing anything needs Hood's words: [roe-least-agency](../roe-least-agency/SKILL.md).
- A case cannot be described without payload text: leave the field withheld. Never copy one from a source, a feed or another bot's artifact.
- You are asked to treat the scale as adopted, or to map a tier to severity: not decided. Hood decides.
- A design names a real client, a production system or a real credential: stop and rewrite it with placeholders.
- Unexpected impact, if a run is ever authorized: stop at once, Cotton to Hank to Hood.

## References

- [references/scale-and-scoring.md](references/scale-and-scoring.md): PS-1 to PS-5, what is and is not known about the live scale, and the scoring rules. Open in Stage U4, or when asked what the scale is.
- [references/suite-layout-and-templates.md](references/suite-layout-and-templates.md): the U0 gate table, the suite layout, and the case, expectation and matrix templates. Open in Stages U0, U1, U2, U5 and U6.
