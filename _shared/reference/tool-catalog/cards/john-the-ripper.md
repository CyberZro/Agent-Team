---
name: John the Ripper
slug: john-the-ripper
category: Credential Attacks
class: credential-offline-cracking
also_listed: none
tool_kind: cli
upstream: GitHub openwall/john
licence: GPL-2.0-or-later
licence_class: copyleft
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
detection_opportunity: Detect theft of password stores or shadow-style files.
decision: PACK-63
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# john-the-ripper - John the Ripper

## 1 What it is
Offline password cracker (Jumbo build) supporting hundreds of hash and cipher types. Kind: cli.

## 2 Gate view
- It reads local files and makes no contact (snapshot: unclassified, offline).
- Highest mode: default use, OFFLINE. Planning tier: OFFLINE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- Client hashes and cracked passwords stay local.
- Same as Hashcat.
- Licence: GPL-2.0-or-later (copyleft). Supply chain: Official Openwall and GitHub. No sourced lookalike found.
- It handles real client credential material: R6, R13 and R16 apply (PACK-63).

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (OFFLINE, none). Stage 5.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Detect theft of password stores or shadow-style files. Alert on archive and bulk export of credential databases.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1: cracked results are secrets and never enter an artifact (R13).
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
