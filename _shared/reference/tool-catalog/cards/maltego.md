---
name: Maltego
slug: maltego
category: Reconnaissance
class: third-party-intel-service
also_listed: none
tool_kind: gui
upstream: vendor product (Maltego Technologies)
licence: commercial
licence_class: terms
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: gui-or-daemon
proposed_tier: ACTIVE
effective_tier: ACTIVE
modes: passive transforms = PASSIVE @ third-party-only; active transforms = ACTIVE @ target-network
target_contact: target-network
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: third-party-egress, non-commercial-licence, personal-data
gate_proposal: accepted-blind
detection_opportunity: Vendor-side only for passive transforms; none on the target.
decision: PACK-62
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# maltego - Maltego

## 1 What it is
Commercial graph-based link analysis and OSINT platform that runs transforms against many data sources, including people and company entities. Kind: gui.

## 2 Gate view
- A GUI or daemon acts outside any Bash command, so the gate never sees the action (snapshot: unclassified, gui-or-daemon).
- Highest mode: active transforms, ACTIVE. Planning tier: ACTIVE, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: accepted-blind. No Bash rule can express it (GP-05).

## 3 Data and legal risk
- Entities (domains, people, emails) go to commercial data partners; graphs may hold client data; account tied to a vendor cloud.
- Person-entity transforms on private individuals have no approved policy in the pack.
- Licence: commercial (terms). Supply chain: Vendor installer only; Hood must approve install. Vetting by vendor may apply to paid tiers.
- Client identifiers can leave to a third party: an external send under R2 (PACK-58).
- The free tier bars paid client work; a paid licence is a spend decision for Hood (PACK-62).
- It processes data about real people: R13 handling applies.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: passive transforms (PASSIVE, third-party-only); active transforms (ACTIVE, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Vendor-side only for passive transforms; none on the target. Egress from analyst hosts to Maltego and data-partner endpoints. Target-side web or DNS logs showing probes that coincide with transform runs, if active transforms are used.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1: a short structured answer per query.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
