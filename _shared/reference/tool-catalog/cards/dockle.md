---
name: Dockle
slug: dockle
category: Containers & DevSecOps
class: container-and-iac-assessment
also_listed: none
tool_kind: cli
upstream: GitHub goodwithtech/dockle
licence: Apache-2.0
licence_class: permissive
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: unclassified-binary
proposed_tier: OFFLINE
effective_tier: OFFLINE
modes: default use = OFFLINE @ none
target_contact: none
stage: 6
planner: bill
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: none-needed
detection_opportunity: Build pipeline logs for image-lint step failures or skipped steps.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# dockle - Dockle

## 1 What it is
Lints container images for best-practice and CIS-style issues. Kind: cli.

## 2 Gate view
- The gate does not know this binary, so a call falls through to normal permissions (snapshot: unclassified, unclassified-binary).
- Highest mode: default use, OFFLINE. Planning tier: OFFLINE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- Client image contents; keep local.
- Low.
- Licence: Apache-2.0 (permissive). Supply chain: Official: goodwithtech GitHub releases; pin and verify.

## 4 Planner use
- Planner: bill. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (OFFLINE, none). Stage 6.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Build pipeline logs for image-lint step failures or skipped steps. Images deployed with root user or embedded secrets that the linter would flag. Registry pulls by unknown hosts.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: finding lists, often a structured format.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
