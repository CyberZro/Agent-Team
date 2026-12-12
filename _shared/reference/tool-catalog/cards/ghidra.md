---
name: Ghidra
slug: ghidra
category: Reverse Engineering
class: reverse-engineering
also_listed: none
tool_kind: gui
upstream: GitHub NationalSecurityAgency/ghidra
licence: Apache-2.0
licence_class: permissive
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
bars: none
gate_proposal: none-needed
detection_opportunity: Not applicable to a target; for the company: unexpected Ghidra scripts or extensions installed.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# ghidra - Ghidra

## 1 What it is
NSA software reverse engineering framework: disassembly, decompilation, graphing, scripting in Java and Python. Kind: gui.

## 2 Gate view
- A GUI or daemon acts outside any Bash command, so the gate never sees the action (snapshot: unclassified, gui-or-daemon).
- Highest mode: default use, OFFLINE. Planning tier: OFFLINE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- Client binaries stay local; project files contain client IP.
- Check licence terms of the target software (reverse engineering clauses) and client authorization.
- Licence: Apache-2.0 (permissive). Supply chain: Official: NSA GitHub releases; verify hashes. Third-party plugins are unreviewed code.

## 4 Planner use
- Planner: bill. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (OFFLINE, none). Stage 6.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Not applicable to a target; for the company: unexpected Ghidra scripts or extensions installed. Analysis VM egress should be none; alert on outbound traffic from it.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2 to L3: analysis databases and notes about a supplied file.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
