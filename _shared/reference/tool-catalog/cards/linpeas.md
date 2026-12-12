---
name: LinPEAS
slug: linpeas
category: Privilege Escalation
class: host-privilege-enumeration
also_listed: none
tool_kind: cli
upstream: GitHub peass-ng/PEASS-ng
licence: GPL-2.0-or-later
licence_class: copyleft
maintenance: active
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
detection_opportunity: EDR: burst of reads of many config, history and key files by one process.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# linpeas - LinPEAS

## 1 What it is
Shell script that enumerates Linux hosts for local privilege escalation paths and prints findings. Kind: cli.

## 2 Gate view
- It runs on a target host, never through this workspace's Bash, so the gate never sees it (snapshot: unclassified, host-local).
- Highest mode: default use, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: accepted-blind. No Bash rule can express it (GP-05).

## 3 Data and legal risk
- Output lists credentials, keys, config secrets; treat as client secret.
- Only on hosts named in RoE. Defensive use on own audited hosts is a separate approved case.
- Licence: GPL-2.0-or-later (copyleft). Supply chain: Official repo peass-ng (successor to carlospolop). Fetching scripts at run time is a risk; pin by hash.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (HUMAN_ONLY, target-host). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): EDR: burst of reads of many config, history and key files by one process. Shell auditing: long-running script touching many system directories. Download of enumeration script to a server.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2: long host reports with colour codes.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
