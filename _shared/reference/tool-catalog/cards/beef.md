---
name: BeEF
slug: beef
category: Exploitation
class: web-proxy-and-injection-testing
also_listed: none
tool_kind: daemon-or-server
upstream: GitHub beefproject/beef
licence: GPL-2.0
licence_class: copyleft
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: gui-or-daemon
proposed_tier: HUMAN_ONLY
effective_tier: HUMAN_ONLY
modes: default use = HUMAN_ONLY @ people
target_contact: people
stage: 5
planner: none
executor: human-operator
agent_exec: none
state: blocked
bars: personal-data
gate_proposal: accepted-blind
detection_opportunity: Web proxy: scripts loaded from unexpected internal hosts.
decision: PACK-53
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# beef - BeEF

## 1 What it is
Browser Exploitation Framework: hooks victim browsers and controls them from a web console. Kind: daemon-or-server.

## 2 Gate view
- A GUI or daemon acts outside any Bash command, so the gate never sees the action (snapshot: unclassified, gui-or-daemon).
- Highest mode: default use, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: accepted-blind. No Bash rule can express it (GP-05).

## 3 Data and legal risk
- Captures browser data, cookies, internal network info of hooked users.
- Hooking real staff browsers is intrusive against people; needs explicit RoE naming users and Hood approval.
- Licence: GPL-2.0 (copyleft). Supply chain: Official GitHub repository. No sourced lookalike found.
- It processes data about real people: R13 handling applies.

## 4 Planner use
- No agent plans this tool until Hood decides PACK-53.
- Modes: default use (HUMAN_ONLY, people). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Web proxy: scripts loaded from unexpected internal hosts. Browser or EDR: persistent polling requests to a single odd host. Content security policy violation reports.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2 to L3: request and response history, project files.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
