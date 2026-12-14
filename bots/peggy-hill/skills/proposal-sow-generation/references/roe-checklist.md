# roe-checklist - what the RoE draft must settle before any work

Open at Stage P3 of the skill, and again at Stage P5, step 2. [PROPOSED, 2026-12-14] No live RoE checklist was read. The live SOW template and the signed scope and RoE record win where they differ.

This checklist authorizes nothing. It lists what section 4 of the [SOW skeleton](sow-skeleton.md) must answer, so that the scope and RoE record Hank writes from Hood's chat message has an answer for each item. Each answer is a register row (its fact id) or `unknown - ask Hood`. Never fill one from memory, from another engagement or from a guess.

## The items

| # | Item | What the draft says | Fill from | When it is unknown |
|---|---|---|---|---|
| 1 | Testing windows | Dates and hours with the time zone. Periods when no testing happens (a release freeze, a peak trading day). What happens when a window closes mid-test: the test stops and waits for the next window. | Register rows of category `date` or `constraint` | `unknown - ask Hood`. No test is planned without a window. |
| 2 | Environments and exclusions | The environment tested (sandbox, staging), which accounts are test accounts, and what is never touched: production data, real customer accounts, services the client does not own. | Register rows of category `environment` or `constraint` | `unknown - ask Hood`. Until answered, the draft assumes sandbox and test accounts only. |
| 3 | Emergency stop contact and stop rule | The client role and the CyberZro role who can call a stop at any time, and how each is reached (a register row, never an address typed into the SOW). The rule: either side may stop; on a stop, every test ends at once; only Hood, in his own message, restarts. | Register rows of category `contact` | `unknown - ask Hood`. The record cannot be signed without it. |
| 4 | Critical-finding notification | What counts as critical for this engagement, which client role is told, and how soon after the finding passes its gate. Whether Hood allows an early warning on a tester-reported finding. Every notice is a draft written by [client-correspondence](../../client-correspondence/SKILL.md) and goes out only on Hood's decision. | Register rows, or Hood's message by id | `unknown - ask Hood`. Until answered, a critical finding goes to Hood through the parent and waits. |
| 5 | Data handling | What may be collected, and what must not be (real customer personal data; a secret beyond the proof that access was possible). Where it is kept, how it is marked, how long it is kept and how it is disposed of. What happens when a secret or personal data is seen by accident: record where it was and a redacted marker, never the value, and tell Hank. | Register rows of category `constraint`; retention and disposal: `TBD - Hood to supply` (R-2026-023) | `unknown - ask Hood` for each part not answered. |
| 6 | Out-of-scope handling | What happens when a system, account, model, tool or piece of data outside section 2 turns up: stop touching it, record that it was seen and where, tell Hank. Hood decides whether to ask the client to widen the scope. Nothing outside section 2 is tested because it is connected to something inside. | This rule as written, plus a register row for any exception the client asks for | The rule stands as written. |

## Rules

- Every item has an answer or `unknown - ask Hood`. An empty item fails Stage P5.
- An answer never widens section 2. A window, an environment or a stop rule covers only what section 2 names.
- No item names a tool, a command, a payload or an attack string.
- At Stage P5, step 2, read section 4 of the draft against this list: one answer per item, each with its fact id.
- Every `unknown - ask Hood` here is also an open question in section 10 of the SOW.
