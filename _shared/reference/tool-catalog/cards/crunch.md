---
name: Crunch
slug: crunch
category: Credential Attacks
class: credential-offline-cracking
also_listed: none
tool_kind: cli
upstream: SourceForge project crunch-wordlist
licence: unknown
licence_class: unknown
maintenance: dormant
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
bars: none
gate_proposal: none-needed
detection_opportunity: Blue team has no visibility; watch for large wordlist files on servers.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# crunch - Crunch

## 1 What it is
Wordlist generator for character sets, combinations and permutations, with splitting and resume. Kind: cli. Dormant upstream: no recent release or commit was read.

## 2 Gate view
- It reads local files and makes no contact (snapshot: unclassified, offline).
- Highest mode: default use, OFFLINE. Planning tier: OFFLINE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- Low; wordlists may encode client-specific patterns.
- No special issue.
- Licence: unknown (unknown). Supply chain: SourceForge project; distro packages (INFERRED). Licence unknown, so check before bundling. No sourced lookalike found.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (OFFLINE, none). Stage 5.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Blue team has no visibility; watch for large wordlist files on servers. Subsequent guessing activity in authentication logs.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1: cracked results are secrets and never enter an artifact (R13).
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
