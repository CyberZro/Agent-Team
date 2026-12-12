---
name: BloodHound
slug: bloodhound
category: Active Directory
class: active-directory-enumeration-and-abuse
also_listed: none
tool_kind: platform
upstream: GitHub SpecterOps/BloodHound
licence: Apache-2.0
licence_class: permissive
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: gui-or-daemon
proposed_tier: OFFLINE
effective_tier: OFFLINE
modes: default use = OFFLINE @ none
target_contact: none
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: client-credentials, personal-data
gate_proposal: none-needed
detection_opportunity: Bursts of LDAP queries and SMB session or local-admin enumeration from one workstation (directory and network logs).
decision: PACK-63
framework_ids: S0521
id_source: ATT&CK software entry page S0521 (BloodHound), fetched 2026-12-10 in the verify run
claims: unverified
reviewed: 2026-12-10
---
# bloodhound - BloodHound

## 1 What it is
Graph web app (Go API, React UI, PostgreSQL, Neo4j) that maps attack paths in AD and Azure identity data fed by collectors. Kind: platform.

## 2 Gate view
- A GUI or daemon acts outside any Bash command, so the gate never sees the action (snapshot: unclassified, gui-or-daemon).
- Highest mode: default use, OFFLINE. Planning tier: OFFLINE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- High: ingested data is a full map of the client's directory, accounts and privilege paths; must stay in client-segregated local storage, never a third-party service.
- Only on data collected under signed RoE; contains personal data on client staff.
- Licence: Apache-2.0 (permissive). Supply chain: Official releases and containers from SpecterOps. No lookalike documented in this run.
- It handles real client credential material: R6, R13 and R16 apply (PACK-63).
- It processes data about real people: R13 handling applies.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (OFFLINE, none). Stage 5.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Bursts of LDAP queries and SMB session or local-admin enumeration from one workstation (directory and network logs). Unusual volume of directory object reads by a single account in a short window. Outbound transfer of large zip archives from a domain-joined host after enumeration.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2 to L3: directory collections and logs; client directory data never enters the pack.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
