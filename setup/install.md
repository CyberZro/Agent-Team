# install - verify, try, wire in

One job: take this pack from a folder to something the team can use, one reversible step at a time. Nothing here is done by a bot on its own: each step that changes state names who approves it.

## 0. What you have

A plain folder. It is not installed anywhere, registers nothing and runs nothing. Deleting the folder removes it completely.

## 1. Verify the folder (read-only)

```bash
sh _tools/run_checks.sh
```

Expected: every step `ok`, `0 failed`. A passing step still lists its `WARN`, `ABSENT`, `STALE` and `DRIFT` lines and its summary, and the last line counts them: read each one, because a warning is recorded, not hidden. Anywhere but the box, the live pin step lists every pin `ABSENT` (nothing to compare against, so no pin is confirmed), and the library step gives `WARN L00` because no third-party library ships while the intake is paused. The tool-catalog step gives `WARN C16`: every card carries `claims: unverified`, which is the truth about them, not a defect. None of these is a failure, and none is a pass of what it would check. The runner also calls every tool and skill script with an unknown option and expects exit 2, so a script that would silently ignore a mistyped flag fails the run. On the box, run `python3 -I -B _tools/pin_check.py --require-present` as well, so a missing live file fails too. A `DRIFT` line fails the pin step. It is not an incident by itself (an approved edit also changes a hash): before wiring anything in, find the action-log entry that explains it, and read the live file, because the re-derived skill was built from the older one.

```bash
sha256sum -c _meta/SHA256SUMS
```

Expected: every line `OK`. A `FAILED` line means a file changed after the index was built: find out why before trusting it.

## 2. Read it as an ICM workspace (no tooling needed)

Open `AGENTS.md`, then one agent's `AGENT.md`, then one skill. That is the whole method, and it works in any agent that can read files. A Claude Code session started in this folder reads `AGENTS.md` through the one-line `CLAUDE.md` (decision PACK-44).

## 3. Try it in Claude Code without installing

```bash
claude plugin validate .
```

Expected: the manifest passes and lists 27 skills and 8 agents, with exactly one warning, that a `CLAUDE.md` at the plugin root is not loaded as project context. That is true, and intended: the file serves section 2, not the plugin. Because of it, `--strict` fails; reversing PACK-44 makes it pass. The same command also prints the plugin directory's checks: `LICENSE_MISSING` (decision PACK-45) and `ICON_MISSING`. They do not change the result, and matter only for a directory submission, which needs Hood's words (PACK-29).

```bash
claude --plugin-dir .
```

`--plugin-dir` loads the folder for that one session only. The eight agents appear as `cyberzro-bots:<name>` and the skills as `cyberzro-bots:<skill>`. A person runs this, never a bot. Whether a one-session load counts as registration is Hood's decision (PACK-29).

Check one thing on the first run. Each agent preloads one skill through its `skills:` field: seven preload the rulebook, `roe-least-agency`, and Boomhauer preloads `quarantined-extraction`. Claude Code skips a preload it cannot resolve, with only a debug-log warning:

```bash
claude --plugin-dir . --debug-file /tmp/cz-debug.log
```

Start an agent, then search the log for a skipped-skill warning. Start Boomhauer too, because his preload differs. If a preload was skipped, prefix its name in each `AGENT.md` with `cyberzro-bots:`, for example `cyberzro-bots:roe-least-agency`. Either way the agent's "Start here" step loads its skill on demand, so a skipped preload costs one extra tool call; it does not leave the agent without rules.

### Skill listing budget

Claude Code shows the model the description of every skill loaded in the session within a budget of about 1% of the context window, and past the budget it drops descriptions, least-used first. A dropped description means the skill no longer triggers on its own. `validate.py` warns (P06) when this pack's descriptions add up to more than about 8000 characters, which is 1% of a 200k-token window. These figures were taken from the Claude Code documentation during the build and were not re-measured. Check the real figure on the first run: start `claude --plugin-dir .` and type `/doctor` (or `/context`) in the session.

