---
name: Dirsearch
slug: dirsearch
category: Web Application Testing
class: web-content-and-parameter-discovery
also_listed: none
tool_kind: cli
upstream: GitHub maurosoria/dirsearch
licence: GPL-2.0-only
licence_class: copyleft
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: ACTIVE
gate_visibility: interpreter-wrapped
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
detection_opportunity: Web logs: sequential path guessing with many 404s.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# dirsearch - Dirsearch

## 1 What it is
Web path and file brute-forcer using wordlists, with extension and recursion options. Kind: cli.

## 2 Gate view
- The tool runs through an interpreter, so the gate sees only the interpreter and asks a human every time (snapshot: ACTIVE, interpreter-wrapped).
- Highest mode: default use, ACTIVE. Planning tier: ACTIVE, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: none needed.

## 3 Data and legal risk
- Results are client data; keep local.
- Same as other content discovery tools.
- Licence: GPL-2.0-only (copyleft). Supply chain: Python package or source checkout; pin version and hash before admission.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (ACTIVE, target-host). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Web logs: sequential path guessing with many 404s. WAF: tool-typical user agent and extension patterns. Rate anomalies from a single source.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1 to L2: path and parameter hit lists.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
