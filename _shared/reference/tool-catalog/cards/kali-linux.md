---
name: Kali Linux
slug: kali-linux
category: Practice Labs
class: platform-and-training
also_listed: none
tool_kind: operating-system
upstream: distribution (Kali Linux, OffSec)
licence: distribution-mix
licence_class: custom
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: not-executable
proposed_tier: NONE
effective_tier: NONE
modes: default use = NONE @ none
target_contact: none
stage: 5
planner: none
executor: none
agent_exec: none
state: catalogued
bars: none
gate_proposal: none-needed
detection_opportunity: Kali default host names or user agents on the network.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# kali-linux - Kali Linux

## 1 What it is
Debian-based penetration testing distribution maintained by OffSec; bundles many security tools. Kind: operating-system.

## 2 Gate view
- It is data, a format or an operating system, not a command (snapshot: unclassified, not-executable).
- Highest mode: default use, NONE. Planning tier: NONE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- Depends on what is run inside it.
- Bundled tools include intrusive ones; authorization rules apply to each.
- Licence: distribution-mix (custom). Supply chain: Official: the official site Get Kali page; verify checksums and signatures (guidance not read on this page, UNVERIFIED).

## 4 Planner use
- No agent plans this tool: it is reference material that anyone may read.
- Modes: default use (NONE, none). Stage 5.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Kali default host names or user agents on the network. Unexpected Kali hosts on the corporate segment.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: none for an engagement: training only, never client data.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
