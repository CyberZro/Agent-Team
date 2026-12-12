# README - what this folder is and where to start

One job: tell a new reader, or the plugin directory's review, what this pack does and which file to open first.

This is a skills-first agent team for the CyberZro governance workspace, packaged as the Claude Code plugin `cyberzro-bots`. It holds eight agent records and 27 skills. Six agents are on the live roster. Two, Kahn and Boomhauer, are proposed. An agent record is a thin trust boundary: identity, lane, ceiling, tools and loadout. Each skill is a procedure in its own folder. It sits on the shelf of the one agent that runs it, or in `_shared/skills/` when more than one agent runs it.

**Draft. Signoff is pending Hank Hood. This pack grants no authority.** It ships no hooks, MCP servers or commands, installs nothing and touches no target.

## Start here

| You want to | Open |
|---|---|
| Learn the method and the rules that never bend | [AGENTS.md](AGENTS.md) |
| See who drives each stage and which gate ends it | [CONTEXT.md](CONTEXT.md) |
| Find an agent, a lane or a skill | [bots/_index.md](bots/_index.md) |
| Verify the folder, try it, or wire it in | [setup/install.md](setup/install.md) |
| See every choice made on Hood's behalf | [setup/decisions.md](setup/decisions.md) |
| Judge how far to trust a file | [_meta/provenance.md](_meta/provenance.md) |

## Try it without installing

```bash
sh _tools/run_checks.sh
```

```bash
claude --plugin-dir .
```

The first command runs every read-only check. The second loads the pack for one session only. A person runs it, never a bot. Whether a one-session load counts as registration is Hood's decision (PACK-29). [setup/install.md](setup/install.md) gives the expected output of each, and the one validation warning this pack carries on purpose.

## Limits

- The behaviour cases in `evals/` are authored and format-checked, never run.
- Twelve skills are re-derived from a brief, not copied from the live box. On the box, the live file wins.
- The intake of third-party skills is paused (decisions PACK-39 to PACK-43). No third-party skill ships here.
- No licence is chosen yet (decision PACK-45).
