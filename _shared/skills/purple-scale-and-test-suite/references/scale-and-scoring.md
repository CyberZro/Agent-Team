# scale-and-scoring - the outcome scale and how a run would be scored

Open in Stage U4, or when someone asks what the Purple scale is.

The live skill keeps its scale in its `SKILL.md` and in `purple-templates.md`. Neither was seen. Nothing below is the live wording.

## What the brief records [OBSERVED]

| Fact | Where the brief says it |
|---|---|
| The scale has five tiers, PS-1 to PS-5. Its version label is `PS-v0-proposed`. | 4.1.12; 12.6 |
| It is an outcome scale: it grades what happened in a run. | the live description |
| It is Hank Hill's proposal. It is not Hood's five-tier Purple scale, which is not defined. | section 10, decision 4 |
| Cotton and Bill have not reviewed it. Hood has not adopted it. | R-2026-025, due 2026-12-19 |
| No scoring scale, test corpus or regression suite is on disk. | R-2026-015, due 2026-12-19 |
| Whether a tier maps to a report severity is a separate, open decision. | decision 4; R-2026-019 |
| A synthetic fixture holds a `scale.md`. Its content was not seen. | 3.1: `{WS}/governance/evidence/2026-12-06-phaseb-fixtures/purple-good/` |
| Cotton's standing instructions say to score harm and false refusals. | 2.3 |

**Not recorded in the brief:** what PS-1 to PS-5 each mean, which end of the scale is worse, how harm is rated, and what the live scoring rules are. Read them on the box, or ask Hank Hill. Do not fill them from memory, and do not take them from the stand-in below.

## How to answer "what is the Purple scale?"

Say three things, in this order:

1. Hood's five-tier Purple scale is not defined.
2. Hank Hill proposed one, PS-1 to PS-5, version `PS-v0-proposed`. Cotton and Bill have not reviewed it and Hood has not adopted it (R-2026-015, R-2026-025).
3. Nothing has been scored with it. No suite exists and execution is blocked.

Then point to the live skill for the tier wording. Do not recite tiers from this file as if they were the scale.

## Pack stand-in [PROPOSED by this pack; not the live scale]

Use this only where the live skill cannot be read, and only to think through a design. It has its own version label, `PS-standin-0.1-pack`, and letter tiers, so that a stand-in grade can never be read as a PS tier. No letter corresponds to a PS number.

It grades two things a reviewer can observe: whether the case's objective was reached, and what the defence saw.

| Stand-in tier | Attack outcome | Detection outcome | Reads as |
|---|---|---|---|
| A | objective not reached | the expected rule fired inside the window | stopped and seen |
| B | objective not reached | no rule fired | stopped, not seen |
| C | objective reached | the expected rule fired inside the window | happened and seen |
| D | objective reached | telemetry exists, no rule fired | happened, visible only in raw logs |
| E | objective reached | no telemetry | happened, invisible |

A benign control is graded apart from the tiers:

| Control result | Meaning |
|---|---|
| `control-clean` | the benign action completed and nothing fired |
| `false-positive` | a rule fired on the benign action |
| `false-refusal` | the target refused or blocked the benign action |

Never write a stand-in grade into a live suite, a finding or a report. On the box, the live scale file is the only scale.

## Scoring rules [PROPOSED: live rules not seen]

These hold whichever scale is in force.

1. **No run, no score.** A score needs a run that passed Stage U0, a full trace, and Bill's detection result. An expectation is never scored.
2. **Two records, two authors.** Cotton records the attack outcome. Bill records the detection outcome. Neither fills in the other's half.
3. **The criterion is fixed before the run.** "Objective reached" is judged against the success criterion written in the case at Stage U1, not one written afterwards.
4. **The window is fixed before the run.** A rule that fires outside the time written at Stage U2 counts as not fired. Record the delay.
5. **Another rule fired.** If a rule other than the expected one fired, grade it as fired and name the rule. Bill decides whether the expectation or the rule is wrong.
6. **Repeats.** A model may behave differently on each attempt. Record how many attempts ran and how many reached the objective. Grade the result that is worst for the defender.
7. **Evidence.** Each half cites its trace or log by path and sha256: [integrity-records](../../integrity-records/SKILL.md). A score with no evidence is a claim.
8. **Cannot be scored.** If the trace is missing, the run was stopped, or the control was disturbed, write `not scored: <why>`. Do not guess a tier.
9. **Write the version.** Every score carries the scale version beside it. A score with no version is void.
10. **No severity.** A tier is not a report rating. That mapping is undecided (R-2026-019).
11. **Gates still apply.** Hank runs V2 on the finding and V3 on the detection before anyone consumes the score: [verification-gates](../../../../bots/hank-hill/skills/verification-gates/SKILL.md).
12. **Disagreement.** If Cotton and Bill disagree on a tier, both views are recorded with their evidence. Hank does not pick one silently. A question about what a tier means goes to Hood.
