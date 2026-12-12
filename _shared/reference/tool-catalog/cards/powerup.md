---
name: PowerUp
slug: powerup
category: Privilege Escalation
class: host-privilege-enumeration
also_listed: none
tool_kind: library
upstream: GitHub PowerShellMafia/PowerSploit
licence: BSD-3-Clause
licence_class: permissive
maintenance: archived
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: host-local
proposed_tier: HUMAN_ONLY
effective_tier: HUMAN_ONLY
modes: default use = HUMAN_ONLY @ target-host
target_contact: target-host
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: accepted-blind
detection_opportunity: PowerShell script block logging: known function names.
decision: none
framework_ids: S0194
id_source: ATT&CK software entry page S0194 (PowerSploit; PowerUp is one of its modules), fetched 2026-12-10 in the verify run
claims: unverified
reviewed: 2026-12-10
---
# powerup - PowerUp

## 1 What it is
PowerShell module checking Windows hosts for common privilege escalation misconfigurations, with some abuse functions. Kind: library. Archived upstream: treat as unsupported.

## 2 Gate view
- It runs on a target host, never through this workspace's Bash, so the gate never sees it (snapshot: unclassified, host-local).
- Highest mode: default use, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: accepted-blind. No Bash rule can express it (GP-05).

## 3 Data and legal risk
- Reveals service paths, credentials in config.
- Abuse functions modify host; RoE must allow. Archived code: reviewing before use is mandatory.
- Licence: BSD-3-Clause (permissive). Supply chain: Archived upstream; many forks and copies exist, so verify source hash. No sourced lookalike found.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (HUMAN_ONLY, target-host). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): PowerShell script block logging: known function names. EDR: service binary path and permission enumeration. Event logs for service config changes by non-admin users.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2: long host reports with colour codes.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
