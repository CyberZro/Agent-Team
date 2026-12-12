---
name: Arjun
slug: arjun
category: Web Application Testing
class: web-content-and-parameter-discovery
also_listed: none
tool_kind: cli
upstream: GitHub s0md3v/Arjun
licence: AGPL-3.0
licence_class: copyleft
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: ACTIVE
gate_visibility: classified
proposed_tier: ACTIVE
effective_tier: ACTIVE
modes: default use = ACTIVE @ target-host
target_contact: target-host
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: none-needed
detection_opportunity: Web logs: large batches of requests adding many unusual query parameters to one URL.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# arjun - Arjun

## 1 What it is
Discovers hidden HTTP request parameters by sending large batches of candidate names. Kind: cli.

## 2 Gate view
- The gate parses this binary and applies its tier (snapshot: ACTIVE, classified).
- Names the gate knows: arjun. Any other name falls through to normal permissions.
- Highest mode: default use, ACTIVE. Planning tier: ACTIVE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- Results are client data; keep local.
- Same as other web discovery tools; AGPL matters only if offered as a service (INFERRED).
- Licence: AGPL-3.0 (copyleft). Supply chain: Python package via PyPI per README (INSTALL not run); pin version.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (ACTIVE, target-host). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Web logs: large batches of requests adding many unusual query parameters to one URL. WAF: parameter-count anomalies. Rate anomalies from a single source.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: path and parameter hit lists.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
