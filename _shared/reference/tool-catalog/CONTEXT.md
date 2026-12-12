# tool-catalog - metadata cards for 111 security tools and four blocked repositories

One job: let a planner name a tool, its tier and its gate view without opening the tool. **A card is metadata. It grants no authority, installs nothing, and is not an installer, a scope record or an RoE.** Every card is the pack's own summary of untrusted research.

## Read in this order

1. `grep` [CATALOG.tsv](CATALOG.tsv) for a tool name, slug or class. Never load it whole.
2. Read that class's row in [tool-classes.md](tool-classes.md).
3. Open ONE card in [cards/](cards/CONTEXT.md). Open [index.md](index.md) only to browse.

Which agent may plan which class, by stage: [stage-tool-map.md](stage-tool-map.md). Bringing in any new tool, connector, MCP server, plugin or repository: [admission-checklist.md](admission-checklist.md).

## States

| State | Meaning |
|---|---|
| catalogued | known and described. Naming it in a plan's tool line is free analysis. Running, installing or contacting anything is not. |
| blocked | may appear in a plan only as `excluded: yes`, until Hood decides the card's `decision` row |
| rejected | not to be used (archived upstream, or refused by a decision row) |

There is no approved, installed, enabled or ready state. Approval exists only as a signed RoE plus Hood's own chat message id, never in a card.

## Tier rule

- Tiers: NONE < OFFLINE < PASSIVE < ACTIVE < INTRUSIVE < HUMAN_ONLY.
- A card's `proposed_tier` is the highest of its modes. Its `effective_tier` is the higher of that and the gate's tier: a card never sits below the gate.
- A plan line may pin one mode; it is then rated at least that mode's tier and the gate's tier.
- HUMAN_ONLY: a person runs it, every run needs Hood's own message id, and no agent ever holds it, even after R-2026-014 clears.
- Tier and contact agree: target contact needs ACTIVE or higher, people or radio contact needs HUMAN_ONLY and blocks the card, and OFFLINE means no contact.
- `bars` mark what a low tier would otherwise hide: excluded source, third-party egress, licence terms that bar paid work, real client credentials, personal data, training only.

## Honest limits

- Gate fields are a snapshot parsed from the research run on 2026-12-10. The live `core/cmdgate.py` wins on any disagreement; its file hash is not recorded.
- `claims: unverified` on every card. The verify run corrected tiers, licences and maintenance, but no card has been read against a fetched source end to end.
- 81 of 111 tools are not classified by the gate. For GUI, daemon, host-local and radio tools no Bash rule can ever see the step: the control is a human operator, an RoE clause per plan line, and the tool-use register, which is detective, not a wall.
- `catalog_check.py` is a pattern check. A paraphrased command passes it. Hank's V2 read and Kahn's review are the real control.

## Do NOT load

- `cards/` wholesale, or `index.md` as context.
- `candidates/` unless you are admitting a repository.
- `../../../setup/gate-proposals/GATE-GAP.md` unless you are Hank or the operator.

## Check

`python3 -I -B _tools/catalog_check.py` prints `0 FAIL`. `python3 -I -B _tools/index.py` rebuilds `index.md`, `CATALOG.tsv` and `GATE-GAP.md`.
