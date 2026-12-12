---
name: PortSwigger Web Security Academy
slug: portswigger-web-security-academy
category: Practice Labs
class: platform-and-training
also_listed: none
tool_kind: platform
upstream: vendor platform (PortSwigger)
licence: service-terms
licence_class: terms
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: third-party-service
proposed_tier: ACTIVE
effective_tier: ACTIVE
modes: lab targets hosted by the platform = ACTIVE @ third-party-only
target_contact: third-party-only
stage: 0
planner: none
executor: human-operator
agent_exec: none
state: catalogued
bars: training-only
gate_proposal: GP-04
detection_opportunity: Not applicable to a target.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# portswigger-web-security-academy - PortSwigger Web Security Academy

## 1 What it is
Free web security lessons and interactive labs from the makers of Burp Suite. Kind: platform.

## 2 Gate view
- It is reached at a third party, by browser, API or fetch, outside the gate's view (snapshot: unclassified, third-party-service).
- Highest mode: lab targets hosted by the platform, ACTIVE. Planning tier: ACTIVE, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: GP-04 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Optional account; lab telemetry notice exists (not read).
- Stay inside provided lab URLs.
- Licence: service-terms (terms). Supply chain: Official: the official site.
- Training only: never engagement work and never client data.

## 4 Planner use
- No agent plans this tool: it is reference material that anyone may read.
- Modes: lab targets hosted by the platform (ACTIVE, third-party-only). Stage 0.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Not applicable to a target.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: none for an engagement: training only, never client data.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
