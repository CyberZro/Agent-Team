---
name: Wireshark
slug: wireshark
category: Network Analysis
class: packet-capture-analysis
also_listed: none
tool_kind: gui
upstream: Wireshark project
licence: GPL-2.0
licence_class: copyleft
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: gui-or-daemon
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
gate_proposal: accepted-blind
detection_opportunity: Endpoint: packet-capture driver or capture process started on an unexpected host.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# wireshark - Wireshark

## 1 What it is
Graphical packet capture and protocol analyser for live traffic and saved capture files. Kind: gui.

## 2 Gate view
- A GUI or daemon acts outside any Bash command, so the gate never sees the action (snapshot: unclassified, gui-or-daemon).
- Highest mode: live capture, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: accepted-blind. No Bash rule can express it (GP-05).

## 3 Data and legal risk
- Capture files hold client traffic, credentials and personal data; keep in the client workspace, never upload.
- Live capture of third-party traffic is regulated interception; only on networks and links in scope.
- Licence: GPL-2.0 (copyleft). Supply chain: Official installers from the official site; dissectors are a long-standing vulnerability surface, so open untrusted captures only in an isolated environment (INFERRED).
- It processes data about real people: R13 handling applies.

## 4 Planner use
- Planner: bill. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: read a saved capture file (OFFLINE, none); live capture (HUMAN_ONLY, target-network). Stage 6.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Endpoint: packet-capture driver or capture process started on an unexpected host. Switch logs: new port mirror (SPAN) sessions. Host logs: promiscuous-mode interface changes.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L3: capture files; a digest of flows is what a bot reads.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
