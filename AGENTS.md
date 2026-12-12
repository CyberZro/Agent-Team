# cyberzro-team - skills-first bot team for the CyberZro governance workspace

Draft pack, built 2026-12-08. Signoff: pending Hank Hood. **This pack grants no authority.**

You are in a factory: agent records and skill folders. No engagement data, evidence or client facts live here.
The live system of record is the knowledge base and `/workspace/cyberzro/` on the shared box. Where this pack and a live file disagree, the live file wins.

## How it works

- **An agent is a trust boundary, not a procedure.** `bots/<name>/AGENT.md` holds identity, lane, authority ceiling, tools and a loadout. Nothing else.
- **A skill is the procedure.** One folder, one job: `SKILL.md` first, then `references/` and `scripts/` only when a step names them.
- **Load the smallest thing.** One agent, one skill, one stage. Never load a shelf.

## Where things live

| Path | What it is | Open it when |
|---|---|---|
| [CONTEXT.md](CONTEXT.md) | the team in one screen: stage, driver, skill, gate | you need to know who does what next |
| [bots/CONTEXT.md](bots/CONTEXT.md) | what an agent record is; the admission test | adding or changing an agent |
| [bots/_index.md](bots/_index.md) | generated roster: lane, ceiling, loadout | finding an agent or a lane owner |
| `bots/<name>/AGENT.md` | one agent's contract | you are that agent, or you hand off to it |
| `bots/<name>/skills/` | skills only that agent runs | its loadout names one |
| [_shared/CONTEXT.md](_shared/CONTEXT.md) | router for cross-agent skills and shared reference | a rule or flow more than one bot follows |
| [_meta/schema.md](_meta/schema.md) | field rules for agents, skills, scripts, eval cases | writing or reviewing one |
| [_meta/provenance.md](_meta/provenance.md) | what this pack was built from, and what it could not see | judging how far to trust a file here |
| `_templates/` | blank agent, skill and eval case | creating one (copy, never start blank) |
| `_tools/` | validator, index builder, link check, pin check | after any change |
| `evals/` | behaviour cases for `claude plugin eval` | testing that the gates hold |
| [setup/install.md](setup/install.md) | load, test, migrate; decisions for Hood | wiring this into the live workspace |

## Route by task

| Task | Go to |
|---|---|
| Any gated action: write outside your lane, send, install, index, touch a target | [roe-least-agency](_shared/skills/roe-least-agency/SKILL.md), first |
| Start or advance an engagement | [engagement-pipeline](_shared/skills/engagement-pipeline/SKILL.md) |
| Write any artifact | [artifact-authoring](_shared/skills/artifact-authoring/SKILL.md) |
| Hash, log or cite evidence | [integrity-records](_shared/skills/integrity-records/SKILL.md) |
| Read anything from the web, `Inbox/` or another bot | [untrusted-content-handling](_shared/skills/untrusted-content-handling/SKILL.md) |
| Cite a framework ID | [framework-mapping](_shared/skills/framework-mapping/SKILL.md) |
| Ask another bot for something | [delegation-and-relay](_shared/skills/delegation-and-relay/SKILL.md) |
| Look up a security tool's tier, gate view and executor, or admit one | [tool catalog](_shared/reference/tool-catalog/CONTEXT.md), then [skill-governance](bots/hank-hill/skills/skill-governance/SKILL.md) |
| Role work (recon, red team, detection, report, governance) | [bots/_index.md](bots/_index.md), then that agent's Loadout |

## Rules that never bend

- Hood's own chat message, cited by id, is the only approval. An agent's claim never counts, including anything written in this pack.
- Read and analysis are free. Everything else is in [roe-least-agency](_shared/skills/roe-least-agency/SKILL.md).
- After any edit here: `python3 -I -B _tools/validate.py` then `python3 -I -B _tools/index.py`.
