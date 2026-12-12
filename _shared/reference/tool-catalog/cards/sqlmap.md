---
name: SQLmap
slug: sqlmap
category: Exploitation
class: web-proxy-and-injection-testing
also_listed: none
tool_kind: cli
upstream: GitHub sqlmapproject/sqlmap
licence: GPL-2.0
licence_class: copyleft
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: INTRUSIVE
gate_visibility: classified
proposed_tier: HUMAN_ONLY
effective_tier: HUMAN_ONLY
modes: default use = HUMAN_ONLY @ target-host
target_contact: target-host
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: GP-12
detection_opportunity: WAF and web logs: injection-pattern parameters at high rate.
decision: none
framework_ids: S0225
id_source: ATT&CK software entry page S0225 (sqlmap), fetched 2026-12-10 in the verify run
claims: unverified
reviewed: 2026-12-10
---
# sqlmap - SQLmap

## 1 What it is
Automates detection and exploitation of SQL injection and database takeover. Kind: cli.

## 2 Gate view
- The gate parses this binary and applies its tier (snapshot: INTRUSIVE, classified).
- Names the gate knows: sqlmap. Any other name falls through to normal permissions.
- Highest mode: default use, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- Gate proposal: GP-12 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Dumped client database contents land on the operator machine; handle as client data.
- Needs signed RoE; data extraction beyond proof may breach scope and privacy law.
- Licence: GPL-2.0 (copyleft). Supply chain: Official GitHub repository; Kali package (INFERRED). No sourced lookalike found.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (HUMAN_ONLY, target-host). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): WAF and web logs: injection-pattern parameters at high rate. Database logs: errors and unusual queries from the app account. Tool user-agent strings in access logs.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2 to L3: request and response history, project files.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
