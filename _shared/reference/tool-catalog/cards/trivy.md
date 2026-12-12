---
name: Trivy
slug: trivy
category: Containers & DevSecOps
class: container-and-iac-assessment
also_listed: Cloud Security
tool_kind: cli
upstream: GitHub aquasecurity/trivy
licence: Apache-2.0
licence_class: permissive
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: unclassified-binary
proposed_tier: PASSIVE
effective_tier: PASSIVE
modes: pre-fetched database, local targets = OFFLINE @ none; default run with database download and registry pulls = PASSIVE @ third-party-only
target_contact: third-party-only
stage: 6
planner: bill
executor: human-operator
agent_exec: none
state: catalogued
bars: third-party-egress
gate_proposal: GP-01
detection_opportunity: CI logs showing unexpected scanner binary changes or version pins.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# trivy - Trivy

## 1 What it is
Scans container images, filesystems, repos, VM images and Kubernetes for CVEs, IaC misconfigurations, secrets and licences. Kind: cli.

## 2 Gate view
- The gate does not know this binary, so a call falls through to normal permissions (snapshot: unclassified, unclassified-binary).
- Highest mode: default run with database download and registry pulls, PASSIVE. Planning tier: PASSIVE, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: GP-01 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Local scans stay local; registry pulls and DB downloads touch third parties; image or SBOM content may be client IP.
- Low; scan only client artifacts you are authorized to hold.
- Licence: Apache-2.0 (permissive). Supply chain: Official: aquasecurity GitHub, vendor release artifacts. Pin version and verify checksums/signatures; recent third-party package compromises are common in this ecosystem, so verify via the pack supply-chain check (UNVERIFIED, no source read).
- Client identifiers can leave to a third party: an external send under R2 (PACK-58).

## 4 Planner use
- Planner: bill. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: pre-fetched database, local targets (OFFLINE, none); default run with database download and registry pulls (PASSIVE, third-party-only). Stage 6.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): CI logs showing unexpected scanner binary changes or version pins. Outbound fetches to the vulnerability database host from build runners. Registry pull spikes from a scanning host.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: finding lists, often a structured format.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
