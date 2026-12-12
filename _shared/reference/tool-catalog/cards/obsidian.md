---
name: Obsidian
slug: obsidian
category: Reporting
class: reporting-notes-and-analysis-workbench
also_listed: none
tool_kind: gui
upstream: vendor product (Obsidian)
licence: proprietary
licence_class: terms
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: gui-or-daemon
proposed_tier: OFFLINE
effective_tier: OFFLINE
modes: default use = OFFLINE @ none
target_contact: none
stage: 7
planner: peggy
executor: human-operator
agent_exec: none
state: catalogued
bars: none
gate_proposal: none-needed
detection_opportunity: Outbound sync traffic from hosts with client vaults.
decision: none
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# obsidian - Obsidian

## 1 What it is
Markdown-based note and knowledge app; free for all purposes; paid Sync and Publish services. Kind: gui.

## 2 Gate view
- A GUI or daemon acts outside any Bash command, so the gate never sees the action (snapshot: unclassified, gui-or-daemon).
- Highest mode: default use, OFFLINE. Planning tier: OFFLINE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- Sync or Publish upload notes to the vendor (external send needing Hood's words). Plugins can read the vault.
- Low.
- Licence: proprietary (terms). Supply chain: Official: obsidian.md. Community plugin store is unreviewed.

## 4 Planner use
- Planner: peggy. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (OFFLINE, none). Stage 7.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Outbound sync traffic from hosts with client vaults. Community plugin installs. Vault files appearing in cloud-synced folders.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: not evidence: a workspace that would hold client data (see section 3).
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
