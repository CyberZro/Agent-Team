---
name: VirusTotal
slug: virustotal
category: Security Resources
class: third-party-intel-service
also_listed: none
tool_kind: web-service
upstream: vendor web service (VirusTotal)
licence: service-terms
licence_class: terms
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: third-party-service
proposed_tier: PASSIVE
effective_tier: PASSIVE
modes: look up a hash or file at the third-party service = PASSIVE @ third-party-only
target_contact: third-party-only
stage: 6
planner: none
executor: human-operator
agent_exec: none
state: blocked
bars: excluded-source, third-party-egress, non-commercial-licence
gate_proposal: GP-04
detection_opportunity: Egress and proxy logs for uploads to the service from analyst or user hosts.
decision: PACK-58
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# virustotal - VirusTotal

## 1 What it is
Online service that scans files, URLs, domains and IPs with many engines and shares results with the security community. Kind: web-service.

## 2 Gate view
- It is reached at a third party, by browser, API or fetch, outside the gate's view (snapshot: unclassified, third-party-service).
- Highest mode: look up a hash or file at the third-party service, PASSIVE. Planning tier: PASSIVE, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: GP-04 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Uploaded files and URLs shared with the security community and vendors; free API tier is non-commercial only; terms carry a confidentiality warning (all VERIFIED).
- Uploading client malware samples or documents may breach confidentiality or the contract; consultancy use of a free tier may breach its non-commercial limit.
- Licence: service-terms (terms). Supply chain: Use the official site and API only; fake scanner sites exist in general (UNVERIFIED, no source read).
- The pack names it an excluded source; using it needs Hood's own words (PACK-58).
- Client identifiers can leave to a third party: an external send under R2 (PACK-58).
- The free tier bars paid client work; a paid licence is a spend decision for Hood (PACK-62).

## 4 Planner use
- No agent plans this tool until Hood decides PACK-58.
- Modes: look up a hash or file at the third-party service (PASSIVE, third-party-only). Stage 6.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Egress and proxy logs for uploads to the service from analyst or user hosts. Defender-side: a client sample appearing on public sharing feeds after upload. Alerts when staff submit internal documents to public scanners (DLP).
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1: a short structured answer per query.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
