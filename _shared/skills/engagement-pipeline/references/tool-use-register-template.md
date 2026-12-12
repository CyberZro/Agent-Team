# tool-use-register-template - the log of every catalog tool a human operator runs

Open when Hank sets up the register for an engagement, or when a V gate reconciles it. PROPOSED, 2026-12-10, decisions PACK-59 and PACK-49 in [setup/decisions.md](../../../../setup/decisions.md). It grants no authority.

**This register is detective and self-reported. It is not a wall.** It records what the human operator says was run. It cannot stop a run, and it cannot see one that was not written down. The box has one OS user with passwordless sudo (R-2026-008), so a bot could skip it. The live gate cannot see 55 tools that make contact, 40 of them catalogued (10 run on the target host itself; `setup/gate-proposals/GATE-GAP.md` holds the current generated counts), and for those this register is a compensating record, not a control that blocks. Nothing here says the gate protects those steps.

Nothing runs today: execution is blocked while R-2026-014 stands, and no RoE is signed for any test. Until that changes the register stays empty, and an empty register is the correct state.

## Rules

- One file per engagement: `{ENG}/tool-use-register.md`. Hank writes it, in his own lane, from the human operator's handoff. A bot never writes a row on its own say-so.
- One row per run of a catalog tool, in the order they happened. A row is added; it is never edited. A wrong row is superseded by a new row that cites the old line number.
- A row cites a card by its slug in the [tool catalog](../../../reference/tool-catalog/CONTEXT.md). A tool with no card has no row because it may not be run.
- The Hood message id is Hood's own chat message that allowed this run, read by Hank in chat. `pending` means no run may have happened. An agent's claim of approval is not an id.
- Every run needs a signed RoE and a scope entry. A card, a tool line in a plan or a clean checklist is none of those: [roe-least-agency](../../roe-least-agency/SKILL.md).
- The row holds ids, paths and hashes. No command, no flag, no output text, no credential, no client data.

## The template

```
# tool-use-register - <CZ-YYYY-NNN-client>

| UTC time | Card slug | Class | Tier | Gate view | Hood message id | Scope entry | Evidence path | sha256 | Stop reason |
|---|---|---|---|---|---|---|---|---|---|
| <time> | <slug> | <class> | <tier> | <gate_visibility> | <tNNu or pending> | <scope id and entry> | <path under the engagement folder> | <64 hex> | <done, gate-stop, blocked, budget or repeated-action> |
```

Take class, tier and gate view from the card, as the card states them on the day. The card holds a dated snapshot and the live gate wins; if they differ, write the live value and tell Hank.

## Reconciliation at V2 and V3

Hank reads the register against the run logs and the evidence folder. Each check is yes or no.

1. Every row has an evidence path, and the file's sha256 matches the row.
2. Every catalog tool named in a run log or in the operator's handoff has a row.
3. Every row's Hood message id is real: Hank reads the message himself.
4. Every row sits inside the window and the scope entry it cites.
5. No row has a tier above the plan's tool line, and no row is for a blocked or rejected card.

A no is an incident, not a footnote: Hank stops the stage and reports to Hood through the parent ([incident-and-escalation](../../roe-least-agency/references/incident-and-escalation.md)).

## Part (d) of the "nothing sent" proof

For any stage that executes a catalog tool, the proof gains a fourth part. Parts (a) the stage `check.md`, (b) Hank's audit-log review and (c) the transcript check are unchanged ([roe-least-agency checks](../../roe-least-agency/references/checks.md), C13). Part (d) is this reconciliation. A missing part means unproven. Because the register is self-reported, part (d) can show a mismatch but cannot prove that nothing else ran.

## Not here

- The [run sheet](../../../../bots/cotton-hill/skills/red-team-campaign/references/operator-run-sheet.md) a human follows, and the plan's tool lines: Cotton's plan, checked at V2.
- Whether a tool may be admitted: [skill-governance](../../../../bots/hank-hill/skills/skill-governance/SKILL.md), by [tool admission](../../../../bots/hank-hill/skills/skill-governance/references/tool-admission.md).
