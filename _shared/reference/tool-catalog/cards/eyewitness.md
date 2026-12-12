---
name: EyeWitness
slug: eyewitness
category: Reconnaissance
class: active-host-and-service-discovery
also_listed: none
tool_kind: cli
upstream: GitHub RedSiege/EyeWitness (an active fork; the original home was not read)
licence: GPL-3.0
licence_class: copyleft
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: interpreter-wrapped
proposed_tier: INTRUSIVE
effective_tier: INTRUSIVE
modes: page capture with credential checks off = ACTIVE @ target-host; default-credential checks = INTRUSIVE @ target-host
target_contact: target-host
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: GP-03
detection_opportunity: Web logs: headless-browser requests to many hosts in sequence from one source.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# eyewitness - EyeWitness

## 1 What it is
Takes screenshots of websites, records server header information and tries to identify default credentials. Kind: cli.

## 2 Gate view
- The tool runs through an interpreter, so the gate sees only the interpreter and asks a human every time (snapshot: unclassified, interpreter-wrapped).
- Highest mode: default-credential checks, INTRUSIVE. Planning tier: INTRUSIVE, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: GP-03 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Screenshots may capture client data and login pages; stored locally.
- Default-credential checks may count as login attempts; needs RoE line.
- Licence: GPL-3.0 (copyleft). Supply chain: the repository or a Python package manager; setup scripts install packages and a browser (needs Hood). No documented lookalike.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: page capture with credential checks off (ACTIVE, target-host); default-credential checks (INTRUSIVE, target-host). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Web logs: headless-browser requests to many hosts in sequence from one source. Login-page requests following screenshot visits. Browser automation user agents hitting admin interfaces.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: host, port and service lists; some tools write a structured format a digest can read.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
