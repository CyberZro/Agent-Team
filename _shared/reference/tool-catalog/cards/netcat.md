---
name: Netcat (family: Ncat from Nmap, OpenBSD nc, GNU netcat)
slug: netcat
category: Scanning & Enumeration
class: active-host-and-service-discovery
also_listed: none
tool_kind: cli
upstream: Ncat, part of the Nmap project (other netcat variants have other homes)
licence: NPSL-0.95
licence_class: custom
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: ACTIVE
gate_visibility: classified
proposed_tier: HUMAN_ONLY
effective_tier: HUMAN_ONLY
modes: plain connect = ACTIVE @ target-host; listener, relay or shell binding = HUMAN_ONLY @ target-host
target_contact: target-host
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: GP-12
detection_opportunity: EDR: process start of a netcat binary, especially with listener or exec options.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# netcat - Netcat (family: Ncat from Nmap, OpenBSD nc, GNU netcat)

## 1 What it is
General TCP and UDP connection and listener tool for banner checks, transfers and relays. Kind: cli.

## 2 Gate view
- The gate parses this binary and applies its tier (snapshot: ACTIVE, classified).
- Names the gate knows: nc, ncat, netcat. Any other name falls through to normal permissions.
- Highest mode: listener, relay or shell binding, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- Gate proposal: GP-12 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Can move client data to arbitrary hosts; any file transfer is a potential exfiltration path.
- Bind or reverse shells on a target execute access beyond scoped testing unless RoE explicitly allows.
- Licence: NPSL-0.95 (custom). Supply chain: Several unrelated implementations share the name; pin which one is admitted. Lookalike claims not verified.
- The verify run searched the whole ATT&CK software index and found no entry for this tool.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: plain connect (ACTIVE, target-host); listener, relay or shell binding (HUMAN_ONLY, target-host). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): EDR: process start of a netcat binary, especially with listener or exec options. Network: long-lived connections on unusual ports with raw unencrypted streams. Firewall: outbound connections from servers to unfamiliar hosts on high ports.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: host, port and service lists; some tools write a structured format a digest can read.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
