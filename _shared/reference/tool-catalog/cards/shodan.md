---
name: Shodan
slug: shodan
category: Reconnaissance
class: third-party-intel-service
also_listed: none
tool_kind: web-service
upstream: vendor web service (Shodan); client library on GitHub achillean/shodan-python
licence: service-terms
licence_class: terms
maintenance: unknown
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: third-party-service
proposed_tier: PASSIVE
effective_tier: PASSIVE
modes: query the third-party index = PASSIVE @ third-party-only
target_contact: third-party-only
stage: 3
planner: none
executor: human-operator
agent_exec: none
state: blocked
bars: excluded-source, third-party-egress
gate_proposal: GP-04
detection_opportunity: Client-side: none (the target never sees the query).
decision: PACK-58
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# shodan - Shodan

## 1 What it is
Commercial search engine over internet-wide scan data about exposed hosts and services; also a CLI and Python library. Kind: web-service. Maintenance could not be read.

## 2 Gate view
- It is reached at a third party, by browser, API or fetch, outside the gate's view (snapshot: unclassified, third-party-service).
- Highest mode: query the third-party index, PASSIVE. Planning tier: PASSIVE, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: GP-04 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Client IPs, domains and org names are sent to a third party; API key held by operator; results may reveal other tenants' data.
- Index data is public, but pivoting from results to new hosts is out of scope. Do not act on results about hosts outside the RoE.
- Licence: service-terms (terms). Supply chain: Official PyPI/GitHub distribution assumed; no documented malicious lookalike found in sources read.
- The pack names it an excluded source; using it needs Hood's own words (PACK-58).
- Client identifiers can leave to a third party: an external send under R2 (PACK-58).

## 4 Planner use
- No agent plans this tool until Hood decides PACK-58.
- Modes: query the third-party index (PASSIVE, third-party-only). Stage 3.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Client-side: none (the target never sees the query). Watch for the target's own services appearing in third-party scan indexes (exposure monitoring). Egress logs showing an analyst workstation calling the Shodan API outside an approved engagement.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1: a short structured answer per query.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
