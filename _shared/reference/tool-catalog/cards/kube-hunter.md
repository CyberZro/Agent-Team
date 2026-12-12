---
name: kube-hunter
slug: kube-hunter
category: Cloud Security
class: container-and-iac-assessment
also_listed: Containers & DevSecOps
tool_kind: cli
upstream: GitHub aquasecurity/kube-hunter
licence: Apache-2.0
licence_class: permissive
maintenance: dormant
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
detection_opportunity: Kubernetes API server audit log: unauthenticated or anonymous probing of many endpoints.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# kube-hunter - kube-hunter

## 1 What it is
Hunts for weaknesses in Kubernetes clusters; passive by default, an active mode exploits findings and can change cluster state. Kind: cli. Dormant upstream: no recent release or commit was read.

## 2 Gate view
- The gate does not know this binary, so a call falls through to normal permissions (snapshot: unclassified, unclassified-binary).
- Highest mode: default use, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: GP-01 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Findings reveal cluster layout and weaknesses; active mode may touch workloads.
- README warns not to run against clusters you do not own; needs written authorization.
- Licence: Apache-2.0 (permissive). Supply chain: Official: aquasecurity GitHub and PyPI kube-hunter (README install note). Unmaintained, so no security fixes expected.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (HUMAN_ONLY, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Kubernetes API server audit log: unauthenticated or anonymous probing of many endpoints. Network flow: sweeps of kubelet, API and etcd ports from one pod or host. Unexpected pods or resources created during testing windows (active mode).
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: finding lists, often a structured format.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
