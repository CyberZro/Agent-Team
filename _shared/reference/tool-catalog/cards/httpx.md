---
name: httpx
slug: httpx
category: Reconnaissance
class: active-host-and-service-discovery
also_listed: none
tool_kind: cli
upstream: GitHub projectdiscovery/httpx
licence: MIT
licence_class: permissive
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: ACTIVE
gate_visibility: classified
proposed_tier: ACTIVE
effective_tier: ACTIVE
modes: default use = ACTIVE @ target-network
target_contact: target-network
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: none-needed
detection_opportunity: Web logs showing many hosts or paths hit once each with a Go client user agent (default agent not verified).
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# httpx - httpx

## 1 What it is
ProjectDiscovery HTTP toolkit that probes lists of hosts for status, titles, technologies and other web details. Kind: cli.

## 2 Gate view
- The gate parses this binary and applies its tier (snapshot: ACTIVE, classified).
- Names the gate knows: httpx. Any other name falls through to normal permissions.
- Highest mode: default use, ACTIVE. Planning tier: ACTIVE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- Low locally; results list client assets.
- Needs RoE naming the hosts.
- Licence: MIT (permissive). Supply chain: a Go toolchain build or release binary. Confusion with a same-named Python package is plausible (UNVERIFIED, page did not mention it); verify the binary's origin and hash.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (ACTIVE, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Web logs showing many hosts or paths hit once each with a Go client user agent (default agent not verified). Access to default or admin pages across many virtual hosts from one source. TLS handshakes with unusual client fingerprints.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: host, port and service lists; some tools write a structured format a digest can read.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
