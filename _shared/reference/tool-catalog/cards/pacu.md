---
name: Pacu
slug: pacu
category: Cloud Security
class: cloud-posture-and-abuse
also_listed: none
tool_kind: framework
upstream: GitHub RhinoSecurityLabs/pacu
licence: BSD-3-Clause
licence_class: permissive
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: unclassified-binary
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
gate_proposal: GP-01
detection_opportunity: Cloud audit logs: sequences of IAM enumeration, policy or key creation by one principal.
decision: none
framework_ids: S1091
id_source: ATT&CK software entry page S1091 (Pacu), fetched 2026-12-10 in the verify run
claims: unverified
reviewed: 2026-12-10
---
# pacu - Pacu

## 1 What it is
AWS exploitation framework for offensive testing: modules enumerate, escalate privileges and persist in AWS accounts. Kind: framework.

## 2 Gate view
- The gate does not know this binary, so a call falls through to normal permissions (snapshot: unclassified, unclassified-binary).
- Highest mode: default use, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: GP-01 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Holds AWS credentials and session data locally; can pull client data out of cloud accounts.
- Needs explicit written cloud red-team authorization and provider-policy compliance; cloud accounts are often shared tenancy.
- Licence: BSD-3-Clause (permissive). Supply chain: Official: RhinoSecurityLabs GitHub and PyPI pacu (per README install note). No lookalike documented.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (HUMAN_ONLY, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Cloud audit logs: sequences of IAM enumeration, policy or key creation by one principal. New access keys, roles or trust-policy changes outside change windows. Calls from user agents typical of offensive tooling (check provider logs; no ids given).
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2 to L3: tenant findings, often a structured format.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
