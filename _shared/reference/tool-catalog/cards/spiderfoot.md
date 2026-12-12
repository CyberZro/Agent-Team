---
name: SpiderFoot
slug: spiderfoot
category: OSINT
class: domain-and-org-osint
also_listed: none
tool_kind: daemon-or-server
upstream: GitHub smicallef/spiderfoot
licence: MIT
licence_class: permissive
maintenance: dormant
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: interpreter-wrapped
proposed_tier: INTRUSIVE
effective_tier: INTRUSIVE
modes: pinned passive module list = PASSIVE @ third-party-only; default module set = INTRUSIVE @ target-network
target_contact: target-network
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: third-party-egress
gate_proposal: GP-03
detection_opportunity: Mixed traffic from one source: port scans, spidering and DNS guesses in a single run.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# spiderfoot - SpiderFoot

## 1 What it is
Automated OSINT collection and attack-surface mapping across many modules, with web UI and CLI. Kind: daemon-or-server. Dormant upstream: no recent release or commit was read.

## 2 Gate view
- The tool runs through an interpreter, so the gate sees only the interpreter and asks a human every time (snapshot: unclassified, interpreter-wrapped).
- Highest mode: default module set, INTRUSIVE. Planning tier: INTRUSIVE, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: GP-03 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Targets sent to many commercial APIs; keys stored in its database; target types include emails, phone numbers and names.
- Person targets (emails, phones, usernames, names) have no approved policy.
- Licence: MIT (permissive). Supply chain: a Python dependency install plus Docker images; dependency tree is large. No documented lookalike read.
- Client identifiers can leave to a third party: an external send under R2 (PACK-58).

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: pinned passive module list (PASSIVE, third-party-only); default module set (INTRUSIVE, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Mixed traffic from one source: port scans, spidering and DNS guesses in a single run. Third-party API access logs for the client domain. Local listener on port 5001 on an analyst host exposing the UI.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: name lists and source records.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
