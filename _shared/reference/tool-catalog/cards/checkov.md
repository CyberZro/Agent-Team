---
name: Checkov
slug: checkov
category: Containers & DevSecOps
class: container-and-iac-assessment
also_listed: none
tool_kind: cli
upstream: GitHub bridgecrewio/checkov
licence: Apache-2.0
licence_class: permissive
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: unclassified-binary
proposed_tier: PASSIVE
effective_tier: PASSIVE
modes: local scan with vendor features off = OFFLINE @ none; default run that calls the vendor service = PASSIVE @ third-party-only
target_contact: third-party-only
stage: 6
planner: bill
executor: human-operator
agent_exec: none
state: catalogued
bars: third-party-egress
gate_proposal: GP-01
detection_opportunity: CI runner outbound calls to the vendor API from scan jobs.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# checkov - Checkov

## 1 What it is
Static analysis of infrastructure-as-code (Terraform, CloudFormation, Kubernetes etc.) plus software composition analysis. Kind: cli.

## 2 Gate view
- The gate does not know this binary, so a call falls through to normal permissions (snapshot: unclassified, unclassified-binary).
- Highest mode: default run that calls the vendor service, PASSIVE. Planning tier: PASSIVE, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: GP-01 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Page says it shares no identifiable customer info but contacts a vendor API; platform-key features may upload scan data (UNVERIFIED detail). Treat as possible upload of client code.
- Low.
- Licence: Apache-2.0 (permissive). Supply chain: Official: bridgecrewio GitHub and PyPI checkov; pin and verify.
- Client identifiers can leave to a third party: an external send under R2 (PACK-58).

## 4 Planner use
- Planner: bill. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: local scan with vendor features off (OFFLINE, none); default run that calls the vendor service (PASSIVE, third-party-only). Stage 6.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): CI runner outbound calls to the vendor API from scan jobs. IaC repos with scan step removed or failing silently. New API keys for scanning platforms appearing in pipeline secrets.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: finding lists, often a structured format.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
