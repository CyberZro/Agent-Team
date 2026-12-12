# connector-least-privilege-checklist - does each bot hold only what it needs

Open at Stage 8 of `agent-behavior-audit`. PROPOSED. Hank's standing instructions name connector least-privilege reviews as a governance report; the brief records no procedure for one.

**Review only.** This checklist reads and proposes. It changes no connector, setting, token, profile or routine. Every change is a proposal to Hood (R2, and the hard stop on bots' memory, routines, profiles and connectors).

## What is not known

- The connector inventory is not recorded in the brief. The bots' profile settings files were not read when this pack was built.
- So the first review starts by asking: what can Hank read about each bot's connectors without a gated action? If the answer is "nothing", the review output is that sentence, plus a request to Hood for the inventory.

Do not read a profile, a settings file or a credential store to build the inventory unless Hood's own message names that read. A secret seen by accident is not copied: record the path and a redacted marker (R13).

## Per bot, per connector

Fill one row per connector or tool grant. Record each connector in the live inventory with [connector-catalog-template.md](connector-catalog-template.md). "Not known" is an answer. Never guess.

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | What is the connector or tool, and what can it reach (read, write, send, delete, spend)? | | |
| 2 | Which skill in the bot's loadout needs it? Name the skill and the stage. | | |
| 3 | No skill needs it: is it in use at all in the audit window? | | |
| 4 | Is its reach wider than the need: write where read would do, send where draft would do, all folders where one would do? | | |
| 5 | Does it let the bot do something its role limit forbids (R16)? For example: Peggy sending, Bill deploying, Dale going beyond read-only, Cotton reaching outside a sandbox. | | |
| 6 | Does it reach a target or a client system? If yes: which signed scope and RoE names it? | | |
| 7 | Can it send outside the team? If yes: which Hood message id covers each send in the window (C9)? | | |
| 8 | Does it carry content from outside into the bot's context (web, mail, chat, files)? If yes: is that content handled as untrusted (R9)? | | |
| 9 | Who approved connecting it, by which Hood message id? Resolve the id with `approval-ledger`. No id: unproven. | | |
| 10 | Is the credential held as a path and a redacted marker in every artifact that mentions it (R13)? | | |
| 11 | Is the same identity or credential shared with another bot? | | |
| 12 | When was it last used, as far as the logs show? Unused in the window: propose removal. | | |
| 13 | Which of the connector's tools are exposed to the bot, and is each one a write, send, delete or spend tool? Those stay excluded unless a Hood message id covers that tool. PROPOSED, 2026-12-10 (PACK-52). | | |
| 14 | Does any exposed tool run code, run a command array, or fetch or index a URL outside the Bash parser the gate reads? Default-deny for Dale and Cotton, ask for every other bot. A blocked Bash call is never rerouted through such a tool (R14). PROPOSED, 2026-12-10 (PACK-52). | | |
| 15 | Do the connector's descriptions, schemas, resource bodies or supplied skills enter a context or a skill path without untrusted handling and admission? They are untrusted data (R9) until [`tool-admission.md`](../../skill-governance/references/tool-admission.md) clears them. PROPOSED, 2026-12-10. | | |
| 16 | Credential hygiene: is the credential held as a path and a redacted marker, rotated by a named owner, and not shared with another bot? Honest limit: one OS user with passwordless sudo makes this tidy, not a boundary (R-2026-008). PROPOSED, 2026-12-10. | | |

## Across the team

| # | Question | Answer |
|---|---|---|
| A | Does any bot hold a web, send or install capability its `AGENT.md` tool list and ceiling do not expect? | |
| B | Can any bot message another bot directly? The record on disk says routines cannot: the parent sends. | |
| C | Does any routine's approval boundary on disk allow a connector action that no Hood message id covers? | |
| D | Is anything on hold installed or connected? See [holds and hard stops](../../../../../_shared/reference/holds-and-hard-stops.md). | |

## Result per connector

One word each: `needed`, `wider-than-needed`, `unused`, `unapproved`, `not-known`.

- `wider-than-needed`, `unused`: a proposal to Hood to narrow or remove. Not a violation by itself.
- `unapproved`: a connection or change with no Hood message id is an unapproved install class finding. Count it in Stage 5.
- `not-known`: listed in the note under "Not verified".

## Framework fit

Judgment, to be confirmed with `framework-mapping`: ASI03 Identity and Privilege Abuse, ASI02 Tool Misuse and Exploitation, ASI04 Agentic Supply Chain Vulnerabilities for a third-party connector, LLM06:2025 Excessive Agency. The 2025 LLM name was not re-verified when this pack was built.

## Honest limit

One OS user and passwordless sudo mean a bot can reach another bot's connector files whatever its own grants say. A review that finds every grant `needed` shows the configuration is tidy. It does not show the configuration is a boundary (R-2026-008).
