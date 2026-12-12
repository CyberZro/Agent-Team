---
name: Wifite
slug: wifite
category: Wireless Security
class: wireless
also_listed: none
tool_kind: cli
upstream: GitHub derv82/wifite2 (its README points to maintained forks)
licence: GPL-2.0
licence_class: copyleft
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: radio
proposed_tier: HUMAN_ONLY
effective_tier: HUMAN_ONLY
modes: default use = HUMAN_ONLY @ radio
target_contact: radio
stage: 5
planner: none
executor: human-operator
agent_exec: none
state: blocked
bars: none
gate_proposal: accepted-blind
detection_opportunity: Deauthentication floods and repeated handshake attempts (wireless IDS).
decision: PACK-53
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# wifite - Wifite

## 1 What it is
Automates Wi-Fi password recovery by driving existing tools through WPS, WPA handshake, PMKID and WEP attacks. Kind: cli.

## 2 Gate view
- It acts over radio, which no Bash parser can see (snapshot: unclassified, radio).
- Highest mode: default use, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: accepted-blind. No Bash rule can express it (GP-05).

## 3 Data and legal risk
- Captured handshakes and recovered keys.
- Attacking networks you do not own is illegal in most places; strict RoE.
- Licence: GPL-2.0 (copyleft). Supply chain: Several forks exist (derv82, kimocoder, wifit3 per README); pick one and pin it.

## 4 Planner use
- No agent plans this tool until Hood decides PACK-53.
- Modes: default use (HUMAN_ONLY, radio). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Deauthentication floods and repeated handshake attempts (wireless IDS). Repeated WPS PIN attempts at an access point (AP logs). Probe or association attempts from unknown clients.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L3: radio captures.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
