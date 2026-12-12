---
name: CyberChef
slug: cyberchef
category: Security Resources
class: reporting-notes-and-analysis-workbench
also_listed: none
tool_kind: gui
upstream: GitHub gchq/CyberChef
licence: Apache-2.0
licence_class: permissive
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: offline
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
detection_opportunity: Defenders: decoded obfuscation chains are useful for rule writing; no direct detection of the tool itself.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# cyberchef - CyberChef

## 1 What it is
GCHQ browser app for encoding, decoding, hashing, compression, parsing and analysing data with chained operations. Kind: gui.

## 2 Gate view
- It reads local files and makes no contact (snapshot: unclassified, offline).
- Highest mode: default use, OFFLINE. Planning tier: OFFLINE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- Low if run from a local copy; pasting client data into any hosted instance is a policy risk.
- Decoding captured data is fine within engagement scope.
- Licence: Apache-2.0 (permissive). Supply chain: Release zip from GitHub for offline use; verify hash. No documented lookalike read.

## 4 Planner use
- Planner: bill. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (OFFLINE, none). Stage 6.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Defenders: decoded obfuscation chains are useful for rule writing; no direct detection of the tool itself. Proxy logs showing analysts loading the hosted app with client data (policy leak check).
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: not evidence: a workspace that would hold client data (see section 3).
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
