---
name: Masscan
slug: masscan
category: Scanning & Enumeration
class: active-host-and-service-discovery
also_listed: none
tool_kind: cli
upstream: GitHub robertdavidgraham/masscan
licence: AGPL-3.0
licence_class: copyleft
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: ACTIVE
gate_visibility: classified
proposed_tier: ACTIVE
effective_tier: ACTIVE
modes: default use = ACTIVE @ target-network
target_contact: target-network
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: none-needed
detection_opportunity: Perimeter flow data: very high SYN rate from a single source to many hosts.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# masscan - Masscan

## 1 What it is
Very fast asynchronous TCP port scanner able to sweep large address ranges. Kind: cli.

## 2 Gate view
- The gate parses this binary and applies its tier (snapshot: ACTIVE, classified).
- Names the gate knows: masscan. Any other name falls through to normal permissions.
- Highest mode: default use, ACTIVE. Planning tier: ACTIVE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- Client address ranges and results are client data; keep local.
- Internet-scale scanning draws abuse complaints; only against in-scope ranges with agreed rate.
- Licence: AGPL-3.0 (copyleft). Supply chain: Distributed as source from the GitHub repo; AGPL network-use clause matters only if offered as a service (INFERRED).

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (ACTIVE, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Perimeter flow data: very high SYN rate from a single source to many hosts. IDS: scan signatures on sequential address sweeps. Firewall: spike in dropped inbound connections across a whole range.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: host, port and service lists; some tools write a structured format a digest can read.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
