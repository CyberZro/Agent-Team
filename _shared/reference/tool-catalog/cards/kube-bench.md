---
name: kube-bench
slug: kube-bench
category: Containers & DevSecOps
class: container-and-iac-assessment
also_listed: Cloud Security
tool_kind: cli
upstream: GitHub aquasecurity/kube-bench
licence: Apache-2.0
licence_class: permissive
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: host-local
proposed_tier: HUMAN_ONLY
effective_tier: HUMAN_ONLY
modes: run on a client node = HUMAN_ONLY @ target-host
target_contact: target-host
stage: 6
planner: bill
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: accepted-blind
detection_opportunity: Process execution on nodes of a benchmark tool outside change windows.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# kube-bench - kube-bench

## 1 What it is
Checks a Kubernetes node or cluster against the CIS Kubernetes Benchmark. Kind: cli.

## 2 Gate view
- It runs on a target host, never through this workspace's Bash, so the gate never sees it (snapshot: unclassified, host-local).
- Highest mode: run on a client node, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: accepted-blind. No Bash rule can express it (GP-05).

## 3 Data and legal risk
- Reads node configs and file permissions; results are client data, keep local.
- Client-authorized node access only.
- Licence: Apache-2.0 (permissive). Supply chain: Official: aquasecurity GitHub release artifacts and container image; pin and verify (no lookalike documented).

## 4 Planner use
- Planner: bill. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: run on a client node (HUMAN_ONLY, target-host). Stage 6.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Process execution on nodes of a benchmark tool outside change windows. Reads of kubelet and control-plane config files by an unfamiliar process. Job or pod creation in the cluster that mounts host paths.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: finding lists, often a structured format.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
