---
name: Aircrack-ng
slug: aircrack-ng
category: Wireless Security
class: wireless
also_listed: none
tool_kind: cli
upstream: GitHub aircrack-ng/aircrack-ng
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
detection_opportunity: Bursts of deauthentication or disassociation frames (wireless IDS).
decision: PACK-53
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# aircrack-ng - Aircrack-ng

## 1 What it is
Wi-Fi security suite: monitor mode, capture, replay and offline key cracking of captured handshakes. Kind: cli.

## 2 Gate view
- It acts over radio, which no Bash parser can see (snapshot: unclassified, radio).
- Highest mode: default use, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: accepted-blind. No Bash rule can express it (GP-05).

## 3 Data and legal risk
- Captured third-party traffic and handshakes; possible personal data of bystanders.
- Wireless interception and deauthentication are regulated; only on client-owned networks and spectrum within RoE.
- Licence: GPL-2.0 (copyleft). Supply chain: Official: aircrack-ng GitHub and project site (not fetched); distro packages. Lookalikes unverified.

## 4 Planner use
- No agent plans this tool until Hood decides PACK-53.
- Modes: default use (HUMAN_ONLY, radio). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Bursts of deauthentication or disassociation frames (wireless IDS). Unknown devices in monitor mode or rogue probe activity near the site. Repeated authentication attempts to one access point.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L3: radio captures.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
