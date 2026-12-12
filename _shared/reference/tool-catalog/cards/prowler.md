---
name: Prowler
slug: prowler
category: Cloud Security
class: cloud-posture-and-abuse
also_listed: none
tool_kind: cli
upstream: GitHub prowler-cloud/prowler
licence: Apache-2.0
licence_class: permissive
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: unclassified-binary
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
gate_proposal: GP-01
detection_opportunity: Cloud audit trail: high-volume read-only enumeration calls from one principal in a short window.
decision: PACK-63
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# prowler - Prowler

## 1 What it is
Open-source cloud security assessment and compliance checks across cloud providers, with reports and dashboard. Kind: cli.

## 2 Gate view
- The gate does not know this binary, so a call falls through to normal permissions (snapshot: unclassified, unclassified-binary).
- Highest mode: default use, ACTIVE. Planning tier: ACTIVE, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: GP-01 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Client cloud credentials in use; findings contain client resource data. Hosted Prowler Cloud option would upload client data to a third party (external send needing Hood's words).
- Needs account owner's written consent; do not run on accounts outside the SOW.
- Licence: Apache-2.0 (permissive). Supply chain: Official: GitHub org prowler-cloud and PyPI package (INFERRED); no documented lookalike found.
- It handles real client credential material: R6, R13 and R16 apply (PACK-63).

## 4 Planner use
- Planner: bill. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (ACTIVE, target-network). Stage 6.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Cloud audit trail: high-volume read-only enumeration calls from one principal in a short window. Audit role assumed from an unexpected source or time. Calls to many services that the principal never used before.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2 to L3: tenant findings, often a structured format.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
