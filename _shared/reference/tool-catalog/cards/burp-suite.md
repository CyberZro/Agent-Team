---
name: Burp Suite
slug: burp-suite
category: Web Application Testing
class: web-proxy-and-injection-testing
also_listed: none
tool_kind: gui
upstream: vendor product (PortSwigger)
licence: commercial
licence_class: terms
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: gui-or-daemon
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
gate_proposal: accepted-blind
detection_opportunity: Web server and WAF logs: high-rate parameterised requests with scanner-style payload variety.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# burp-suite - Burp Suite

## 1 What it is
Intercepting proxy and toolkit for manual and automated web application security testing. Kind: gui.

## 2 Gate view
- A GUI or daemon acts outside any Bash command, so the gate never sees the action (snapshot: unclassified, gui-or-daemon).
- Highest mode: default use, INTRUSIVE. Planning tier: INTRUSIVE, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: accepted-blind. No Bash rule can express it (GP-05).

## 3 Data and legal risk
- Proxy captures client traffic, sessions and credentials in project files; out-of-band features may use a vendor-hosted service (not confirmed on page: unknown); AI features may send data to third parties (unknown).
- Intercepting traffic of real users is interception; test only own test accounts in scope.
- Licence: commercial (terms). Supply chain: Official PortSwigger downloads only; paid licence needs Hood's own words.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (INTRUSIVE, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Web server and WAF logs: high-rate parameterised requests with scanner-style payload variety. Application logs: repeated requests altering one parameter with sequential values. Proxy and TLS inspection: unusual client fingerprint from a testing workstation.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2 to L3: request and response history, project files.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
