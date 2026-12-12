---
name: ScoutSuite
slug: scoutsuite
category: Cloud Security
class: cloud-posture-and-abuse
also_listed: none
tool_kind: cli
upstream: GitHub nccgroup/ScoutSuite
licence: GPL-2.0
licence_class: copyleft
maintenance: dormant
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: interpreter-wrapped
proposed_tier: ACTIVE
effective_tier: ACTIVE
modes: default use = ACTIVE @ target-network
target_contact: target-network
stage: 6
planner: bill
executor: human-operator
agent_exec: none
state: catalogued
bars: client-credentials
gate_proposal: GP-03
detection_opportunity: Cloud audit logs showing a burst of read/list/describe API calls from one principal across many services.
decision: PACK-63
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# scoutsuite - ScoutSuite

## 1 What it is
Multi-cloud security posture auditing from read-only cloud API credentials, producing a local report. Kind: cli. Dormant upstream: no recent release or commit was read.

## 2 Gate view
- The tool runs through an interpreter, so the gate sees only the interpreter and asks a human every time (snapshot: unclassified, interpreter-wrapped).
- Highest mode: default use, ACTIVE. Planning tier: ACTIVE, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: GP-03 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Needs client cloud credentials; output lists client resource inventory and misconfigurations (client data). Keep local, no third-party upload.
- Cloud account audit needs the account owner's written consent; provider terms may also apply.
- Licence: GPL-2.0 (copyleft). Supply chain: Official source is the nccgroup GitHub repo and PyPI (INFERRED); no documented malicious lookalike found.
- It handles real client credential material: R6, R13 and R16 apply (PACK-63).

## 4 Planner use
- Planner: bill. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (ACTIVE, target-network). Stage 6.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Cloud audit logs showing a burst of read/list/describe API calls from one principal across many services. Use of a dedicated audit role from an unusual source address or outside the engagement window. Credential use from a workstation that does not normally call cloud APIs.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2 to L3: tenant findings, often a structured format.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
