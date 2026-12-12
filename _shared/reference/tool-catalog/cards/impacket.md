---
name: Impacket
slug: impacket
category: Active Directory
class: active-directory-enumeration-and-abuse
also_listed: none
tool_kind: library
upstream: GitHub fortra/impacket
licence: Impacket-licence
licence_class: custom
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
detection_opportunity: Remote service creation or admin-share writes followed by service start (host and SMB logs).
decision: none
framework_ids: S0357
id_source: ATT&CK software entry page S0357 (Impacket), fetched 2026-12-10 in the verify run
claims: unverified
reviewed: 2026-12-10
---
# impacket - Impacket

## 1 What it is
Python library of network protocol implementations (SMB, MSRPC and more) with example tools for remote execution and credential operations. Kind: library.

## 2 Gate view
- The gate parses this binary and applies its tier (snapshot: INTRUSIVE, classified).
- Names the gate knows: psexec.py, wmiexec.py, secretsdump.py, ntlmrelayx.py. Any other name falls through to normal permissions.
- Highest mode: default use, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- Gate proposal: GP-12 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Credential and hash material; client directory data.
- Credential dumping and relay need explicit RoE.
- Licence: Impacket-licence (custom). Supply chain: Official: Fortra GitHub and PyPI; README says research and education use.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (HUMAN_ONLY, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Remote service creation or admin-share writes followed by service start (host and SMB logs). Directory replication requests from a non-domain-controller (DC logs). NTLM authentication relayed to unexpected hosts.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2 to L3: directory collections and logs; client directory data never enters the pack.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
