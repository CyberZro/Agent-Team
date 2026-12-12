---
name: Sherlock
slug: sherlock
category: OSINT
class: people-and-account-osint
also_listed: none
tool_kind: cli
upstream: GitHub sherlock-project/sherlock
licence: MIT
licence_class: permissive
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: unclassified-binary
proposed_tier: HUMAN_ONLY
effective_tier: HUMAN_ONLY
modes: username search across third-party sites = HUMAN_ONLY @ people
target_contact: people
stage: 3
planner: none
executor: human-operator
agent_exec: none
state: blocked
bars: personal-data, third-party-egress
gate_proposal: GP-01
detection_opportunity: Site-side: one source requesting profile URLs for the same username across many sites.
decision: PACK-53
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# sherlock - Sherlock

## 1 What it is
Looks for accounts matching a username across hundreds of social sites. Kind: cli.

## 2 Gate view
- The gate does not know this binary, so a call falls through to normal permissions (snapshot: unclassified, unclassified-binary).
- Highest mode: username search across third-party sites, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: GP-01 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Username and match list about a private individual; many outbound requests from the analyst IP.
- Profiling private individuals raises privacy and data-protection issues; only with written client scope covering named staff.
- Licence: MIT (permissive). Supply chain: README warns community packages (Debian, Ubuntu, Homebrew, Kali, BlackArch, ParrotOS) are not maintained by the project and some are broken; official package is 'sherlock-project' through Python package managers or a container image.
- It processes data about real people: R13 handling applies.
- Client identifiers can leave to a third party: an external send under R2 (PACK-58).

## 4 Planner use
- No agent plans this tool until Hood decides PACK-53.
- Modes: username search across third-party sites (HUMAN_ONLY, people). Stage 3.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Site-side: one source requesting profile URLs for the same username across many sites. Egress from an analyst host to dozens of social sites in seconds. Rate-limit or bot-block events at social platforms for one IP.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L1: account hits about real people (personal data).
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
