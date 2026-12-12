---
name: Nuclei
slug: nuclei
category: Web Application Testing
class: vulnerability-scanner
also_listed: Reconnaissance
tool_kind: cli
upstream: GitHub projectdiscovery/nuclei
licence: MIT
licence_class: permissive
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: ACTIVE
gate_visibility: classified
proposed_tier: INTRUSIVE
effective_tier: INTRUSIVE
modes: default use = INTRUSIVE @ target-network
target_contact: target-network
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: GP-12
detection_opportunity: Web server logs with many varied requests for known-vulnerable paths from one source.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# nuclei - Nuclei

## 1 What it is
Template-driven scanner that sends vulnerability checks to web, network, DNS and cloud targets. Kind: cli.

## 2 Gate view
- The gate parses this binary and applies its tier (snapshot: ACTIVE, classified).
- Names the gate knows: nuclei. Any other name falls through to normal permissions.
- Highest mode: default use, INTRUSIVE. Planning tier: INTRUSIVE, never below the gate.
- Gate proposal: GP-12 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Findings can upload to a vendor cloud if enabled; default out-of-band servers are third-party; template downloads at run time.
- Template payloads may disrupt services; needs explicit RoE line and test windows.
- Licence: MIT (permissive). Supply chain: Release binaries or a Go toolchain build; templates pulled from a separate repo (unpinned templates are a supply-chain risk). No documented lookalike.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (INTRUSIVE, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Web server logs with many varied requests for known-vulnerable paths from one source. WAF or IDS hits on scanner-style probe traffic and recognisable scanner request headers. DNS queries to out-of-band callback domains from target servers.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2 to L3: finding lists and full reports.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
