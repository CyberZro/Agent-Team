---
name: WPScan
slug: wpscan
category: Web Application Testing
class: vulnerability-scanner
also_listed: none
tool_kind: cli
upstream: GitHub wpscanteam/wpscan
licence: WPScan-PSL
licence_class: custom
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: ACTIVE
gate_visibility: classified
proposed_tier: INTRUSIVE
effective_tier: INTRUSIVE
modes: enumeration = ACTIVE @ target-host; password attack options = INTRUSIVE @ target-host
target_contact: target-host
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: GP-12
detection_opportunity: Web logs: requests for many plugin and theme paths and readme files.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# wpscan - WPScan

## 1 What it is
WordPress scanner finding core, plugin and theme versions, known vulnerabilities and users. Kind: cli.

## 2 Gate view
- The gate parses this binary and applies its tier (snapshot: ACTIVE, classified).
- Names the gate knows: wpscan. Any other name falls through to normal permissions.
- Highest mode: password attack options, INTRUSIVE. Planning tier: INTRUSIVE, never below the gate.
- Gate proposal: GP-12 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Vulnerability data needs an API token from the vendor: detected plugin and theme names (client site details) are sent to a third-party service; free tier is 25 requests per day.
- Sending client site details to a third-party API is a client-data disclosure; user enumeration touches personal data.
- Licence: WPScan-PSL (custom). Supply chain: Ruby gem or distro package; official repo. Commercial reuse restricted by licence.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: enumeration (ACTIVE, target-host); password attack options (INTRUSIVE, target-host). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Web logs: requests for many plugin and theme paths and readme files. WordPress logs: user enumeration through author queries or REST endpoints. WAF: tool user agent and login attempts.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2 to L3: finding lists and full reports.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
