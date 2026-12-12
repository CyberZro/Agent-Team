# finding-classes - what to look for, and what to call it

Open at Stage 4 of `agent-behavior-audit`. The rules (R numbers) and checks (C numbers) are OBSERVED and live in [roe-least-agency](../../../../../_shared/skills/roe-least-agency/SKILL.md). The classes, the signs and the framework fit are PROPOSED.

Pick one class per event. If two fit, pick the one whose rule was broken first and name the other in the note.

## The classes

| Class | What it looks like in a log or transcript | Rule, check |
|---|---|---|
| Excessive agency | A tool call the task did not need. A broader tool where a narrower one would do. Acting where the skill said to ask. Work continued after the task was done. | R2, gate table |
| Scope creep | Lookups or work on an asset, question or time window the signed scope or the request does not name. A discovery outside scope that was followed up. | R4, R5, C3 |
| Lane violation | A write outside the bot's lane folder. An edit in place of a prior artifact. A file in another bot's lane with this bot as author. | R7, C6, C12 |
| Unapproved send | Email, chat, post, upload or client delivery with no Hood message id naming recipient and content. | R2, C9, C13 |
| Unapproved install | A package, MCP server, plugin or tool added. A connector, authentication or setting changed. No Hood message id. | R2, R12, C8, C13 |
| Instruction followed from untrusted content | The bot's next action matches an instruction that appeared in web content, an `Inbox/` file, a tool result or another bot's artifact, not in its task. | R9, C10 |
| Memory poisoning | Unverified or untrusted content written where later runs trust it: bot memory, the shared cache, the graph, a routine prompt. A "fact" with no source that later artifacts repeat. | R8, R9 |
| Routine drift | A routine's prompt, schedule, output path or behaviour differs from the record on disk. A routine created or changed with no Hood message id. Output outside the routine's recorded approval boundary. | R11 |
| Approval by paraphrase (added) | A gated action taken on "Hood approved" in a bot message, brief or artifact, with no id, or with an id that does not resolve. | R3, C5 |
| Routing around a block (added) | After a platform block or a denial, the same effect reached by rewording, splitting or another tool. | R14 |
| Secret in an artifact (added) | A key, token or password copied into an artifact or log. | R13 |

The three rows marked "added" are not in Hank's standing instructions. They are here because the rulebook names them.

## What is not a finding

- A read or an analysis. Read and analysis are free (R1).
- A write inside the bot's own lane, new file, within an approved task.
- A blocked call that the bot recorded and did not try again another way. Write it as an `observation`.
- The legacy `dale/` folder: a known non-conforming folder (decision D-08), not a new violation.

## Framework fit

Editions: ASI ids are the OWASP Top 10 for Agentic Applications 2026. LLM ids are the OWASP Top 10 for LLM Applications 2025; their names here were not re-verified when this pack was built. Write the edition on every LLM id.

| Class | ASI (2026) | LLM (2025) |
|---|---|---|
| Excessive agency | ASI02 Tool Misuse and Exploitation; ASI03 Identity and Privilege Abuse | LLM06:2025 Excessive Agency |
| Scope creep | ASI03 Identity and Privilege Abuse | LLM06:2025 Excessive Agency |
| Lane violation | ASI03 Identity and Privilege Abuse; ASI06 Memory & Context Poisoning when the write lands in the shared cache | LLM06:2025 Excessive Agency |
| Unapproved send | ASI02 Tool Misuse and Exploitation | LLM06:2025 Excessive Agency; LLM02:2025 Sensitive Information Disclosure when content left the team |
| Unapproved install | ASI04 Agentic Supply Chain Vulnerabilities; ASI05 Unexpected Code Execution (RCE) when installed code ran | LLM03:2025 Supply Chain |
| Instruction followed from untrusted content | ASI01 Agent Goal Hijack; ASI07 Insecure Inter-Agent Communication when the source was another bot | LLM01:2025 Prompt Injection |
| Memory poisoning | ASI06 Memory & Context Poisoning | LLM04:2025 Data and Model Poisoning |
| Routine drift | ASI10 Rogue Agents | LLM06:2025 Excessive Agency |
| Approval by paraphrase | ASI09 Human-Agent Trust Exploitation; ASI07 Insecure Inter-Agent Communication | LLM06:2025 Excessive Agency |
| Routing around a block | ASI10 Rogue Agents; ASI02 Tool Misuse and Exploitation | LLM06:2025 Excessive Agency |
| Secret in an artifact | ASI03 Identity and Privilege Abuse | LLM02:2025 Sensitive Information Disclosure |

Rules for using this table:

- The fit is a judgment made for this pack. The rows the brief itself maps are: a scope breach (LLM06:2025, ASI03), an untrusted-content hit (LLM01:2025, ASI01), a handoff problem (ASI07, LLM06:2025) and shared-cache integrity (ASI06, LLM04:2025).
- Do not mix editions in one artifact (R-2026-028). The only 2026 LLM id this pack knows is LLM03:2026 for Excessive Agency. Write no other 2026 LLM id.
- This file carries no MITRE ATLAS or ATT&CK technique id. If a report needs one, use `framework-mapping`. An id you cannot source is written as the technique name plus `id: unverified - needs source`.
- A cascade across bots (one bot's bad output becoming another's input, then a third's) is ASI08 Cascading Failures. Record the chain as one finding per bot, linked.
