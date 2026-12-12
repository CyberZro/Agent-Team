---
name: SNMPwalk (Net-SNMP)
slug: snmpwalk
category: Scanning & Enumeration
class: active-host-and-service-discovery
also_listed: none
tool_kind: cli
upstream: Net-SNMP project
licence: BSD-style-mix
licence_class: permissive
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: ACTIVE
gate_visibility: classified
proposed_tier: ACTIVE
effective_tier: ACTIVE
modes: default use = ACTIVE @ target-host
target_contact: target-host
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: none-needed
detection_opportunity: Device logs: SNMP authentication failures or requests from unexpected source addresses.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# snmpwalk - SNMPwalk (Net-SNMP)

## 1 What it is
Queries SNMP agents on network devices and walks their management data trees. Kind: cli.

## 2 Gate view
- The gate parses this binary and applies its tier (snapshot: ACTIVE, classified).
- Names the gate knows: snmpwalk. Any other name falls through to normal permissions.
- Highest mode: default use, ACTIVE. Planning tier: ACTIVE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- Device configuration, interface and routing data; client network data.
- Community-string guessing or use of strings not given in scope is unauthorised access.
- Licence: BSD-style-mix (permissive). Supply chain: Packaged by all major distributions (INFERRED); ship from the distro or official source.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (ACTIVE, target-host). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Device logs: SNMP authentication failures or requests from unexpected source addresses. Network flow: UDP 161 requests from a non-management host. Management systems: full tree walks that normal monitoring does not perform.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: host, port and service lists; some tools write a structured format a digest can read.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
