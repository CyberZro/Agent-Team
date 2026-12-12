---
name: Searchsploit
slug: searchsploit
category: Exploitation
class: exploit-reference-and-wordlist-data
also_listed: none
tool_kind: cli
upstream: GitLab exploit-database/exploitdb
licence: GPL-2.0-only
licence_class: copyleft
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: unclassified-binary
proposed_tier: OFFLINE
effective_tier: OFFLINE
modes: default use = OFFLINE @ none
target_contact: none
stage: 6
planner: bill
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: none-needed
detection_opportunity: Proxy logs: downloads of exploit archive from the internal build host.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# searchsploit - Searchsploit

## 1 What it is
Command-line search of a local copy of the Exploit-DB archive of exploits and shellcode. Kind: cli.

## 2 Gate view
- The gate does not know this binary, so a call falls through to normal permissions (snapshot: unclassified, unclassified-binary).
- Highest mode: default use, OFFLINE. Planning tier: OFFLINE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- None if run offline; do not paste client hostnames into public Exploit-DB web search.
- Archive holds live exploit code; handling policy needed. Reading entries is fine, running them is not.
- Licence: GPL-2.0-only (copyleft). Supply chain: Official GitLab repository; also packaged in Kali (INFERRED). No sourced lookalike found.

## 4 Planner use
- Planner: bill. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (OFFLINE, none). Stage 6.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Proxy logs: downloads of exploit archive from the internal build host. Endpoint: exploit source files written to disk on non-research machines.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L0 to L1: reference entries; wordlists are data, never evidence.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
