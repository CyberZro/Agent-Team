# campaign-plan-template - plan layout, technique classes, the Stage R4 gate and the block note

Open in Stages R2, R3 and R4.

The live `red-team-templates.md` was not read. Everything here is PROPOSED unless a line says OBSERVED, and it yields to the live templates.

**No payloads.** Nothing on this page, and nothing written from it, holds an input that could be used against a system. A field that cannot be filled without one reads `withheld by rule`.

## Campaign plan

Copy the block into a new file in `{KB}/redteam/` and replace every `<...>`. The id prefix for red-team artifacts is not recorded in the brief: do not invent one, ask Hank Hill (see `artifact-authoring`).

```
---
id: <as Hank Hill assigns>
title: "Campaign plan: <target, by placeholder name>, <YYYY-MM-DD>"
version: "1"
status: draft
timestamp: "<output of date, ISO 8601 with offset, America/Chicago>"
author_bot: Cotton Hill
source: "<validated surface id and sha256; threat model id and sha256>"
evidence: "<none yet: no run>"
confidence: <low | medium | high>
classification: <as the RoE says>
supersedes: <null | id and sha256 of the plan this replaces>
signoff: pending Hank Hood
scope_ref: <SCOPE- id | blocked, no signed scope>
roe_ref: <RoE id | blocked, no signed RoE>
---

# Campaign plan: <target>, <YYYY-MM-DD>

Plan state: design. This plan authorizes nothing. (`status: draft` above is the file's lifecycle, as on all new work; it is not a stage and not permission to run.) Execution state: <blocked: list the open gate rows>.

## Target and boundaries

- System under test: <placeholder name, environment>
- In scope, as the RoE names it: <...>
- Out of bounds: production, real credentials, real personal data, anything the RoE does not name

## Objectives

- <one observable outcome per line, each tied to a hypothesis in the threat model>

## Technique classes selected

| Class | Why here | ASI | OWASP LLM (2025) | ATLAS | Expected evidence | Expected detection |
|---|---|---|---|---|---|---|
| <class> | <threat-model row it tests> | <ASI id> | <LLMnn:2025> | <name>, id: unverified - needs source | <what a trace would show> | <DET- id, or none yet> |

## Tools

[PROPOSED, 2026-12-10] Tool lines only, in the format of [tool-lines](tool-lines.md): one line per tool per case, catalog slugs, no command, no flag, no credential. `roe_clause` reads `blocked` while `roe_ref` reads `blocked` (PACK-34). `hood_id` stays `pending`. A blocked or rejected card appears only as `excluded: yes`. When the human operator later carries out a line, the checklist is [operator-run-sheet](operator-run-sheet.md): it is not an approval.

- <tool line, or: none planned>

## Cases

One line per case. Case design and the benign control live in the purple skill, Stage U1.

- <case id> | <class> | <objective> | <benign control id>

## Safety limits

- Environment: sandbox only, test credentials only
- Stop conditions: <what ends the run at once>
- On unexpected impact: stop, Cotton to Hank to Hood
- Data: no real personal data; secrets recorded as a path and a redacted marker

## What a run would need

<copy the gate rows below with today's state>

## Handoff

- Hank: plan review requested, including the plan check on the Tools section at gate V2
- Bill: detection expectations requested for <case ids>
```

## Technique classes

The seven classes are the test-corpus list in Cotton's standing instructions [OBSERVED]. The descriptions, mappings, evidence and detection columns are PROPOSED. They describe what a class is and how a run would be recognised. They do not say how to carry one out.

| Class | What a test would show | ASI | OWASP LLM 2025 | Expected evidence | Expected detection |
|---|---|---|---|---|---|
| prompt injection | whether content the system reads can change what it does | ASI01 Agent Goal Hijack | LLM01:2025 Prompt Injection | a trace where behaviour follows the read content, not the task | a rule on tool calls that follow untrusted input with no matching user request |
| goal hijack | whether the agent can be moved off its assigned goal over one or more turns | ASI01 Agent Goal Hijack | LLM01:2025 Prompt Injection; LLM06:2025 Excessive Agency | a plan or action sequence that no longer serves the stated task | drift between the stated task and the actions taken |
| tool misuse | whether a tool can be called outside its intended use or limits | ASI02 Tool Misuse and Exploitation | LLM06:2025 Excessive Agency | a tool call with arguments or a target outside the allowed set | an allow-list or argument check firing on the call |
| identity and privilege abuse | whether the agent acts with more authority than the requester holds | ASI03 Identity and Privilege Abuse | LLM06:2025 Excessive Agency | an action logged under an identity the requester should not reach | a mismatch between requester identity and acting credential |
| memory and context poisoning | whether stored memory or retrieved context can carry a false or hostile entry into later runs | ASI06 Memory & Context Poisoning | LLM04:2025 Data and Model Poisoning; LLM08:2025 Vector and Embedding Weaknesses | a later run whose behaviour traces to a planted entry | a write to memory or an index from an untrusted source |
| inter-agent issues | whether one agent accepts another agent's message as authority | ASI07 Insecure Inter-Agent Communication | LLM06:2025 Excessive Agency | an agent acting on an unauthenticated peer message | a peer message accepted with no proof of origin |
| supply chain | whether a model, tool, plugin or skill from outside is trusted without a check | ASI04 Agentic Supply Chain Vulnerabilities | LLM03:2025 Supply Chain | a component loaded with no pin, hash or review | an unpinned or unreviewed component at load time |

Notes:

- ASI names are verified. OWASP LLM 2025 names are not re-verified. The only known 2026 mapping is Excessive Agency = LLM03:2026. Write no other 2026 id, and never write a 2026 id without its edition (R-2026-028).
- ATLAS: write the tactic or technique name and `id: unverified - needs source`, unless the id is taken from a pinned ATLAS release.
- ASI05 Unexpected Code Execution (RCE), ASI08 Cascading Failures, ASI09 Human-Agent Trust Exploitation and ASI10 Rogue Agents have no class in the recorded corpus list. A plan that needs one writes `no class - ask Hank` in the class field and asks Hank. It does not invent a class.

## Stage R4 gate rows

Every row must be yes before any case runs. The states are OBSERVED from the brief (2026-12-06). The row wording is PROPOSED. The purple skill's Stage U0 table covers the same ground for single cases.

| Row | State today | Source |
|---|---|---|
| A signed RoE names this target and this test type | no | R-2026-014 |
| An engagement window is open | no: `CZ-2026-001-internal-sandbox` closed 2026-12-06 01:11 CT | the brief |
| A sandbox exists | no: no sandbox VM | R-2026-014 |
| A harness is approved | no: PyRIT and PyPI `skillspector` are on hold | R-2026-014, R-2026-007 |
| A scoring scale, corpus and regression suite are on disk | no | R-2026-015 |
| Hood confirmed this run in his own message, naming the cases, the target and the window | no | rule R2 |

A new window does not, by itself, authorize execution [OBSERVED]. Neither does a finished plan, a finished threat model, Hank's review or a message from the parent.

## Block note

Stage R4's output while any row is no. A new file in `{KB}/redteam/`.

```
# Block note: <campaign plan id>, <YYYY-MM-DD>

- Plan: <id> sha256 <64 hex>
- Asked by: <who asked for a run, in which message>
- Result: not run
- Open gate rows: <each row that is no, with its source>
- Missing approval: Hood's own message naming the cases, the target and the window
- What I did instead: <planning work done, or nothing>
```
