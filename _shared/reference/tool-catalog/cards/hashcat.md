---
name: Hashcat
slug: hashcat
category: Credential Attacks
class: credential-offline-cracking
also_listed: none
tool_kind: cli
upstream: GitHub hashcat/hashcat
licence: MIT
licence_class: permissive
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: offline
proposed_tier: OFFLINE
effective_tier: OFFLINE
modes: default use = OFFLINE @ none
target_contact: none
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: client-credentials
gate_proposal: none-needed
detection_opportunity: Blue team usually cannot see offline cracking; monitor upstream theft of hashes (directory database dumps).
decision: PACK-63
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# hashcat - Hashcat

## 1 What it is
GPU-accelerated offline password hash recovery utility. Kind: cli.

## 2 Gate view
- It reads local files and makes no contact (snapshot: unclassified, offline).
- Highest mode: default use, OFFLINE. Planning tier: OFFLINE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- Client hashes and cracked passwords; keep on company hardware, never cloud GPU or online crackers.
- Cracking recovered hashes needs RoE cover; cracked passwords are sensitive personal data.
- Licence: MIT (permissive). Supply chain: The official site and GitHub. No sourced lookalike found.
- It handles real client credential material: R6, R13 and R16 apply (PACK-63).

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (OFFLINE, none). Stage 5.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Blue team usually cannot see offline cracking; monitor upstream theft of hashes (directory database dumps). Detect GPU-heavy processes on non-research hosts.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1: cracked results are secrets and never enter an artifact (R13).
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
