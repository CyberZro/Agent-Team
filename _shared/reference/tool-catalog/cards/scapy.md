---
name: Scapy
slug: scapy
category: Network Analysis
class: on-path-interception-and-packet-crafting
also_listed: none
tool_kind: library
upstream: GitHub secdev/scapy
licence: GPL-2.0
licence_class: copyleft
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: interpreter-wrapped
proposed_tier: HUMAN_ONLY
effective_tier: HUMAN_ONLY
modes: build or read capture files = OFFLINE @ none; live send = HUMAN_ONLY @ target-network
target_contact: target-network
stage: 5
planner: bill, cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: GP-03
detection_opportunity: Network IDS: malformed or hand-crafted packets with unusual header combinations.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# scapy - Scapy

## 1 What it is
Python library and interactive tool to build, send, sniff and dissect network packets. Kind: library.

## 2 Gate view
- The tool runs through an interpreter, so the gate sees only the interpreter and asks a human every time (snapshot: unclassified, interpreter-wrapped).
- Highest mode: live send, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: GP-03 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Custom scripts can send client data anywhere; pcaps hold client traffic.
- Packet spoofing and injection need explicit RoE.
- Licence: GPL-2.0 (copyleft). Supply chain: PyPI package and source repo; pin version and hash before admission.

## 4 Planner use
- Planner: bill, cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: build or read capture files (OFFLINE, none); live send (HUMAN_ONLY, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Network IDS: malformed or hand-crafted packets with unusual header combinations. Host: Python process opening raw sockets with elevated privileges. Flow data: non-standard traffic patterns from a single workstation.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L3: captures and session logs.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
