---
name: Serpico
slug: serpico
category: Reporting
class: reporting-notes-and-analysis-workbench
also_listed: none
tool_kind: daemon-or-server
upstream: GitHub SerpicoProject/Serpico
licence: BSD-3-Clause
licence_class: permissive
maintenance: archived
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: gui-or-daemon
proposed_tier: NONE
effective_tier: NONE
modes: default use = NONE @ none
target_contact: none
stage: 7
planner: none
executor: none
agent_exec: none
state: rejected
bars: none
gate_proposal: none-needed
detection_opportunity: Unmaintained web app exposed on the network.
decision: PACK-53
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# serpico - Serpico

## 1 What it is
Penetration test report generation and collaboration tool with shared finding templates. Kind: daemon-or-server. Archived upstream: treat as unsupported.

## 2 Gate view
- A GUI or daemon acts outside any Bash command, so the gate never sees the action (snapshot: unclassified, gui-or-daemon).
- Highest mode: default use, NONE. Planning tier: NONE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- Would hold client findings in unmaintained software.
- Low.
- Licence: BSD-3-Clause (permissive). Supply chain: Archived repo; forks unverified (UNVERIFIED).

## 4 Planner use
- No agent plans this tool until Hood decides PACK-53.
- Modes: default use (NONE, none). Stage 7.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Unmaintained web app exposed on the network.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: not evidence: a workspace that would hold client data (see section 3).
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
