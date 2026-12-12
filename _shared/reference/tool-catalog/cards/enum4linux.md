---
name: enum4linux (original Perl script; enum4linux-ng is the active rewrite)
slug: enum4linux
category: Scanning & Enumeration
class: active-host-and-service-discovery
also_listed: none
tool_kind: cli
upstream: GitHub cddmp/enum4linux-ng
licence: GPL-3.0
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
detection_opportunity: Windows security logs: bursts of anonymous or null-session SMB logons from one source.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# enum4linux - enum4linux (original Perl script; enum4linux-ng is the active rewrite)

## 1 What it is
Enumerates SMB and Windows host information: users, shares, groups, password policy via Samba tools. Kind: cli.

## 2 Gate view
- The gate parses this binary and applies its tier (snapshot: ACTIVE, classified).
- Names the gate knows: enum4linux, enum4linux-ng. Any other name falls through to normal permissions.
- Highest mode: default use, ACTIVE. Planning tier: ACTIVE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- Collects usernames and share names (personal data of client staff); any supplied credentials must be handled as client secrets.
- Null-session enumeration of hosts outside scope is unauthorised access.
- Licence: GPL-3.0 (copyleft). Supply chain: Packaged in Kali and Debian-family distros (INFERRED); original is an old Perl script that wraps Samba client tools.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (ACTIVE, target-host). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Windows security logs: bursts of anonymous or null-session SMB logons from one source. SMB and RPC server logs: rapid sequence of share, user and policy queries. Network IDS: SMB enumeration patterns from a single host.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: host, port and service lists; some tools write a structured format a digest can read.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
