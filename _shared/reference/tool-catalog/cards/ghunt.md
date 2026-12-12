---
name: GHunt
slug: ghunt
category: OSINT
class: people-and-account-osint
also_listed: none
tool_kind: cli
upstream: GitHub mxrch/GHunt
licence: AGPL-3.0
licence_class: copyleft
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: unclassified-binary
proposed_tier: HUMAN_ONLY
effective_tier: HUMAN_ONLY
modes: account lookup = HUMAN_ONLY @ people
target_contact: people
stage: 3
planner: none
executor: human-operator
agent_exec: none
state: blocked
bars: personal-data, third-party-egress
gate_proposal: GP-01
detection_opportunity: Google-side account activity from an unusual client; visible to the account owner of the cookies.
decision: PACK-53
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# ghunt - GHunt

## 1 What it is
Offensive Google OSINT framework that investigates Google accounts and related Google services. Kind: cli.

## 2 Gate view
- The gate does not know this binary, so a call falls through to normal permissions (snapshot: unclassified, unclassified-binary).
- Highest mode: account lookup, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: GP-01 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Real Google session cookies stored locally; queries tied to the operator's account; personal data of the subject.
- Using a logged-in account for profiling may breach platform terms and privacy law.
- Licence: AGPL-3.0 (copyleft). Supply chain: a Python package or the repository; a companion browser extension is used for login (supply-chain surface). No documented lookalike read.
- It processes data about real people: R13 handling applies.
- Client identifiers can leave to a third party: an external send under R2 (PACK-58).

## 4 Planner use
- No agent plans this tool until Hood decides PACK-53.
- Modes: account lookup (HUMAN_ONLY, people). Stage 3.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Google-side account activity from an unusual client; visible to the account owner of the cookies. Egress from an analyst host to Google endpoints at scripted rates. Cookie material present on analyst disks (hygiene check).
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1: account hits about real people (personal data).
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
