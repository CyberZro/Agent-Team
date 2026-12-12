---
name: Certipy
slug: certipy
category: Active Directory
class: active-directory-enumeration-and-abuse
also_listed: none
tool_kind: cli
upstream: GitHub ly4k/Certipy
licence: MIT
licence_class: permissive
maintenance: active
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
detection_opportunity: Certificate requests with unusual subject alternative names or template flags (CA logs).
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# certipy - Certipy

## 1 What it is
Enumerates and abuses Active Directory Certificate Services misconfigurations (ESC1 to ESC17 paths per README). Kind: cli.

## 2 Gate view
- The gate parses this binary and applies its tier (snapshot: INTRUSIVE, classified).
- Names the gate knows: certipy. Any other name falls through to normal permissions.
- Highest mode: default use, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- Gate proposal: GP-12 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Certificates, private keys and hashes; client PKI data.
- Impersonation of accounts requires explicit RoE.
- Licence: MIT (permissive). Supply chain: Official: GitHub and PyPI package certipy-ad. Lookalikes not checked.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (HUMAN_ONLY, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Certificate requests with unusual subject alternative names or template flags (CA logs). Template or CA configuration changes by non-PKI admins. Kerberos or certificate logons from a certificate just issued to another user.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2 to L3: directory collections and logs; client directory data never enters the pack.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
