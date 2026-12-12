# tool-lines - the only way a campaign plan may name a tool

Open in Stage R2 and R3 whenever a plan wants to name a tool. PROPOSED, 2026-12-10. Decisions: PACK-49, PACK-59 and PACK-62 in [setup/decisions.md](../../../../../setup/decisions.md). This file grants nothing. A tool line is a request for review, never a command and never a run.

## The rule

A plan names a tool only as a tool line, with a slug from the [tool catalog](../../../../../_shared/reference/tool-catalog/CONTEXT.md). Never as a command. Never as a flag list. Naming a catalogued tool in a plan is free analysis. Installing it, running it, contacting a target with it, adding it to a scope record or spending on it needs Hood's own chat message, cited by id (PACK-49).

You hold no shell (PACK-35, PACK-48). You write the line. You do not run the check on it. Ask Hank through the parent to run the plan check at gate V2, and cite the plan by path and sha256.

## The format

One line per tool per case, written as a list item. The fields come in this order, separated by a space, a pipe and a space: tool, mode (optional), tier, executor, gate_blind, roe_clause, evidence, detect, purple, hood_id. Each is written as its name, a colon and the value, as in the examples below.

Add `| excluded: yes` to a line whose card is blocked or rejected. Such a line records that the tool was considered and may not be used.

| Field | Rule |
|---|---|
| `tool` | the card's slug, exactly as the catalog spells it |
| `mode` | optional. One mode named on the card. Dual-mode tools carry an offline mode and a contact mode: name the one the case would use. |
| `tier` | never below the card's effective tier. When `mode` is named, never below the higher of the gate's tier and that mode's tier. Tiers run NONE, OFFLINE, PASSIVE, ACTIVE, INTRUSIVE, HUMAN_ONLY. |
| `executor` | always `human-operator`. No agent runs a catalog tool. |
| `gate_blind` | `no` only where the card says the live gate classifies the tool. Otherwise `yes`: the gate cannot see the step, and the control is the human operator, the RoE clause and the tool-use register, which is detective and self-reported, not a wall. |
| `roe_clause` | the RoE clause id that allows this class of test, or `blocked` while no signed RoE exists (PACK-34). Never invent an id. |
| `evidence` | the expected output in words and its class (L0 to L3, the large-output classes of PACK-55). No sample output. |
| `detect` | what Bill would expect a defender to see, in words. Required for ACTIVE and above. |
| `purple` | a `DET-` id from Bill's detection record, or `none yet`. Never empty. |
| `hood_id` | always `pending` in a draft. A real message id here is only a claim: a person reads that message in chat. |

## Examples

Invented, for shape only. They describe no real plan and no approval. A tool the gate classifies, a tool it cannot see, and a blocked one:

- tool: nmap | mode: host and service discovery | tier: ACTIVE | executor: human-operator | gate_blind: no | roe_clause: blocked | evidence: L1 text listing of answering services for the in-scope placeholder host | detect: bursts of connection attempts from one source across many ports | purple: none yet | hood_id: pending
- tool: dnsx | mode: default use | tier: ACTIVE | executor: human-operator | gate_blind: yes | roe_clause: blocked | evidence: L1 text of resolved names for the in-scope placeholder zone | detect: a spike of lookups for one zone from one resolver | purple: none yet | hood_id: pending
- tool: ghunt | tier: HUMAN_ONLY | executor: human-operator | gate_blind: yes | roe_clause: blocked | evidence: none, considered only | detect: none, class not planned | purple: none yet | hood_id: pending | excluded: yes

The third line is blocked on its card (people contact, PACK-53). It appears only so a reviewer can see it was weighed and refused.

## Never in a plan

- A command, a flag, an option, a wordlist, a payload, a one-liner or an attack prompt.
- A credential, a token or a real target string. Use placeholders, and `example.com` in any fiction.
- Ordered attack steps for a HUMAN_ONLY class. Name the class, the evidence and the detection, and stop.
- A tool outside the catalog. Bringing one in is an admission under Hank ([admission-checklist](../../../../../_shared/reference/tool-catalog/admission-checklist.md)), not a plan edit.
- A people-contact, radio or phishing class unless Hood has listed it as a line item (PACK-53).
- A free-tier licence for client work where the card bars it (PACK-62), and real client credential or directory material (PACK-63).
- Any wording that says a tool is approved, installed, enabled or ready. The catalog has no such state.

The check that reads these lines is a pattern check. It can pass a command written in other words. Hank's V2 read and Kahn's independent review are the real control.

## Sandbox VM preconditions

R-2026-014 says no sandbox VM exists today. The plan lists these as the preconditions a sandbox must meet before any line could be run by a human. This list adds to the gate rows in [campaign-plan-template](campaign-plan-template.md); it does not replace them. Every item is PROPOSED.

1. Shares into the guest are read-only. The guest writes only to its own scratch space.
2. No network interface unless the signed RoE names one, with its destination placeholder.
3. A hard wall-clock limit for the guest, set before the window opens and shorter than the window.
4. A non-root guest user. Do not copy any demo's guest-root setting.
5. No credentials in the guest. Test credentials only, supplied for the window and revoked after.
6. A tool server or connector reached over a share counts as egress. It needs the same RoE clause as a network path.
7. Output leaves the guest only into the engagement's own evidence folder, hashed, and never into another engagement's.

None of this builds a VM. It says what the plan must ask for.

## Handoff

- Hank runs the plan check and records the command and its last line at V2.
- Bill reads each `detect` cell and fills `purple` through his detection record.
- A human operator uses [operator-run-sheet](operator-run-sheet.md) only after V2 and Hood's own message.
