---
name: Hydra
slug: hydra
category: Credential Attacks
class: credential-online-guessing-and-poisoning
also_listed: none
tool_kind: cli
upstream: GitHub vanhauser-thc/thc-hydra
licence: AGPL-3.0
licence_class: copyleft
maintenance: archived
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: INTRUSIVE
gate_visibility: classified
proposed_tier: HUMAN_ONLY
effective_tier: HUMAN_ONLY
modes: default use = HUMAN_ONLY @ target-network
target_contact: target-network
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: GP-12
detection_opportunity: Authentication logs: many failures across accounts from one source.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# hydra - Hydra

## 1 What it is
Parallel network login guesser across many protocols. Kind: cli. Archived upstream: treat as unsupported.

## 2 Gate view
- The gate parses this binary and applies its tier (snapshot: INTRUSIVE, classified).
- Names the gate knows: hydra. Any other name falls through to normal permissions.
- Highest mode: default use, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- Gate proposal: GP-12 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Wordlists and found credentials are client secrets.
- README asks for legal use only. Needs RoE naming services and lockout rules.
- Licence: AGPL-3.0 (copyleft). Supply chain: Official repo is archived; distro packages may track it. Lookalikes: none sourced.
- The ATT&CK software index has no entry for this tool. A similarly named entry is unrelated malware: do not map it.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (HUMAN_ONLY, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Authentication logs: many failures across accounts from one source. Account lockout spikes. Network: rapid repeated logins to one service.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: attempt logs; any captured secret is redacted (R13).
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
