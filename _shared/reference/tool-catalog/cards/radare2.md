---
name: Radare2
slug: radare2
category: Reverse Engineering
class: reverse-engineering
also_listed: none
tool_kind: cli
upstream: GitHub radareorg/radare2
licence: LGPL-3.0
licence_class: copyleft
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: unclassified-binary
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
detection_opportunity: Analysis VM: r2pm network fetches.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# radare2 - Radare2

## 1 What it is
UNIX-like reverse engineering framework and command-line toolset for analysis, emulation, debugging and disassembly. Kind: cli.

## 2 Gate view
- The gate does not know this binary, so a call falls through to normal permissions (snapshot: unclassified, unclassified-binary).
- Highest mode: default use, OFFLINE. Planning tier: OFFLINE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- Local; r2pm package fetch contacts third parties.
- Authorized samples only.
- Licence: LGPL-3.0 (copyleft). Supply chain: Official: radareorg GitHub; package manager r2pm fetches community plugins (unreviewed code).

## 4 Planner use
- Planner: bill. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (OFFLINE, none). Stage 6.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Analysis VM: r2pm network fetches. Debug-mode launches against untrusted samples outside an isolated VM.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2 to L3: analysis databases and notes about a supplied file.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
