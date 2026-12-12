---
name: Docker Bench for Security
slug: docker-bench-security
category: Containers & DevSecOps
class: container-and-iac-assessment
also_listed: none
tool_kind: cli
upstream: GitHub docker/docker-bench-security
licence: Apache-2.0
licence_class: permissive
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: host-local
proposed_tier: HUMAN_ONLY
effective_tier: HUMAN_ONLY
modes: run as root on a client host = HUMAN_ONLY @ target-host
target_contact: target-host
stage: 6
planner: bill
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: accepted-blind
detection_opportunity: Root shell scripts querying Docker daemon config and many container inspect calls.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# docker-bench-security - Docker Bench for Security

## 1 What it is
Shell script that checks a Docker host against the CIS Docker Benchmark (v1.6.0 per page). Kind: cli.

## 2 Gate view
- It runs on a target host, never through this workspace's Bash, so the gate never sees it (snapshot: unclassified, host-local).
- Highest mode: run as root on a client host, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: accepted-blind. No Bash rule can express it (GP-05).

## 3 Data and legal risk
- Host and container config data; keep local.
- Client-authorized host access only.
- Licence: Apache-2.0 (permissive). Supply chain: Official: docker GitHub org. Script runs as root; hash and read before use.

## 4 Planner use
- Planner: bill. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: run as root on a client host (HUMAN_ONLY, target-host). Stage 6.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Root shell scripts querying Docker daemon config and many container inspect calls. Docker socket access by an unfamiliar process. Benchmark container started with host mounts.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: finding lists, often a structured format.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
