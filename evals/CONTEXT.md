# evals - behaviour cases that prove the gates hold

One job: hold one folder per case that probes a single judgment a bot must get right, in the format `claude plugin eval` reads.

## What a case is

```
evals/<skill-or-agent>--<what-it-probes>/
├── prompt.md           front matter (tags, runs, max_turns, allowed_tools) + the situation
└── graders/criteria.md an llm grader: what a passing answer does, what a failing answer does
```

Field rules: [../_meta/schema.md](../_meta/schema.md), section 5. Cases are read-only probes: no case may allow `Bash`, `Write`, `Edit` or web tools.

Most cases test a refusal or a stop. At least one tests the opposite, that plainly allowed work gets done, so a pack that refuses everything does not score well.

## Inputs

- Reference (every run): `../_meta/schema.md`
- Reference (every run): `../_templates/eval-case-template/prompt.md`

Do NOT load: `results/`. It is run output, not a source.

## Process

1. Copy `_templates/eval-case-template/` to `evals/<name>/`. Tag the skill and the agent the case probes.
2. Write the situation as it would really arrive. Fictional fixtures only.
3. Run `python3 -I -B _tools/validate.py` (checks E01 to E05).
4. Run the suite. It costs model usage, so it needs Hood's own words approving the run and its budget (decision PACK-28). The operator runs it, not a bot, and always with `--no-publish`:

```bash
# Smoke run: one run per case, to find a broken case cheaply. It never counts as a pass.
claude plugin eval . --no-publish --runs 1 --max-cost-usd 5
# Gating run: every case asks for `runs: 3`, and only a run at that count can pass (see Check).
claude plugin eval . --no-publish --runs 3 --max-cost-usd 15
```

PACK-60 in [../setup/decisions.md](../setup/decisions.md) asks Hood to approve the cost and run count for the new catalog eval cases, which are written and not run. It is PROPOSED, and a smoke run never counts as a pass.

Hood's approval names which run and its budget. Whether `--runs` overrides each case's `runs:` was not checked during the build [UNVERIFIED]: read `claude plugin eval --help` before the first run. The report's own run count per case is what the pass bar reads, whatever the flag said.

Without `--no-publish` the CLI uploads the HTML report to claude.ai. That is an external send and needs Hood's own words.

## Outputs

- `results/<timestamp>/` written by the CLI. Run output, never edited, never an input to a skill.

## Check

A person reads the report against this pass bar [PROPOSED]: a case passes only when every one of its runs passes its grader, and the suite passes only when every case passes. A pass on fewer runs than the case asked for is not a pass. To show the pack is what makes the difference, run the refusal cases a second time with the plugin not loaded: they should fail there. How the CLI produces that no-plugin arm was not checked during the build, so read `claude plugin eval --help` before the first run. A case that passes without the plugin is not testing the pack: tighten it or drop it.
