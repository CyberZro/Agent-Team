---
name: Subfinder
slug: subfinder
category: Reconnaissance
class: domain-and-org-osint
also_listed: none
tool_kind: cli
upstream: GitHub projectdiscovery/subfinder
licence: MIT
licence_class: permissive
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: PASSIVE
gate_visibility: classified
proposed_tier: PASSIVE
effective_tier: PASSIVE
modes: passive source lookup = PASSIVE @ third-party-only
target_contact: third-party-only
stage: 3
planner: dale
executor: human-operator
agent_exec: none
state: catalogued
bars: third-party-egress
gate_proposal: none-needed
detection_opportunity: Third-party passive-DNS and certificate-log access logs for the client domain.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# subfinder - Subfinder

## 1 What it is
Fast passive subdomain enumeration from many public and keyed sources. Kind: cli.

## 2 Gate view
- The gate parses this binary and applies its tier (snapshot: PASSIVE, classified).
- Names the gate knows: subfinder. Any other name falls through to normal permissions.
- Highest mode: passive source lookup, PASSIVE. Planning tier: PASSIVE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- Client domain sent to many third-party sources; API keys stored in a config file.
- Low. Stay inside named domains.
- Licence: MIT (permissive). Supply chain: a Go toolchain build or release binaries from ProjectDiscovery; install needs Hood's words. No documented lookalike found.
- Client identifiers can leave to a third party: an external send under R2 (PACK-58).

## 4 Planner use
- Planner: dale. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Dale holds no shell and his lookups are on hold (PACK-48): he may name it only as a proposal to Hood through Hank.
- Modes: passive source lookup (PASSIVE, third-party-only). Stage 3.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Third-party passive-DNS and certificate-log access logs for the client domain. If the resolve option is used, bursts of DNS lookups for many subdomains. New hostnames in the client's certificate transparency feed are visible regardless of tool.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: name lists and source records.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
