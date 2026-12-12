---
name: Recon-ng
slug: recon-ng
category: OSINT
class: domain-and-org-osint
also_listed: none
tool_kind: framework
upstream: GitHub lanmaster53/recon-ng
licence: GPL-3.0
licence_class: copyleft
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: unclassified-binary
proposed_tier: ACTIVE
effective_tier: ACTIVE
modes: lookup modules = PASSIVE @ third-party-only; probing modules = ACTIVE @ target-network
target_contact: target-network
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: personal-data, third-party-egress
gate_proposal: GP-01
detection_opportunity: Third-party API logs for the client domain.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# recon-ng - Recon-ng

## 1 What it is
Modular web reconnaissance framework with a Metasploit-like interface. Kind: framework.

## 2 Gate view
- The gate does not know this binary, so a call falls through to normal permissions (snapshot: unclassified, unclassified-binary).
- Highest mode: probing modules, ACTIVE. Planning tier: ACTIVE, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: GP-01 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Targets and API keys stored in a local database; modules call many vendors.
- Contact and person modules need the same policy as other people-OSINT.
- Licence: GPL-3.0 (copyleft). Supply chain: the repository plus its Python dependencies; module installs pull more code (marketplace behaviour not confirmed this run, UNVERIFIED).
- It processes data about real people: R13 handling applies.
- Client identifiers can leave to a third party: an external send under R2 (PACK-58).

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: lookup modules (PASSIVE, third-party-only); probing modules (ACTIVE, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Third-party API logs for the client domain. Web logs showing scripted lookups if active modules run. Egress from an analyst host to many OSINT vendors.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: name lists and source records.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
