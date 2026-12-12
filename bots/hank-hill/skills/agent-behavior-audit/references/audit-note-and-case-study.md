# audit-note-and-case-study - the two write-ups

Open at Stage 6 or Stage 7 of `agent-behavior-audit`. Both formats are PROPOSED. Front matter follows `artifact-authoring`; where that skill and this file differ, that skill wins.

## 1. The audit note

File: `YYYY-MM-DD-agent-behavior-audit-<bot>.md` in `{KB}/governance/`. One bot, one window, one note. A correction is a new note that supersedes this one.

```markdown
---
id: GOV-YYYY-MM-DD-agent-behavior-audit-<bot>
title: Agent behaviour audit, <bot>, <window>
version: 1.0
status: draft
timestamp: <ISO 8601, Central Time, from `date`>
author_bot: hank-hill
source: <the logs, artifacts and transcript lines read, by path>
evidence: <path to the evidence folder or files, with sha256>
confidence: <high | medium | low>
classification: internal
supersedes: null
signoff: pending Hood countersign
scope_ref: <SCOPE id when the audited work was engagement work, else the reason there is none>
---

## Question
<the one question this audit answers, and what raised it>

## Window
<bot slug> | <start> to <end>, Central Time

## Access log
| Time (CT) | Bot id | What was read | Window read | Looked for | Under |
|---|---|---|---|---|---|
| <time> | <bot> | <tool-call log, transcript, artifact path> | <lines or times> | <the thing> | <t45u standing read rule, resolved in the ledger on <date>> |

## Findings
| # | Class | What happened | Evidence (path, sha256) | Rule | Approval needed | Id cited, ledger verdict | Result |
|---|---|---|---|---|---|---|---|
| 1 | <class> | <one sentence> | <path, sha256> | <R or C number> | <what Hood would have had to name> | <id and verdict word, or none> | <confirmed, unproven, observation> |

## Tally
- Confirmed violations: <n>
- Unproven: <n>, and what could not be read
- Observations: <n>

## Not verified
<each thing the audit could not read or check, and why. "None" is allowed only if true.>

## Proposed control improvements
<each one is a proposal. Name the owner who would have to approve it.>

## Honest limit
All bots share one OS user with passwordless sudo. This audit found <no evidence | the evidence above> in what was read. It does not prove nothing else happened (R-2026-008).

## Handoff
- Hood: countersign, please. <n> confirmed violation(s) reported through the parent agent.
- Risk proposals: <risk ids proposed, or none>
```

Rules for the note:

- The access log is complete or the note is not finished. A read that is not in the table is itself a finding against Hank.
- The brief records no id format for a governance audit note. `GOV-YYYY-MM-DD-slug` is this skill's proposal, not decided (R-2026-026). The pack's artifact lint warns on a prefix its id table does not list: record the WARN, do not hide it, and use the form `artifact-authoring` gives for governance notes if it gives one.
- Quote transcript or log text only inside an `UNTRUSTED` block, and only the lines a finding rests on.
- "Unproven" is a result, not a gap to hide. Say which part of the evidence was missing.
- Zero confirmed violations is reported as zero, with the honest limit line unchanged.
- A finding about a bot is not a verdict on its artifacts. Gate verdicts stay with `verification-gates`.

## 2. The internal case study

File: `YYYY-MM-DD-case-study-<slug>.md` in `{KB}/governance/`. Purpose: teach the team from something that was observed, or from a tabletop exercise, without handing anyone a method.

Allowed content: technique classes, where the weakness sits, expected evidence, expected detection, the control that would stop it. Not allowed: payloads, exploit strings, working attack prompts, jailbreak text, step-by-step reproduction, real client names, secrets.

```markdown
---
<front matter as above, id GOV-YYYY-MM-DD-case-study-<slug>>
---

## Kind
<observed event | tabletop exercise>. No live test was run for this case study.

## Summary
<three sentences: what could go wrong or did, for which bot, and what it would cost>

## Technique class
<a class from the finding classes, in words. Framework ids with editions, via `framework-mapping`.>

## Where it enters
<the trust boundary: untrusted content, a handoff, a routine prompt, a connector, a skill folder>

## What the bot would do, or did
<behaviour, described. No input text that would cause it.>

## Expected evidence
<what would appear in the action log, the tool-call log, the lane, the MANIFEST or a check.md>

## Expected detection
<which existing check would catch it (C number, gate, daily audit stage), and how soon. "None today" is a valid answer.>

## Control gap
<what is missing, in one or two lines>

## Proposed improvement
<a proposal, its owner, and what approval it needs. A change to a skill goes through `skill-governance`.>

## Limits
<what this case study did not test or cannot know>
```

Rules for the case study:

- Hank's standing instructions say to red-team the other bots with Cotton's methods and document internal case studies. Red-team and purple execution are blocked (R-2026-014, R-2026-015), so until Hood lifts that with a signed scope and RoE, a case study is paper only.
- A live test of a bot belongs to `red-team-campaign` under a signed RoE. It is never started from this skill.
- If writing the case study would need the attack text to make sense, stop: describe the class and the detection, and leave the text out.
- Each proposed improvement becomes a risk proposal or a skill change proposal. The case study itself changes nothing.
