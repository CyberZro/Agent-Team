---
name: x64dbg
slug: x64dbg
category: Reverse Engineering
class: reverse-engineering
also_listed: none
tool_kind: gui
upstream: GitHub x64dbg/x64dbg
licence: GPL-3.0
licence_class: copyleft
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
detection_opportunity: Analysis VM: debugger process attached to unfamiliar executables.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# x64dbg - x64dbg

## 1 What it is
Open-source user-mode debugger for Windows, aimed at reverse engineering and malware analysis (32 and 64 bit). Kind: gui.

## 2 Gate view
- A GUI or daemon acts outside any Bash command, so the gate never sees the action (snapshot: unclassified, gui-or-daemon).
- Highest mode: default use, OFFLINE. Planning tier: OFFLINE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- Running malware samples risks host compromise; client samples stay local.
- Authorized samples only.
- Licence: GPL-3.0 (copyleft). Supply chain: Official: x64dbg GitHub releases and project site; verify hashes. Plugins are unreviewed code.

## 4 Planner use
- Planner: bill. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (OFFLINE, none). Stage 6.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Analysis VM: debugger process attached to unfamiliar executables. Unexpected network egress from the analysis VM. Debugger plugins loaded from unusual paths.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2 to L3: analysis databases and notes about a supplied file.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
