# severity-model-proposal - a rating scheme for client findings, for Hood to decide

**Status: PROPOSED. Nothing here is adopted.** One job: give Hood a rating scheme to decide on. It answers R-2026-019 (no rating scheme is defined) and is recorded as PACK-79 in [decisions.md](decisions.md). Until Hood decides in his own message, cited by id, `report-generation` keeps writing `PROPOSED scheme, not adopted` beside every rating. Nothing in this file approves anything.

## Problem

- No rating scheme exists (R-2026-019). The likelihood and impact matrix in `bots/peggy-hill/skills/report-generation/references/report-skeleton.md` is Peggy's proposal.
- A rating today is a judgement with no recorded inputs. Kahn cannot recompute it, and two reviewers can rate the same finding differently.
- Cotton's finding template says "no severity from a score", because there is nothing to map a score to.
- Purple-scale tiers and harm scores have no adopted scale either (R-2026-015). This proposal does not decide that.

## Proposal A (recommended): three lines per finding, never folded into one number

| Line | What it says | Input | Who can check it |
|---|---|---|---|
| Technical severity | how bad the weakness is in general | a CVSS v4.0 vector, then its score and band | anyone with the vector and a calculator |
| Client risk | how bad it is for this client | Peggy's likelihood and impact matrix, each argued from claim ids | Kahn, from the cited claims |
| Priority | how fast to act | one of `Track`, `Track*`, `Attend`, `Act`, with the decision points written out | Kahn, from the written decision points |

Rules:

1. The headline rating in the report is **client risk**. The CVSS band never overrides it. When the two differ by two bands or more, one sentence says why.
2. **Technical severity.** Write the full vector, for example `CVSS:4.0/AV:N/AC:L/AT:N/PR:H/UI:N/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N` (an example vector from the FIRST specification). Name the metric groups used: `CVSS-B` for base metrics only; `CVSS-BT`, `CVSS-BE` or `CVSS-BTE` when threat or environmental metrics are argued from claim ids. Until a checked calculator is in the pack, write `score: not computed`. Never type a score from memory.
3. **Band**, once a score exists: None 0.0; Low 0.1 to 3.9; Medium 4.0 to 6.9; High 7.0 to 8.9; Critical 9.0 to 10.0.
4. **Where CVSS does not fit**, such as a model-behaviour finding or a policy gap, write `CVSS: not applicable` and one sentence on why. The finding still gets client risk and priority.
5. **Priority** follows the shape of CISA's SSVC decision tree. Write each input in a few words: exploitation status, whether exploitation is automatable, technical impact, how widespread the affected system is in the client's mission, and the impact on public well-being. Where the client did not state the last two, write `not stated`. Then give one outcome:
   - `Track`: no action beyond normal update timelines.
   - `Track*`: the same, with closer watch.
   - `Attend`: supervisors act sooner than normal timelines.
   - `Act`: leadership acts as soon as possible.
6. No rating without claim ids. A rating the claims do not support is cut, like any claim.
7. A purple-scale tier, a harm score or a scanner's severity is not a rating, and none is mapped to one.

## Options for Hood

| Option | What it is | For | Against |
|---|---|---|---|
| A (recommended) | the three lines above | reproducible technical line; client context kept; urgency stated separately | three fields per finding |
| B | CVSS v4.0 band alone | one familiar number | ignores the client's context; fits AI and policy findings badly |
| C | the matrix alone (today's proposal) | simple | not reproducible; no shared reference |

## Tooling: what can be built now, and what waits

- **Can be built now, not built:** a vector-shape check in `report_draft_lint.py`. It would report a `CVSS:4.0` vector that lacks the prefix, misses or repeats one of the eleven mandatory base metrics (AV, AC, AT, PR, UI, VC, VI, VA, SC, SI, SA), uses a value outside the specification's table, or names an unknown metric. It is left unbuilt until Hood answers decision 2 below (FAIL or WARN). The metric names and values are facts from the FIRST specification's vector-string table.
- **Waits: the score.** CVSS v4.0 scores come from a lookup table of macrovectors and an interpolation step. They are not a formula one can type. The candidate is a standard-library port of Red Hat's `cvss-v4-calculator` (BSD-2-Clause), self-tested against a second calculator. Copying that code is third-party intake, so it waits for the paused intake to resume ([decisions.md](decisions.md), "Third-party skills", PACK-39 to PACK-43) and for Hood's own words approving this copy. Until then the line reads `score: not computed`.
- **Later, needs a fetch approval:** optional context lines from dated, hashed snapshots of CISA KEV (in the list or not, and the date added) and FIRST EPSS (likelihood only, never severity).

## Decision asked of Hood

1. Pick A, B or C, or amend one.
2. On A, say whether a malformed vector may FAIL a draft or only WARN.
3. Say whether the score calculator may be built from the BSD-2 source once the intake resumes, or name another source.

When Hood answers, the rating section of `report-skeleton.md`, the `report_draft_lint.py` check, Kahn's checklist and this file's status change together, under the decision row in `decisions.md`.

## Sources (read 2026-12-13)

- FIRST, *CVSS v4.0 Specification Document*, `https://www.first.org/cvss/v4.0/specification-document`: the nomenclature table, the vector-string table (metric names, values, which are mandatory), and the qualitative severity rating scale. Facts are restated, not copied.
- CISA, *Stakeholder-Specific Vulnerability Categorization (SSVC)*, `https://www.cisa.gov/stakeholder-specific-vulnerability-categorization-ssvc`: the four outcomes and the five decision values. Written here in the pack's own words. The CERT/CC SSVC documentation is not copied.
- Red Hat Product Security, `cvss-v4-calculator`, `https://github.com/RedHatProductSecurity/cvss-v4-calculator`, BSD-2-Clause: candidate source for the score, not copied.
