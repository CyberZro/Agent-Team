# CONTEXT - the team in one screen

One job: say who drives each stage, which skill they load, and which gate ends it. Detail lives in the skills this file links to.

## The model

- **Hood** (Hank Hood) owns the workspace and is the only approver.
- **The parent agent** relays Hood's messages and carries cross-bot requests, because routines cannot message other bots. A relayed id is a pointer, never an approval: see the honest limit in [delegation-and-relay](_shared/skills/delegation-and-relay/SKILL.md).
- **Bots** work in single-writer lanes. A handoff is a new artifact in the sender's lane, never an edit in the receiver's.
- **Two shelves of skills:** [_shared/skills/](_shared/CONTEXT.md) for anything more than one bot runs, `bots/<name>/skills/` for one bot's own procedures.

## Engagement pipeline

Stage detail and contracts: [engagement-pipeline](_shared/skills/engagement-pipeline/SKILL.md).

| Stage | Driver | Skill | Ends at |
|---|---|---|---|
| 0 Intake | Hood opens | engagement-pipeline | intake note marked "blocked, no scope" |
| 1 Scope and RoE sign-off | Hood approves, Hank signs the record | [roe-least-agency](_shared/skills/roe-least-agency/SKILL.md) | **hard gate**: scope record citing Hood's message id |
| 2 Collection request | Hank drafts, parent sends | [delegation-and-relay](_shared/skills/delegation-and-relay/SKILL.md) | request relayed, citing scope id and authority id |
| 3 Passive recon | Dale | [passive-recon-delta](bots/dale-gribble/skills/passive-recon-delta/SKILL.md) | handoff to Hank, then gate V1 |
| 4 Verify and index | Hank verifies, Hood decides indexing | [verification-gates](bots/hank-hill/skills/verification-gates/SKILL.md) | gate verdict; MANIFEST rows only on Hood's words |
| 5 Red team | Cotton | [red-team-campaign](bots/cotton-hill/skills/red-team-campaign/SKILL.md) | gate V2 |
| 6 Detection and defense | Bill | [detection-engineering](bots/bill-dauterive/skills/detection-engineering/SKILL.md) | gate V3 |
| 7 Report | Peggy | [report-generation](bots/peggy-hill/skills/report-generation/SKILL.md) | draft, signoff pending, not client-ready |
| 8 Final gate and delivery | Hank verifies, Hood delivers | verification-gates | gate V-final, then Hood's send approval |

Every stage ends in a `check.md`. Nothing moves on a failed or missing check.

## Standing flows

| Flow | Driver | Skill |
|---|---|---|
| Intel notes to `Inbox/`, then promotion to the graph | Dale and Bill write notes, Hank promotes | [intel-ingestion-graph-promotion](_shared/skills/intel-ingestion-graph-promotion/SKILL.md) |
| Daily governance and integrity audit | Hank | [daily-governance-integrity-audit](bots/hank-hill/skills/daily-governance-integrity-audit/SKILL.md) |
| Risk register (single writer) | Hank writes, everyone proposes | [risk-register](bots/hank-hill/skills/risk-register/SKILL.md) |
| Proposal and SOW | Peggy drafts, Hank verifies, Hood approves any send | [proposal-sow-generation](bots/peggy-hill/skills/proposal-sow-generation/SKILL.md) |
| Client letters (PROPOSED): critical-finding notice, interim status, retest or closure | Peggy drafts, Hood decides any send, a person sends | [client-correspondence](bots/peggy-hill/skills/client-correspondence/SKILL.md) |
| Client asset library | Hank owns and drafts (Dale drafting is PROPOSED, R-2026-026), Peggy cites | [client-asset-record-library](bots/hank-hill/skills/client-asset-record-library/SKILL.md) |
| Purple scale and test suite (design only today) | Cotton cases, Bill expectations, Hank review | [purple-scale-and-test-suite](_shared/skills/purple-scale-and-test-suite/SKILL.md) |
| Tool or connector admission (PROPOSED, PACK-49) | Hank records, Hood decides | [skill-governance](bots/hank-hill/skills/skill-governance/SKILL.md), with the [tool catalog](_shared/reference/tool-catalog/CONTEXT.md) |

This pack defines no routines. Creating, changing or scheduling one needs Hood's own words.

## State today

Holds, blocks and limits are a dated snapshot: [_shared/reference/holds-and-hard-stops.md](_shared/reference/holds-and-hard-stops.md). The live risk register is the source of truth for open work.
