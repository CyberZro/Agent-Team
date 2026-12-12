---
name: Binary Ninja
slug: binary-ninja
category: Reverse Engineering
class: reverse-engineering
also_listed: none
tool_kind: gui
upstream: vendor product (Vector 35)
licence: commercial
licence_class: terms
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: gui-or-daemon
proposed_tier: OFFLINE
effective_tier: OFFLINE
modes: default use = OFFLINE @ none
target_contact: none
stage: 6
planner: bill
executor: human-operator
agent_exec: none
state: catalogued
bars: non-commercial-licence
gate_proposal: none-needed
detection_opportunity: Licence server or Sidekick egress from analysis machines.
decision: PACK-62
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# binary-ninja - Binary Ninja

## 1 What it is
Commercial reverse engineering platform with scripting API; free edition for evaluation only; separate Sidekick AI service. Kind: gui.

## 2 Gate view
- A GUI or daemon acts outside any Bash command, so the gate never sees the action (snapshot: unclassified, gui-or-daemon).
- Highest mode: default use, OFFLINE. Planning tier: OFFLINE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- Sidekick or cloud features could upload client binaries; page does not say. UNVERIFIED, treat as upload until docs read.
- Use only the correct paid edition for commercial work.
- Licence: commercial (terms). Supply chain: the vendor's own site only; avoid cracked builds (UNVERIFIED, no source read).
- The free tier bars paid client work; a paid licence is a spend decision for Hood (PACK-62).

## 4 Planner use
- Planner: bill. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (OFFLINE, none). Stage 6.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Licence server or Sidekick egress from analysis machines. Unlicensed or non-commercial editions on company hosts.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2 to L3: analysis databases and notes about a supplied file.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
