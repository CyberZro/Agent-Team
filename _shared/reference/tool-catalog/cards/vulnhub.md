---
name: VulnHub
slug: vulnhub
category: Practice Labs
class: platform-and-training
also_listed: none
tool_kind: platform
upstream: community platform (VulnHub)
licence: unknown
licence_class: unknown
maintenance: dormant
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: third-party-service
proposed_tier: OFFLINE
effective_tier: OFFLINE
modes: vulnerable machine run inside a local lab = OFFLINE @ none
target_contact: none
stage: 0
planner: none
executor: human-operator
agent_exec: none
state: catalogued
bars: training-only
gate_proposal: none-needed
detection_opportunity: Vulnerable lab VMs bridged to the corporate network.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# vulnhub - VulnHub

## 1 What it is
Catalogue of downloadable intentionally vulnerable virtual machines for local practice. Kind: platform. Dormant upstream: no recent release or commit was read.

## 2 Gate view
- It is reached at a third party, by browser, API or fetch, outside the gate's view (snapshot: unclassified, third-party-service).
- Highest mode: vulnerable machine run inside a local lab, OFFLINE. Planning tier: OFFLINE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- None, but VMs may be backdoored (UNVERIFIED).
- Lab use only.
- Licence: unknown (unknown). Supply chain: Community-submitted VMs, no pack review; verify hashes; treat as untrusted.
- Training only: never engagement work and never client data.

## 4 Planner use
- No agent plans this tool: it is reference material that anyone may read.
- Modes: vulnerable machine run inside a local lab (OFFLINE, none). Stage 0.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Vulnerable lab VMs bridged to the corporate network.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: none for an engagement: training only, never client data.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
