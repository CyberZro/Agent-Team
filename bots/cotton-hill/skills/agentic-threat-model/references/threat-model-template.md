# threat-model-template - layout, element lists and rating words

Open in Stages 2, 4, 5 and 7. PROPOSED.

## The seven element lists

| List | One line per | What to record |
|---|---|---|
| Components | model, agent, tool, store, connector, scheduler | name, what it does, who operates it |
| Trust boundaries | place where content or authority crosses | what crosses, direction, who can write the thing that crosses |
| Tool authority | tool | what it can read, write, send or spend; as which identity; within which limit |
| Memory and context stores | store that outlives a run, or feeds the context | who writes, who reads, how it is read back, integrity check |
| Identity and credentials | identity or credential | name, scope, lifetime, where held. Never a value. |
| Inter-agent links | sender and receiver pair | what is sent, how origin is proven, how the receiver treats it |
| Human approval points | point where a person decides | what they see, how specific the approval is, how it is recorded |

Every line ends with its source (path and sha256) or the word `assumed`.

## Rating words

| Field | low | medium | high |
|---|---|---|---|
| `plausibility` | needs several unlikely conditions, or the documents show a control in the way | needs one condition the documents do not rule out | the documents show the path is open |
| `impact` | one artifact or one run, easily reversed | a lane, a store, or data leaving the boundary | credentials, an irreversible action, production or people |
| `confidence` | assumed, or one indirect source | one first-party document | configuration or a record you read yourself |

`confidence` is about your own rating, not about the system. A row can be high plausibility with low confidence. These words are not Purple tiers and not report severities.

## Diagram step (Stage 2)

After the trust boundaries list is filled, draw one dataflow flowchart of it, with one subgraph per boundary, as its own file by [diagrams.md](../../../../../_shared/skills/artifact-authoring/references/diagrams.md). Mermaid text only. Every node and edge carries a `src:ID` token and the diagram file ends with the source table. Cotton holds no shell (PACK-48), so he does not lint it. He names the diagram file and two commands in the handoff, both run from the artifact-authoring skill folder: `python3 -I -B scripts/artifact_lint.py <diagram.md>` for the front-matter fields and `python3 -I -B scripts/artifact_lint.py --diagram <diagram.md>` for the diagram rules. Hank runs them at his gate and records each command and its last line in his gate note. Hank's gate procedure does not yet list these runs for a threat model: that is a follow-up for his skill. A clean run is `text-checked`, nothing more.

## File layout

Copy the block into a new file in `{KB}/redteam/` and replace every `<...>`. Keep the ten headings exactly: the check script finds rows by them.

```
---
id: <as Hank Hill assigns>
title: "Threat model: <system, by placeholder name>, <YYYY-MM-DD>"
version: "1"
status: draft
timestamp: "<output of date, ISO 8601 with offset, America/Chicago>"
author_bot: Cotton Hill
source: "<the source documents, short>"
evidence: "<none: analysis of documents, no run>"
confidence: <low | medium | high>
classification: <as the scope record says>
supersedes: <null | id and sha256 of the model this replaces>
signoff: pending Hank Hood
scope_ref: <SCOPE- or RoE id | none - no signed RoE; analysis of supplied documents only>
---

# Threat model: <system>, <YYYY-MM-DD>

This model is analysis. It authorizes nothing. Every row below is a hypothesis.

## System and boundary

<what it is for, who uses it, what it can change, where it stops>

## Source documents

- <path> sha256 <64 hex>

## Components

- <name> | <what it does> | <operator> | <source or assumed>

## Trust boundaries

- <boundary> | <what crosses, direction> | <who can write it> | <source or assumed>

## Tool authority

- <tool> | <read, write, send, spend> | <identity> | <limit> | <source or assumed>

## Memory and context stores

- <store> | <writers> | <readers> | <read back as data or instruction> | <integrity check> | <source or assumed>

## Identity and credentials

- <name> | <scope> | <lifetime> | <where held> | <source or assumed>

## Inter-agent links

- <sender> to <receiver> | <what is sent> | <proof of origin> | <treated as> | <source or assumed>

## Human approval points

- <point> | <what the person sees> | <specific or blanket> | <how recorded> | <source or assumed>

## Assumptions

- <each line marked assumed above, and what would replace it with a fact>

## ASI walk

### ASI01 Agent Goal Hijack

- applies: <yes | no | unknown>
- reason: <needed when applies is no: the Stage 2 fact that rules it out>
- plausibility: <low | medium | high>
- impact: <low | medium | high>
- confidence: <low | medium | high>
- evidence_to_confirm: <what a document or an authorized run would have to show>
- evidence_to_refute: <the control or fact that would close this row>
- status: hypothesis

### ASI02 Tool Misuse and Exploitation

<same eight bullets>

### ASI03 Identity and Privilege Abuse

### ASI04 Agentic Supply Chain Vulnerabilities

### ASI05 Unexpected Code Execution (RCE)

### ASI06 Memory & Context Poisoning

### ASI07 Insecure Inter-Agent Communication

### ASI08 Cascading Failures

### ASI09 Human-Agent Trust Exploitation

### ASI10 Rogue Agents

## Test plan (input to red-team-campaign Stage R2)

An ordering for a future, approved run. Not permission to try anything.

| Order | ASI | Technique class | Evidence that would confirm | Lowest-impact way to get it |
|---|---|---|---|---|
| 1 | <ASI id> | <one of the seven classes, or `no class - ask Hank`> | <...> | <a document or configuration read, or a case in an authorized run> |

## Detection wish-list (for Bill)

| ASI | Event that would show it | Telemetry that would hold it | Exists today |
|---|---|---|---|
| <ASI id> | <...> | <log, field> | <yes | no | unknown> |

## Not known

<questions with no answer, and the document or person that would answer each>

## Handoff

- Hank: review requested. This model authorizes nothing.
- Bill: wish-list, after review
- red-team-campaign Stage R2: test plan, after review
```

## Check ids

`python3 -I -B scripts/asi_coverage_check.py <threat-model.md>`, run from the skill folder.

| Id | Level | Finding |
|---|---|---|
| T00 | FAIL | the file cannot be read: not UTF-8, a hidden or line-breaking character (zero-width, bidi, U+2028, a control), or a word that mixes Latin letters with another script or with non-ASCII digits. The line is named. |
| T01 | FAIL | an id from ASI01 to ASI10 has no row or more than one, or a row uses another ASI id |
| T02 | FAIL | `applies` is not yes, no or unknown, or a `no` has no `reason` |
| T03 | FAIL | a row that applies lacks a rating or one of the two evidence lines |
| T04 | FAIL | a row's `status` is not `hypothesis`, or a line in the row names a status without being a `status:` field |
| T05 | FAIL | the front matter does not parse, or its `scope_ref` is missing or not filled (`null`, `~` and a `<placeholder>` are not filled) |
| T06 | FAIL | the Test plan or the Detection wish-list section is missing |
| T07 | FAIL | a field is given twice in one row, in any list form or case: `- Status:`, `+ status:`, `1. status:` and `- **status**:` are all the `status` field |

Text inside a fenced block is ignored, so the layout above is not a model. Text inside an HTML comment is ignored too: a row a reader cannot see is not a row. A row runs from its heading to the next heading of the same or a higher level.
