---
name: Nmap
slug: nmap
category: Scanning & Enumeration
class: active-host-and-service-discovery
also_listed: none
tool_kind: cli
upstream: Nmap project; GitHub nmap/nmap
licence: NPSL-0.95
licence_class: custom
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: ACTIVE
gate_visibility: classified
proposed_tier: INTRUSIVE
effective_tier: INTRUSIVE
modes: host and service discovery = ACTIVE @ target-network; scripting engine brute or exploit categories = INTRUSIVE @ target-network
target_contact: target-network
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: GP-12
detection_opportunity: Network IDS: bursts of connection attempts across many ports from one source.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# nmap - Nmap

## 1 What it is
Network host discovery, port scanning, service and OS detection, with a scripting engine. Kind: cli.

## 2 Gate view
- The gate parses this binary and applies its tier (snapshot: ACTIVE, classified).
- Names the gate knows: nmap. Any other name falls through to normal permissions.
- Highest mode: scripting engine brute or exploit categories, INTRUSIVE. Planning tier: INTRUSIVE, never below the gate.
- Gate proposal: GP-12 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Results are client network data; keep local. No upload by default (INFERRED).
- Scanning outside signed scope is unauthorised access in many jurisdictions; needs RoE and scope sign-off.
- Licence: NPSL-0.95 (custom). Supply chain: Official source and signed releases from the official site (INFERRED); no documented lookalikes verified.
- The verify run searched the whole ATT&CK software index and found no entry for this tool.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: host and service discovery (ACTIVE, target-network); scripting engine brute or exploit categories (INTRUSIVE, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Network IDS: bursts of connection attempts across many ports from one source. Firewall logs: many denied or half-open connections to sequential ports. Host logs: banner-grab style connections to many services in a short window.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: host, port and service lists; some tools write a structured format a digest can read.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
