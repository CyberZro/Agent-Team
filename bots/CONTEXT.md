# bots - one folder per agent

One job: hold the agent records. Each record is a trust boundary plus a shelf of that agent's own skills.

This shelf is named `bots/`, not `agents/`, on purpose: Claude Code scans a plugin's `agents/` folder recursively and would try to load every `SKILL.md` under it as a subagent. The plugin manifest lists each `AGENT.md` by path instead.

## What a record is

```
bots/<slug>/
├── AGENT.md      the contract: identity, lane, authority, tools, loadout
└── skills/       procedures only this agent runs, one folder each
```

`AGENT.md` is both the subagent definition Claude Code loads and this folder's contract. There is no second `CONTEXT.md` per agent, so the lane and loadout have one home. Field rules: [../_meta/schema.md](../_meta/schema.md), section 2.

An agent record holds **no procedure**. If you are writing steps in `AGENT.md`, you are writing a skill: move it.

## Admission test for a new agent

Add an agent only when at least one of these is true. Otherwise write a skill and give it to an existing agent.

1. **Different write lane.** The work needs a single-writer folder no current agent owns.
2. **Different authority or tools.** It needs a tool or ceiling that would over-privilege every existing agent, or must run with less than any of them.
3. **Separation of duties.** It must judge work without sharing the author's context.
4. **Quarantine.** It reads untrusted content and must hold no authority while doing so.
5. **Real parallelism.** The work is independent and long enough that running it beside another agent saves wall-clock time.

"It is a different topic" is not on the list. Topics are skills.

## Lifecycle

`status` in the `AGENT.md` front matter is the only place an agent's state is recorded.

| Status | Meaning | Who changes it |
|---|---|---|
| `proposed` | designed here, not on the roster | Hood, by naming the agent in chat |
| `active` | on the roster in the live workspace | Hood |

Retiring an agent or a skill needs Hood's words naming it.

## Inputs

- Reference (every run): `../_meta/schema.md`
- Reference (every run): `../_templates/agent-template/AGENT.md`

Do NOT load: every agent's skills. Open one agent's `AGENT.md`, then one skill.

## Process

1. Run the admission test above. Record which line justified the agent in its `AGENT.md` under Authority.
2. Copy `_templates/agent-template/` to `bots/<slug>/`. Never start blank.
3. Fill the front matter and sections. Give it the smallest tool list that lets it run its loadout.
4. Add the `AGENT.md` path and its `skills/` folder to the plugin manifest.
5. Run `python3 -I -B _tools/validate.py`, then `python3 -I -B _tools/index.py`.

## Outputs

- `bots/<slug>/AGENT.md` and its `skills/` folder
- regenerated `_index.md` in this folder (never hand-edited)

## Check

`python3 -I -B _tools/validate.py` prints `0 FAIL`. It proves lanes do not overlap, every loadout link resolves, and no agent can spawn other agents.
