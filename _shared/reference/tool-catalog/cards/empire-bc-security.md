---
name: Empire
slug: empire-bc-security
category: Exploitation
class: exploit-and-post-exploitation-framework
also_listed: none
tool_kind: framework
upstream: GitHub BC-SECURITY/Empire
licence: BSD-3-Clause
licence_class: permissive
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: gui-or-daemon
proposed_tier: HUMAN_ONLY
effective_tier: HUMAN_ONLY
modes: default use = HUMAN_ONLY @ target-host
target_contact: target-host
stage: 5
planner: cotton
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: accepted-blind
detection_opportunity: EDR: encoded or hidden PowerShell and script block logging events.
decision: none
framework_ids: S0363
id_source: ATT&CK software entry page S0363 (Empire), fetched 2026-12-10 in the verify run
claims: unverified
reviewed: 2026-12-10
---
# empire-bc-security - Empire

## 1 What it is
Post-exploitation and adversary emulation C2 framework with PowerShell, Python and other agents. Kind: framework.

## 2 Gate view
- A GUI or daemon acts outside any Bash command, so the gate never sees the action (snapshot: unclassified, gui-or-daemon).
- Highest mode: default use, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: accepted-blind. No Bash rule can express it (GP-05).

## 3 Data and legal risk
- Holds harvested credentials and host data; C2 state must stay local.
- Implants on client hosts need explicit RoE, cleanup and sandbox plan.
- Licence: BSD-3-Clause (permissive). Supply chain: Use BC-SECURITY repo, not the original EmpireProject. Lookalikes: none sourced.

## 4 Planner use
- Planner: cotton. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (HUMAN_ONLY, target-host). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): EDR: encoded or hidden PowerShell and script block logging events. Network: beaconing to a single host at regular intervals. Process lineage: unusual parents for scripting engines.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2 to L3: session logs and operator transcripts.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
