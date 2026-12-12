---
name: Responder
slug: responder
category: Active Directory
class: credential-online-guessing-and-poisoning
also_listed: none
tool_kind: cli
upstream: GitHub lgandx/Responder
licence: GPL-3.0
licence_class: copyleft
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: INTRUSIVE
gate_visibility: interpreter-wrapped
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
detection_opportunity: Name-resolution replies from hosts that are not DNS or file servers (network sensors).
decision: none
framework_ids: S0174
id_source: ATT&CK software entry page S0174 (Responder), fetched 2026-12-10 in the verify run
claims: unverified
reviewed: 2026-12-10
---
# responder - Responder

## 1 What it is
Answers LLMNR, NBT-NS and MDNS requests and runs rogue authentication servers to capture credentials. Kind: cli.

## 2 Gate view
- The tool runs through an interpreter, so the gate sees only the interpreter and asks a human every time (snapshot: INTRUSIVE, interpreter-wrapped).
- Highest mode: default use, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: GP-12 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Captured hashes of real users; client credentials.
- Interception of staff authentication needs explicit RoE; affects production users.
- Licence: GPL-3.0 (copyleft). Supply chain: Official lgandx repo; the original SpiderLabs repo is the upstream fork parent (per page).

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (HUMAN_ONLY, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Name-resolution replies from hosts that are not DNS or file servers (network sensors). Authentication attempts to unknown hosts after failed name lookups. Disabling LLMNR and NBT-NS makes this detectable by their continued presence.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: attempt logs; any captured secret is redacted (R13).
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
