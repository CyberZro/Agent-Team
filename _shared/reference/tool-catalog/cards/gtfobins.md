---
name: GTFOBins
slug: gtfobins
category: Security Resources
class: exploit-reference-and-wordlist-data
also_listed: none
tool_kind: reference
upstream: GitHub GTFOBins project
licence: GPL-3.0
licence_class: copyleft
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: not-executable
proposed_tier: NONE
effective_tier: NONE
modes: default use = NONE @ none
target_contact: none
stage: 6
planner: none
executor: none
agent_exec: none
state: catalogued
bars: none
gate_proposal: none-needed
detection_opportunity: Process-creation logs where common utilities spawn shells or write files unexpectedly.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# gtfobins - GTFOBins

## 1 What it is
Curated list of Unix executables that can be used to bypass local security restrictions on misconfigured systems. Kind: reference.

## 2 Gate view
- It is data, a format or an operating system, not a command (snapshot: unclassified, not-executable).
- Highest mode: default use, NONE. Planning tier: NONE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- None.
- Dual-use; use for hardening and audit checklists.
- Licence: GPL-3.0 (copyleft). Supply chain: Static site; use the official GitHub Pages address. No documented lookalike read.

## 4 Planner use
- No agent plans this tool: it is reference material that anyone may read.
- Modes: default use (NONE, none). Stage 6.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Process-creation logs where common utilities spawn shells or write files unexpectedly. Audit privilege-delegation rules and set-uid binaries against the list (configuration review). File-access logs for utilities reading sensitive files.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L0 to L1: reference entries; wordlists are data, never evidence.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
