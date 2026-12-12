---
name: theHarvester
slug: theharvester
category: Reconnaissance
class: domain-and-org-osint
also_listed: none
tool_kind: cli
upstream: GitHub laramies/theHarvester
licence: GPL-2.0-only
licence_class: copyleft
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: unclassified-binary
proposed_tier: ACTIVE
effective_tier: ACTIVE
modes: pinned passive sources = PASSIVE @ third-party-only; resolve or brute-force names = ACTIVE @ target-network
target_contact: target-network
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: personal-data, third-party-egress
gate_proposal: GP-01
detection_opportunity: Bursts of queries about the company domain at search engines and certificate-log services (visible only to those vendors).
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# theharvester - theHarvester

## 1 What it is
Gathers emails, hostnames and related OSINT for a domain from search engines, certificate logs, DNS datasets and other public sources. Kind: cli.

## 2 Gate view
- The gate does not know this binary, so a call falls through to normal permissions (snapshot: unclassified, unclassified-binary).
- Highest mode: resolve or brute-force names, ACTIVE. Planning tier: ACTIVE, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: GP-01 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Target domain sent to many search engines and API vendors; collected staff emails are personal data; API keys held.
- Harvesting employee email addresses is personal-data collection; keep inside the RoE's named purpose and retention rules.
- Licence: GPL-2.0-only (copyleft). Supply chain: Distributed via GitHub; install is an package-manager fetch needing Hood's words. No malicious lookalike documented in sources read.
- It processes data about real people: R13 handling applies.
- Client identifiers can leave to a third party: an external send under R2 (PACK-58).

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: pinned passive sources (PASSIVE, third-party-only); resolve or brute-force names (ACTIVE, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Bursts of queries about the company domain at search engines and certificate-log services (visible only to those vendors). Staff mailbox lists appearing in phishing lures after a harvest (exposure signal). Egress from an analyst host to many OSINT APIs in a short window.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: name lists and source records.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
