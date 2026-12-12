---
name: Social-Engineer Toolkit (SET)
slug: social-engineer-toolkit
category: Social Engineering
class: social-engineering-and-phishing-platform
also_listed: none
tool_kind: framework
upstream: GitHub trustedsec/social-engineer-toolkit
licence: BSD-style-custom
licence_class: custom
maintenance: active
gate_snapshot: 2026-12-10 research-run parse; live gate wins; gate file hash not recorded
gate_live_tier: unclassified
gate_visibility: interpreter-wrapped
proposed_tier: HUMAN_ONLY
effective_tier: HUMAN_ONLY
modes: default use = HUMAN_ONLY @ people
target_contact: people
stage: 5
planner: none
executor: human-operator
agent_exec: none
state: blocked
bars: personal-data, client-credentials
gate_proposal: GP-03
detection_opportunity: Mail gateway alerts on cloned-site links and newly registered lookalike domains.
decision: PACK-53
framework_ids: unverified - needs source
id_source: none
claims: unverified
reviewed: 2026-12-10
---
# social-engineer-toolkit - Social-Engineer Toolkit (SET)

## 1 What it is
Framework of guided social-engineering attack vectors for authorised user-awareness assessments. Kind: framework.

## 2 Gate view
- The tool runs through an interpreter, so the gate sees only the interpreter and asks a human every time (snapshot: unclassified, interpreter-wrapped).
- Highest mode: default use, HUMAN_ONLY. Planning tier: HUMAN_ONLY, never below the gate.
- The gate gives this step no protection. Controls are procedural: a human operator runs it, each plan line cites an RoE clause and says gate_blind yes, and the run goes in the tool-use register, which is detective and self-reported, not a wall.
- Gate proposal: GP-03 in setup/gate-proposals/gate-table-additions.md.

## 3 Data and legal risk
- Harvested credentials and personal data of client staff.
- Phishing real staff requires explicit written consent, HR and legal coordination.
- Licence: BSD-style-custom (custom). Supply chain: Official: TrustedSec GitHub. Lookalikes unverified.
- It processes data about real people: R13 handling applies.
- It handles real client credential material: R6, R13 and R16 apply (PACK-63).

## 4 Planner use
- No agent plans this tool until Hood decides PACK-53.
- Modes: default use (HUMAN_ONLY, people). Stage 5.
- Any mode with contact stays blocked while R-2026-014 stands, and then needs a signed RoE and Hood's own message id.

## 5 Detection and purple pairing
- Leads from the research run (unverified, untrusted-derived, never a rule source): Mail gateway alerts on cloned-site links and newly registered lookalike domains. Web proxy logs of credential posts to unknown hosts. User-reported phishing.
- Question for Bill: which telemetry would show this, and is there a DET record keyed on this slug?

## 6 Evidence and output
- Expected output: L2: campaign results about real people (personal data).
- Raw output goes to the engagement evidence folder and is hashed before any summary; a summary is never evidence.

## 7 Does not authorise
This card authorises no install, run, contact, scope entry or spend. Approval is only a signed RoE plus Hood's own chat message id.
