---
name: RustScan
slug: rustscan
category: Scanning & Enumeration
class: active-host-and-service-discovery
also_listed: none
tool_kind: cli
upstream: GitHub RustScan/RustScan
licence: GPL-3.0
licence_class: copyleft
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: ACTIVE
gate_visibility: classified
proposed_tier: INTRUSIVE
effective_tier: INTRUSIVE
modes: port discovery = ACTIVE @ target-network; chained scripts = INTRUSIVE @ target-network
target_contact: target-network
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: GP-12
detection_opportunity: Firewall: rapid connection attempts across many ports from one source.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# rustscan - RustScan

## 1 What it is
Fast port scanner that finds open ports then hands them to Nmap automatically. Kind: cli.

## 2 Gate view
- The gate parses this binary and applies its tier (snapshot: ACTIVE, classified).
- Names the gate knows: rustscan. Any other name falls through to normal permissions.
- Highest mode: chained scripts, INTRUSIVE. Planning tier: INTRUSIVE, never below the gate.
- Gate proposal: GP-12 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Client network results; keep local.
- Same scope and RoE needs as any active scan.
- Licence: GPL-3.0 (copyleft). Supply chain: Official repo and project releases; lookalike packages not verified.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: port discovery (ACTIVE, target-network); chained scripts (INTRUSIVE, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Firewall: rapid connection attempts across many ports from one source. IDS: follow-on Nmap-style service probes on the same ports. Flow data: short-lived connections to a wide port set.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: host, port and service lists; some tools write a structured format a digest can read.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
