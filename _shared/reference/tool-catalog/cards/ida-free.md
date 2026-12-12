---
name: IDA Free
slug: ida-free
category: Reverse Engineering
class: reverse-engineering
also_listed: none
tool_kind: gui
upstream: vendor product (Hex-Rays)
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
stage: 6
planner: bill
executor: human-operator
agent_exec: none
state: catalogued
bars: non-commercial-licence
gate_proposal: none-needed
detection_opportunity: Egress from analysis machines to the vendor decompiler service.
decision: PACK-62
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# ida-free - IDA Free

## 1 What it is
Free edition of the IDA disassembler and debugger from Hex-Rays; non-commercial use only; decompiler is cloud-only. Kind: gui.

## 2 Gate view
- A GUI or daemon acts outside any Bash command, so the gate never sees the action (snapshot: unclassified, gui-or-daemon).
- Highest mode: default use, OFFLINE. Planning tier: OFFLINE, never below the gate.
- Gate proposal: none needed.

## 3 Data and legal risk
- Cloud-only decompiler: client binary content goes to Hex-Rays servers; page does not state handling or retention. That is an external send needing Hood's words.
- Commercial use prohibited by the free licence; paid consultancy work would breach it.
- Licence: proprietary (terms). Supply chain: Official: the official site; beware cracked or repackaged copies (UNVERIFIED, no source read).
- The free tier bars paid client work; a paid licence is a spend decision for Hood (PACK-62).

## 4 Planner use
- Planner: bill. A plan may name it only in a tool line (slug, mode, tier, evidence, detect), never as a command, flag, payload or target string.
- Modes: default use (OFFLINE, none). Stage 6.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Egress from analysis machines to the vendor decompiler service. Installation of commercially restricted software on company hosts.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2 to L3: analysis databases and notes about a supplied file.
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
