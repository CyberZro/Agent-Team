---
name: Nessus
slug: nessus
category: Scanning & Enumeration
class: vulnerability-scanner
also_listed: none
tool_kind: daemon-or-server
upstream: vendor product (Tenable)
licence: commercial
licence_class: terms
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: gui-or-daemon
proposed_tier: INTRUSIVE
effective_tier: INTRUSIVE
modes: default use = INTRUSIVE @ target-network
target_contact: target-network
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: non-commercial-licence
gate_proposal: accepted-blind
detection_opportunity: Authentication logs: many logons from one scanner address across hosts in short time.
decision: PACK-62
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# nessus - Nessus

## 1 What it is
Commercial vulnerability scanner with web interface, plugin feed, compliance audits and reports. Kind: daemon-or-server.

## 2 Gate view
- A GUI or daemon acts outside any Bash command, so the gate never sees the action (snapshot: unclassified, gui-or-daemon).
- Highest mode: default use, INTRUSIVE. Planning tier: INTRUSIVE, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: accepted-blind. No Bash rule can express it (GP-05).

## 3 Data and legal risk
- Scan results hold client vulnerability data and possibly credentials; plugin updates and licence checks contact Tenable (page says nothing on telemetry: unknown).
- Credentialed scanning needs written client authority; do not scan third-party hosting without provider consent.
- Licence: commercial (terms). Supply chain: Official downloads from Tenable only; paid licence needed. Installing it needs Hood's own words.
- The free tier bars paid client work; a paid licence is a spend decision for Hood (PACK-62).

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (INTRUSIVE, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Authentication logs: many logons from one scanner address across hosts in short time. IDS: plugin-style probes against many services. Server logs: crashes or restarts coinciding with scan windows.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2 to L3: finding lists and full reports.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
