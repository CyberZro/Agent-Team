---
name: ffuf
slug: ffuf
category: Web Application Testing
class: web-content-and-parameter-discovery
also_listed: none
tool_kind: cli
upstream: GitHub ffuf/ffuf
licence: MIT
licence_class: permissive
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: ACTIVE
gate_visibility: classified
proposed_tier: INTRUSIVE
effective_tier: INTRUSIVE
modes: content discovery = ACTIVE @ target-host; login fuzzing = INTRUSIVE @ target-host
target_contact: target-host
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: GP-12
detection_opportunity: Web logs: very high request rate with one changing path or parameter.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# ffuf - ffuf

## 1 What it is
Fast web fuzzer for paths, parameters, headers and virtual hosts using wordlists. Kind: cli.

## 2 Gate view
- The gate parses this binary and applies its tier (snapshot: ACTIVE, classified).
- Names the gate knows: ffuf. Any other name falls through to normal permissions.
- Highest mode: login fuzzing, INTRUSIVE. Planning tier: INTRUSIVE, never below the gate.
- Gate proposal: GP-12 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Results are client data; wordlists with credentials would be client secrets.
- Fuzzing can cause denial of service or data changes on production.
- Licence: MIT (permissive). Supply chain: Go binary via official repo or distro package.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: content discovery (ACTIVE, target-host); login fuzzing (INTRUSIVE, target-host). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Web logs: very high request rate with one changing path or parameter. WAF: rate-limit triggers and tool-typical user agent. Application logs: bursts of errors on a single endpoint.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: path and parameter hit lists.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
