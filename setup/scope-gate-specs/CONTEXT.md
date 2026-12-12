# scope-gate-specs - proposed role specs for the CyberZro scope gate

One job: hold one proposed role spec per agent, in the shape the existing scope gate reads, so the operator can give each agent an explicit ceiling.

## Why this exists

The existing CyberZro Claude Code plugin enforces a scope gate with a hook on every tool call. It looks up a subagent's ceiling by name and gives any name it does not know the PASSIVE ceiling. The eight agents in this pack are unknown to it, so today they all run at PASSIVE: no active or intrusive step is possible, and passive lookups are audited. That is a safe default and needs no change.

These files make the ceilings explicit and, for three agents (Cotton, Kahn, Boomhauer), tighter than the default. None is looser.

How the gate orders them (read from its code: `core/schemas.py` `AUTHORITY_CEILING`, `core/cmdgate.py` `ceiling = min(cap, max_tier)`, deny when `tier > ceiling`):

| `authority` | Highest tier it may propose | Compared with today's PASSIVE default |
|---|---|---|
| `read_only` | none: every network action is denied, passive lookups included | tighter |
| `analysis` | PASSIVE | the same |
| `active_gated` | INTRUSIVE, capped by `max_tier`; each step above PASSIVE asks a human | looser |
| `human_only` | HUMAN_ONLY, the top tier: the widest ceiling, not the strictest | looser |

## The roster generator's rules

The gate's roles are generated from a roster module by `tools/gen_roster.py`, and its `check()` refuses to generate a role that breaks any of three rules (read with the Read tool, 2026-12-10, lines 104-111):

1. `read_only` and `human_only` roles must not get `Bash`.
2. A passive RedZro role (`max_tier: passive`, `division: red`) must not get `Bash`.
3. Only `.director` and `.lead` roles may hold `Agent`.

A spec here that broke one would stop the regeneration, so `validate.py` mirrors the three rules as G03. This is why Bobby and Peggy are `analysis`, not `read_only`: they hash their own writes with `Bash` (integrity-records), and `analysis` with `max_tier: passive` is exactly the PASSIVE ceiling they have today. It is why Cotton and Dale hold no `Bash`: Hank hashes their files and runs their check scripts at his gate. Decision PACK-48 records the choice and the alternative.

`human_only` reads like the strict choice and is the opposite. The live plugin gives it to three plan-only roles (exploit planner, post-exploitation, social). Those hold no shell or web tool, so the wide ceiling never comes into play. An agent with `Bash` and `human_only` could send active and intrusive commands to the human prompt. No spec here uses it.

## What `validate.py` checks here

- **G01, the spec loads and names its agent.**
  - Every agent has `<slug>.yaml`, and every `*.yaml` names a folder `bots/<slug>/`. An orphan spec FAILs, because it would still give a ceiling to whatever subagent carries its `claude_name`. Any other file here except this CONTEXT.md is a WARN.
  - The gate's loader requires `name`, `division`, `authority` and `max_tier` (`core/registry.py`, `load_role_specs`). Without one, the hook denies every tool call. The pack also requires `claude_name`, `model` and `tools`. `division` is `core`, `red` or `blue`. No two specs share a `name` or a `claude_name`.
  - **`name` is the folder name, with no division prefix** (R2-N1, VERIFIED from the plugin's code on 2026-12-10). The gate keys each ceiling by `claude_name` (`core/cmdgate.py` line 165). The roster generator writes `claude_name` itself, as `name` with `.` changed to `-` (`tools/gen_roster.py` line 87, `tools/roster.py` line 465). The earlier `red.cotton-hill` would have regenerated as `red-cotton-hill`. Cotton arrives as `cotton-hill`, so the gate would have found no entry and applied the PASSIVE fallback (`cmdgate.py` line 173). The three `read_only` agents would have lost their "no network tier" ceiling with no error. The live roles keep a `<division>.` prefix in `name` because their subagent files are generated under that same derived name. Ours are not.
- **G02, no silent widening.** A spec whose effective ceiling is wider than PASSIVE FAILs. The one exception is a spec that records `hood_approval: <one Hood message id>` (ASCII, for example `t45u`). That spec gets a WARN, never a PASS, because an id in a file is a claim that a person must check in chat. A `hood_approval` on a spec that does not widen is also a WARN: remove it.
- **G03, the roster generator would accept the role.** The three rules below are checked against the spec's `tools` and against the agent's `AGENT.md` `tools`.

## What is here

| File | Agent | Authority | Why |
|---|---|---|---|
| `hank-hill.yaml` | hank-hill | analysis | governance and verification; never touches a target |
| `dale-gribble.yaml` | dale-gribble | analysis | passive recon only; no Bash (rule 2) |
| `cotton-hill.yaml` | cotton-hill | read_only | writes plans a human approves and runs; no network tier, no Bash |
| `bill-dauterive.yaml` | bill-dauterive | analysis | drafts detections; no deploy |
| `peggy-hill.yaml` | peggy-hill | analysis | drafts reports; holds Bash to hash her writes (rule 1); her record forbids lookups |
| `bobby.yaml` | bobby | analysis | reads status; holds Bash to hash his writes (rule 1); his record forbids lookups |
| `kahn.yaml` | kahn | read_only | reviews; no lookups |
| `boomhauer.yaml` | boomhauer | read_only | reads quarantined files; no lookups |

## Limits of these files

- They are **proposals**. Nothing reads them from this folder.
- The gate's own role files say they are generated from a roster module in the plugin. The right way to apply a spec is to add the role to that roster and regenerate, not to copy a file in. That is a change to the gate, a setting, so it needs Hood's own words (decision PACK-12). The operator makes it once Hood has approved.
- `authority: read_only` is in live use: `bluezro-scribe`, `core-knowledge` and `redzro-scribe` carry it (OBSERVED in the plugin's `config/agents/`, 2026-12-09), and none of the three holds `Bash`. The gate's code maps it to no network tier at all. Where an agent here holds no `Bash`, do not replace `read_only` with `analysis`: that would loosen it from no network to passive lookups.
- `tools` in a spec must match the `tools:` line of the agent's `AGENT.md`. The `AGENT.md` is the home; if they differ, it wins.

## Inputs

- Reference (every run): `../../bots/_index.md`

Do NOT load: the gate's own configuration. This folder never writes to it.

## Process

1. Compare each spec's `authority` and `tools` with the generated roster in `bots/_index.md`, and run `python3 -I -B _tools/validate.py`: G03 must pass, or the gate's own regeneration will refuse the spec.
2. Gate: Hood approves the change in his own words (PACK-12). Then the operator adds the roles to the gate's roster in their own terminal and regenerates, citing that message id.
3. The operator runs the gate's own verify command.

## Outputs

- none from this folder. The change lands in the gate plugin, made by the operator.

## Check

- Before applying: for each spec, work out the effective ceiling, `min(ceiling of authority, max_tier)`, from the table above, and compare it with PASSIVE, today's default. Every spec must be tighter or the same. A spec that comes out looser is a widening, and widening is Hood's decision, never a side effect of adding a role.
- After applying: the operator starts one agent and confirms that the gate's audit log shows that agent's own ceiling, not the PASSIVE fallback. Check Cotton, Kahn or Boomhauer, because a `read_only` agent that falls back to PASSIVE is the failure R2-N1 describes. Also confirm that the regenerated role file's `claude_name` is the bare slug, `cotton-hill`, not `red-cotton-hill`.
