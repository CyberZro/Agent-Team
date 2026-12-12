---
name: Ettercap
slug: ettercap
category: Network Analysis
class: on-path-interception-and-packet-crafting
also_listed: none
tool_kind: cli
upstream: GitHub Ettercap/ettercap
licence: GPL-2.0
licence_class: copyleft
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: unclassified-binary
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
gate_proposal: GP-01
detection_opportunity: Switch and ARP monitoring: gratuitous ARP replies changing the MAC of a gateway.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# ettercap - Ettercap

## 1 What it is
Man-in-the-middle suite for local networks: traffic interception, filtering, and passive host mapping. Kind: cli.

## 2 Gate view
- The gate does not know this binary, so a call falls through to normal permissions (snapshot: unclassified, unclassified-binary).
- Highest mode: default use, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: GP-01 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Captures credentials and sessions of real users; client and employee personal data.
- Interception of live traffic of real people; unlawful without explicit written authority and scoped hosts.
- Licence: GPL-2.0 (copyleft). Supply chain: Official repo and distro packages; lookalikes not verified.
- The verify run searched the whole ATT&CK software index and found no entry for this tool.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (HUMAN_ONLY, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Switch and ARP monitoring: gratuitous ARP replies changing the MAC of a gateway. Network IDS: duplicate IP-to-MAC mappings and ARP storms. Endpoint: unexpected certificate warnings or traffic routed through a non-gateway host.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L3: captures and session logs.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
