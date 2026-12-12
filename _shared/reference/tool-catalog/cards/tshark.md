---
name: TShark
slug: tshark
category: Network Analysis
class: packet-capture-analysis
also_listed: none
tool_kind: cli
upstream: Wireshark project (TShark ships with Wireshark)
licence: GPL-2.0
licence_class: copyleft
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: unclassified-binary
proposed_tier: HUMAN_ONLY
effective_tier: HUMAN_ONLY
modes: read a saved capture file = OFFLINE @ none; live capture = HUMAN_ONLY @ target-network
target_contact: target-network
stage: 6
planner: bill
executor: human-operator
agent_exec: none
state: catalogued
bars: personal-data
gate_proposal: GP-13
detection_opportunity: Endpoint: tshark process run on servers or user hosts outside admin change windows.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# tshark - TShark

## 1 What it is
Command-line version of Wireshark for capturing and dissecting traffic and reading capture files. Kind: cli.

## 2 Gate view
- The gate does not know this binary, so a call falls through to normal permissions (snapshot: unclassified, unclassified-binary).
- Highest mode: live capture, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: GP-13 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Output may extract credentials and personal data from captures; keep local.
- Same as Wireshark for live capture.
- Licence: GPL-2.0 (copyleft). Supply chain: Official Wireshark packages; install together with Wireshark.
- It processes data about real people: R13 handling applies.

## 4 Planner use
- Planner: bill. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: read a saved capture file (OFFLINE, none); live capture (HUMAN_ONLY, target-network). Stage 6.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Endpoint: tshark process run on servers or user hosts outside admin change windows. Host: capture interface set to promiscuous mode. File activity: large capture files written to temporary folders.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L3: capture files; a digest of flows is what a bot reads.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
