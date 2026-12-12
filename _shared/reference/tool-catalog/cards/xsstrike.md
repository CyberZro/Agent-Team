---
name: XSStrike
slug: xsstrike
category: Web Application Testing
class: web-proxy-and-injection-testing
also_listed: none
tool_kind: cli
upstream: GitHub s0md3v/XSStrike
licence: GPL-3.0
licence_class: copyleft
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: interpreter-wrapped
proposed_tier: INTRUSIVE
effective_tier: INTRUSIVE
modes: default use = INTRUSIVE @ target-host
target_contact: target-host
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: GP-03
detection_opportunity: WAF: script-injection patterns across many parameters.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# xsstrike - XSStrike

## 1 What it is
Cross-site scripting scanner that fuzzes parameters and generates context-aware test inputs. Kind: cli.

## 2 Gate view
- The tool runs through an interpreter, so the gate sees only the interpreter and asks a human every time (snapshot: unclassified, interpreter-wrapped).
- Highest mode: default use, INTRUSIVE. Planning tier: INTRUSIVE, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: GP-03 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Payload results can store content on the target; findings are client data.
- Stored injection can affect real users of the site; only on test environments or with explicit RoE.
- Licence: GPL-3.0 (copyleft). Supply chain: Source checkout with Python requirements; no official package seen; pin commit and hash.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (INTRUSIVE, target-host). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): WAF: script-injection patterns across many parameters. Application logs: encoded markup in request parameters from one source. Browser or CSP reports: unexpected script execution attempts.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2 to L3: request and response history, project files.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