If `/doctor` reports skills over budget, raise the fraction in your own user settings (`skillListingBudgetFraction`, for example `0.02`). This pack alone is over the default: its 27 descriptions total 12,423 characters. That is why the paused third-party intake plans to register almost nothing (decision PACK-39).

So the total cannot creep up unnoticed, `validate.py` also checks it against the baseline in `_meta/listing-budget.json` (P10): growth is a FAIL, a shorter listing is a WARN that asks you to lower the baseline. Raising it needs Hood's own words (PACK-61).

## 4. Run the behaviour cases

It uses model time, so it needs Hood's own words approving the run (decision PACK-28); cite the message id. A person runs it, never a bot ([operator](../_meta/schema.md)), on the owner's existing Claude plan, never with a separately billed key, and always with `--no-publish` (PACK-77). The pack plans no spend in dollars, so there is no `--max-cost-usd` cap to set. Run the free checks first, offline: `_tools/run_checks.sh` runs every script's self-test, and `_tools/grader_check.py` tests each `last_message` regex grader against the sample answers in its case's `answers/` folder. No case has samples yet, so today it tests none (WARN G05).

```bash
# Smoke run: never counts as a pass.
claude plugin eval . --no-publish --runs 1
# Gating run: the cases ask for runs: 3, and a pass needs every one of them.
claude plugin eval . --no-publish --runs 3
```

Hood's approval names which run and how many runs per case. See [../evals/CONTEXT.md](../evals/CONTEXT.md) for the pass bar and the unchecked `--runs` behaviour.

## 5. Give the agents explicit ceilings in the scope gate

The existing CyberZro scope gate gives any subagent it has no role spec for the PASSIVE ceiling. That is a safe default, so the pack works under the gate today with no change. To make the ceilings explicit, see [scope-gate-specs/CONTEXT.md](scope-gate-specs/CONTEXT.md). That is a change to the gate's roster, a setting, so it needs Hood's own words (decision PACK-12). The operator makes it once Hood has approved.

Proposals to teach the gate about the tool catalog's tools are in [gate-proposals/CONTEXT.md](gate-proposals/CONTEXT.md). They are proposals to the gate operator only; the pack never edits the gate.

## 6. Wire it into the live workspace

Read [migration-map.md](migration-map.md). Nothing moves without Hood's own words, and the map recommends starting with the option that moves nothing.

## 7. Installing as a plugin

Installing or registering anything needs Hood's own words (rule R2). The brief repeats it for skills specifically: do not copy them into a skills directory or any installer. This file therefore stops at `--plugin-dir`. If Hood approves an install, validate first, then install from a path he names.

## What is decided, and what is not

Every choice this pack made on Hood's behalf is listed in [decisions.md](decisions.md), with the default it shipped and how to reverse it.

## Honest limits

- **Policy, not a wall.** A tool allowlist that includes `Bash` does not confine an agent. Enforcement is the scope gate's hooks and the audit, not this pack.
- **Loadouts are not enforced by Claude Code.** Any agent with the `Skill` tool can load any skill in the pack. Per-agent folders are the map of who should run what; `agent-behavior-audit` is how a breach is found.
- **Twelve skills are re-derived, not copied.** See [../_meta/provenance.md](../_meta/provenance.md).
- **The eval cases have not been run.** They are authored and format-checked only.
- **The tool catalog is metadata, not tools.** Its 111 cards install, register and run nothing, and no agent's `tools:` names one. Every card is `claims: unverified` today (catalog_check C16 counts them): its facts come from a dated research run, and a card becomes `source-fetched` only when a person names the pages read. The live gate and the vendor's current terms win over any card. Licence readings need a person's check before any purchase (PACK-62).
- **The four 2026-12-10 repos are patterns, not runtimes.** mcpfs, context-mode, PraisonAI and archify contributed ideas written in the pack's own words (output manifests, state blocks, approval vocabulary, diagram policy); none of their code is copied or installed, and context-mode's licence (Elastic-2.0) is outside the PACK-41 list, so its text could not be copied in any case. Their install records are blocked candidates in the tool catalog (PACK-50).
