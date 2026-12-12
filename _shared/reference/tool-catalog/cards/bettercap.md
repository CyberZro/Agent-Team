---
name: Bettercap
slug: bettercap
category: Network Analysis
class: on-path-interception-and-packet-crafting
also_listed: Wireless Security
tool_kind: framework
upstream: GitHub bettercap/bettercap
licence: GPL-3.0
licence_class: copyleft
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: INTRUSIVE
gate_visibility: classified
proposed_tier: HUMAN_ONLY
effective_tier: HUMAN_ONLY
modes: default use = HUMAN_ONLY @ target-network
target_contact: target-network
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: GP-12
detection_opportunity: ARP or NDP replies claiming gateway addresses (switch and network sensors).
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# bettercap - Bettercap

## 1 What it is
Framework for reconnaissance and man-in-the-middle attacks on Wi-Fi, Bluetooth LE, HID, CAN-bus and IP networks. Kind: framework.

## 2 Gate view
- The gate parses this binary and applies its tier (snapshot: INTRUSIVE, classified).
- Names the gate knows: bettercap. Any other name falls through to normal permissions.
- Highest mode: default use, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- Gate proposal: GP-12 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Intercepted traffic and credentials of real users.
- Interception of third-party traffic is regulated; needs explicit RoE.
- Licence: GPL-3.0 (copyleft). Supply chain: Official: bettercap GitHub. Lookalikes unverified.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (HUMAN_ONLY, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): ARP or NDP replies claiming gateway addresses (switch and network sensors). Duplicate MAC-to-IP mappings and sudden gateway MAC changes. Certificate warnings and DNS answers that differ from the resolver's.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L3: captures and session logs.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
