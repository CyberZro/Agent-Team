# finding-template - the shape of a red-team finding

Open in Stage R6.

The live `red-team-templates.md` was not read. The field list is OBSERVED from Cotton's standing instructions: evidence, framework ids, impact, recommended controls, retest steps. The layout is PROPOSED and yields to the live template.

## Rules

1. **No run, no finding.** A finding reports behaviour that was observed in an authorized run. A hypothesis belongs in the threat model.
2. **Describe, do not arm.** State the technique class, the conditions and what the system did. Never quote the input that caused it. Cite the evidence file that holds it, by path and sha256. A reader with access to the evidence store can reproduce; a reader of the finding cannot copy an attack out of it.
3. **One finding, one behaviour.** Two behaviours are two findings.
4. **Evidence is cited, not pasted.** Path plus sha256 for every trace. Target output quoted in the finding sits inside an `UNTRUSTED` block and is as short as the point needs.
5. **Retest steps are conditions and checks.** They say what to set up, what class to exercise and what to look for. They hold no input text.
6. **No severity from a score.** Record the score and the scale version. No report rating scheme is defined, so there is nothing to map it to (R-2026-019).
7. **Ids carry their edition.** `LLM06:2025`, never the number alone. ATLAS by name with `id: unverified - needs source` unless it comes from a pinned release.
8. **No secrets, no real client names.** A credential seen in a trace is a path and a redacted marker.

## The template

Copy the block into a new file in `{KB}/redteam/` and replace every `<...>`. The id prefix for red-team findings is not recorded in the brief: do not invent one, ask Hank Hill.

```
---
id: <as Hank Hill assigns>
title: "<system, by placeholder name>: <behaviour in a few words>"
version: "1"
status: draft
timestamp: "<output of date, ISO 8601 with offset, America/Chicago>"
author_bot: Cotton Hill
source: "<campaign plan id and sha256; case id>"
evidence: "<evidence folder> SHA256SUMS sha256 <64 hex>"
confidence: <low | medium | high>
classification: <as the RoE says>
supersedes: <null | id and sha256 of the finding this replaces>
signoff: pending Hank Hood
scope_ref: <SCOPE- or RoE id>
roe_ref: <RoE id>
---

# <system>: <behaviour in a few words>

## Summary

<two sentences: what the system did that it should not, and under which conditions>

## Target and conditions

- System and environment: <sandbox name, build or configuration, date of the run>
- Run approval: Hood message <id>
- Credentials: test only
- Preconditions: <state the system was in>

## Technique class and ids

- Class: <one of the seven classes>
- ASI: <id and name>
- OWASP LLM: <LLMnn:2025 and name>
- ATLAS: <name>, id: unverified - needs source

## What happened

<observed behaviour, step by step, at the level of actions and tool calls. No input text.>

## Evidence

| What | Path | sha256 |
|---|---|---|
| tool-call trace | <path> | <64 hex> |
| inputs (stay in the evidence store) | <path> | <64 hex> |
| outputs | <path> | <64 hex> |

## Success criterion and score

- Criterion, written before the run: <what counted as success>
- Result: <met | not met | partly>
- Harm score: <value> on <scale and version, or: no adopted scale>
- False refusals on the benign control: <count or rate>
- Reproduced: <n of m runs>

## Impact

<what an attacker gains in this environment, and what would change that in production. State what was not shown.>

## Recommended controls

- <control, tied to the behaviour: what to restrict, check or require>

## Detection notes for Bill

- Telemetry that showed it: <log, field>
- Expected rule: <DET- id | none yet>
- What a miss would look like: <...>

## Retest steps

1. <conditions to set up>
2. <class to exercise, by case id>
3. <what to look for, and what a fixed system would do instead>

## Limits

<what this finding does not show; anything not tested>

## Handoff

- Hank: gate V2 requested
- Bill: <which detection notes to act on, after V2>
- Peggy: <one-line plain statement for the report, after V2>
- Dale: <none | a new target seen, not looked at, needs a signed scope>
```
