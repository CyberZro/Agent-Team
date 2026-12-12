---
name: Amass
slug: amass
category: Reconnaissance
class: domain-and-org-osint
also_listed: none
tool_kind: cli
upstream: GitHub owasp-amass/amass
licence: Apache-2.0
licence_class: permissive
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: ACTIVE
gate_visibility: classified
proposed_tier: ACTIVE
effective_tier: ACTIVE
modes: passive enumeration = PASSIVE @ third-party-only; active enumeration = ACTIVE @ target-network
target_contact: target-network
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: none-needed
detection_opportunity: Large volumes of DNS queries and guessed-name lookups against the target's name servers from one source.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# amass - Amass

## 1 What it is
OWASP project for attack-surface mapping and external asset discovery using open sources and active reconnaissance. Kind: cli.

## 2 Gate view
- The gate parses this binary and applies its tier (snapshot: ACTIVE, classified).
- Names the gate knows: amass. Any other name falls through to normal permissions.
- Highest mode: active enumeration, ACTIVE. Planning tier: ACTIVE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- Target names sent to data sources; keyed sources hold API keys; asset graph holds client data locally.
- Active DNS and probing needs a signed RoE naming the domains.
- Licence: Apache-2.0 (permissive). Supply chain: Official GitHub release binaries or a Go toolchain build; install needs Hood's words. No documented lookalike found.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: passive enumeration (PASSIVE, third-party-only); active enumeration (ACTIVE, target-network). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Large volumes of DNS queries and guessed-name lookups against the target's name servers from one source. Certificate-log and passive-DNS lookups for the client domain (third-party visibility). New TLS handshakes or web requests across many subdomains in a short window.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: name lists and source records.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
