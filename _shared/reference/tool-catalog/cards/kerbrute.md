---
name: Kerbrute
slug: kerbrute
category: Active Directory
class: credential-online-guessing-and-poisoning
also_listed: none
tool_kind: cli
upstream: GitHub ropnop/kerbrute
licence: Apache-2.0
licence_class: permissive
maintenance: dormant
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
detection_opportunity: Many Kerberos pre-authentication failures or unknown-user errors from one source (DC logs).
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# kerbrute - Kerbrute

## 1 What it is
Kerberos pre-authentication brute-forcing to enumerate valid AD accounts and test passwords. Kind: cli. Dormant upstream: no recent release or commit was read.

## 2 Gate view
- The gate parses this binary and applies its tier (snapshot: INTRUSIVE, classified).
- Names the gate knows: kerbrute. Any other name falls through to normal permissions.
- Highest mode: default use, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- Gate proposal: GP-12 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Valid usernames and any discovered passwords.
- Password guessing against real accounts needs explicit RoE and lockout agreement.
- Licence: Apache-2.0 (permissive). Supply chain: Official: ropnop GitHub releases. Lookalikes unverified.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (HUMAN_ONLY, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Many Kerberos pre-authentication failures or unknown-user errors from one source (DC logs). Kerberos requests for many nonexistent accounts in short time. Account lockout spikes.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: attempt logs; any captured secret is redacted (R13).
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
