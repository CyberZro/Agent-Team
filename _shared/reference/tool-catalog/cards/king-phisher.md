---
name: King Phisher
slug: king-phisher
category: Social Engineering
class: social-engineering-and-phishing-platform
also_listed: none
tool_kind: daemon-or-server
upstream: GitHub rsmusllp/king-phisher
licence: BSD-3-Clause
licence_class: permissive
maintenance: unmaintained
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: gui-or-daemon
proposed_tier: HUMAN_ONLY
effective_tier: HUMAN_ONLY
modes: default use = HUMAN_ONLY @ people
target_contact: people
stage: 5
planner: none
executor: human-operator
agent_exec: none
state: blocked
bars: personal-data, client-credentials
gate_proposal: accepted-blind
detection_opportunity: Inbound mail from lookalike domains (mail gateway).
decision: PACK-53
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# king-phisher - King Phisher

## 1 What it is
Phishing campaign toolkit with server and GUI client for simulating phishing attacks with permission. Kind: daemon-or-server. Its owner says it is no longer maintained.

## 2 Gate view
- A GUI or daemon acts outside any Bash command, so the gate never sees the action (snapshot: unclassified, gui-or-daemon).
- Highest mode: default use, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: accepted-blind. No Bash rule can express it (GP-05).

## 3 Data and legal risk
- Recipient and credential data of client staff.
- Needs explicit organisation permission, as the README says.
- Licence: BSD-3-Clause (permissive). Supply chain: Unmaintained upstream: unpatched dependencies are a risk; Gophish is the more current alternative candidate.
- It processes data about real people: R13 handling applies.
- It handles real client credential material: R6, R13 and R16 apply (PACK-63).

## 4 Planner use
- No agent plans this tool until Hood decides PACK-53.
- Modes: default use (HUMAN_ONLY, people). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Inbound mail from lookalike domains (mail gateway). Credential posts to unknown web hosts (proxy logs). User reports of simulated phishing.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2: campaign results about real people (personal data).
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
