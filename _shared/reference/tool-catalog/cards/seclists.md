---
name: SecLists
slug: seclists
category: Security Resources
class: exploit-reference-and-wordlist-data
also_listed: none
tool_kind: reference
upstream: GitHub danielmiessler/SecLists
licence: MIT
licence_class: permissive
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: not-executable
proposed_tier: NONE
effective_tier: NONE
modes: default use = NONE @ none
target_contact: none
stage: 5
planner: none
executor: none
agent_exec: none
state: catalogued
bars: none
gate_proposal: none-needed
detection_opportunity: Web logs showing requests that follow common wordlist paths.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# seclists - SecLists

## 1 What it is
Collection of wordlists for security testing: usernames, passwords, URLs, sensitive-data patterns, fuzzing payloads, web shells and AI test content. Kind: reference.

## 2 Gate view
- It is data, a format or an operating system, not a command (snapshot: unclassified, not-executable).
- Highest mode: default use, NONE. Planning tier: NONE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- None. Password lists are not client data.
- Using lists for guessing against real accounts needs explicit RoE.
- Licence: MIT (permissive). Supply chain: Large clone; packaged by distros (versions may lag). Check hash or tag.

## 4 Planner use
- No agent plans this tool: it is reference material that anyone may read.
- Modes: default use (NONE, none). Stage 5.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Web logs showing requests that follow common wordlist paths. Repeated login attempts with common-credential patterns. Antivirus alerts on web-shell samples inside a downloaded copy on a workstation.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L0 to L1: reference entries; wordlists are data, never evidence.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
