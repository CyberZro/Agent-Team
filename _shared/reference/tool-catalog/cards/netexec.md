---
name: NetExec
slug: netexec
category: Active Directory
class: active-directory-enumeration-and-abuse
also_listed: none
tool_kind: cli
upstream: GitHub Pennyw0rth/NetExec
licence: BSD-2-Clause
licence_class: permissive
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
detection_opportunity: Many authentication attempts across many hosts from one source (authentication logs).
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# netexec - NetExec

## 1 What it is
Network execution tool for enumerating and testing Windows and AD services (SMB, LDAP, WinRM and others) using supplied credentials. Kind: cli.

## 2 Gate view
- The gate parses this binary and applies its tier (snapshot: INTRUSIVE, classified).
- Names the gate knows: nxc, netexec. Any other name falls through to normal permissions.
- Highest mode: default use, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- Gate proposal: GP-12 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Handles credentials and hashes; output holds client account data.
- Authenticating and executing on hosts needs explicit RoE; account lockout risk.
- Licence: BSD-2-Clause (permissive). Supply chain: Official: GitHub repo and PyPI-style install from it. Predecessor name CrackMapExec is retired; lookalike packages unverified.
- The verify run found no ATT&CK software entry for NetExec; an entry exists for its predecessor, and that entry does not name NetExec. Do not map one to the other.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (HUMAN_ONLY, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Many authentication attempts across many hosts from one source (authentication logs). Remote service or scheduled-task creation shortly after network logons. SMB enumeration of shares and sessions from a non-admin host.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2 to L3: directory collections and logs; client directory data never enters the pack.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
