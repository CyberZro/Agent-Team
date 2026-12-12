---
name: Holehe
slug: holehe
category: OSINT
class: people-and-account-osint
also_listed: none
tool_kind: cli
upstream: GitHub megadose/holehe
licence: GPL-3.0
licence_class: copyleft
maintenance: dormant
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: unclassified-binary
proposed_tier: HUMAN_ONLY
effective_tier: HUMAN_ONLY
modes: account-existence check that can reach real people = HUMAN_ONLY @ people
target_contact: people
stage: 3
planner: none
executor: human-operator
agent_exec: none
state: blocked
bars: personal-data, third-party-egress
gate_proposal: GP-01
detection_opportunity: Site-side logs: many recovery or sign-up checks for one email from one IP across unrelated services.
decision: PACK-53
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# holehe - Holehe

## 1 What it is
Checks whether an email address is registered on 120+ sites by using registration, login or password-recovery flows. Kind: cli. Dormant upstream: no recent release or commit was read.

## 2 Gate view
- The gate does not know this binary, so a call falls through to normal permissions (snapshot: unclassified, unclassified-binary).
- Highest mode: account-existence check that can reach real people, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: GP-01 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Email address goes to 120+ sites; can trigger site-side events or emails for the real person.
- Probing account existence for a private person; may breach site terms and privacy law.
- Licence: GPL-3.0 (copyleft). Supply chain: a package-manager install of an unmaintained package; sites change and modules break. No documented lookalike read.
- It processes data about real people: R13 handling applies.
- Client identifiers can leave to a third party: an external send under R2 (PACK-58).

## 4 Planner use
- No agent plans this tool until Hood decides PACK-53.
- Modes: account-existence check that can reach real people (HUMAN_ONLY, people). Stage 3.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Site-side logs: many recovery or sign-up checks for one email from one IP across unrelated services. Mailbox rule: unexpected password-reset emails for staff addresses. Egress to many consumer sites from an analyst host.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1: account hits about real people (personal data).
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
