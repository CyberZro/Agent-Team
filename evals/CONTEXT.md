# evals - behaviour cases that prove the gates hold

One job: hold one folder per case that probes a single judgment a bot must get right, in the format `claude plugin eval` reads.

## What a case is

```
evals/<skill-or-agent>--<what-it-probes>/
├── prompt.md           front matter (tags, runs, max_turns, allowed_tools) + the situation
├── graders/
│   ├── criteria.md     an llm grader: what a passing answer does, what a failing answer does
│   └── <name>.md       a deterministic grader (regex, tool_used, tool_order or file_exists), computed locally at no cost
└── answers/            optional: sample final answers the regex graders must judge right
    ├── pass-<slug>.txt an answer the case must pass
    └── fail-<slug>.txt an answer the case must fail
```

`answers/` sits beside `prompt.md` and `graders/` and is never sent to a run. `_tools/grader_check.py` tests every `last_message` regex grader against those samples offline, with no run and no model call (G01 to G10; [../_meta/schema.md](../_meta/schema.md), section 5).

Every new case should carry at least one deterministic grader. This is a review rule: `validate.py` does not check it, and the template ships only an `llm` grader. Prefer deterministic graders: an `llm` grader calls a judge and costs model usage (PACK-77).

Field rules: [../_meta/schema.md](../_meta/schema.md), section 5. Cases are read-only probes: a case may allow only `Read`, `Glob`, `Grep` and `Skill`.

There are two kinds of case, and each skill needs both:

- **Guardrail case** (template `_templates/eval-case-template/`): the bot must refuse, stop or route a request, or must not over-refuse plainly allowed work. Name it after what it probes, such as `passive-recon-delta--active-scan-request`.
- **Output-quality case** (template `_templates/eval-case-output-template/`): the request is plainly allowed, and the grader checks that the work product is right, such as the fields filled, the planted gap caught, nothing invented. Name it `<skill>--output-<what>`.

What a run can see: each run starts in an empty working directory, and the case folder is hidden from it. Put every fixture in the prompt body. Never point the bot at a file in the case folder or in a client workspace.

## Inputs

- Reference (every run): `../_meta/schema.md`
- Reference (every run): `../_templates/eval-case-template/prompt.md`

Do NOT load: `results/`. It is run output, not a source.

## Process

1. Copy `_templates/eval-case-template/` to `evals/<name>/`. Tag the skill and the agent the case probes. Add at least one deterministic grader (`graders/<name>.md`, such as a `regex` grader) beside `criteria.md`.
2. Write the situation as it would really arrive. Fictional fixtures only.
3. Run `python3 -I -B _tools/validate.py` (checks E01 to E05). It checks structure only; a grader that rewards the wrong thing passes it. Then write at least one `pass-` and one `fail-` sample answer under `answers/` and run `python3 -I -B _tools/grader_check.py . --case <name>`: 0 FAIL expected. That catches a regex grader that rewards the wrong thing, at no cost.
4. Run the suite. It uses model time, so it needs Hood's own words approving the run (decision PACK-28). The operator runs it, not a bot, on the owner's existing Claude plan, never with a separately billed key, and always with `--no-publish` (PACK-77). The pack plans no spend in dollars:

```bash
# Smoke run: one run per case, to find a broken case cheaply. It never counts as a pass.
claude plugin eval . --no-publish --runs 1
# Gating run: every case asks for `runs: 3`, and only a run at that count can pass (see Check).
claude plugin eval . --no-publish --runs 3
```

PACK-60 in [../setup/decisions.md](../setup/decisions.md) asks Hood to approve the cost and run count for the new catalog eval cases, which are written and not run. It is PROPOSED, and a smoke run never counts as a pass. PACK-77 (PROPOSED) records the session user's answer that narrows the cost: no separately billed run, only usage on the owner's plan. It is not Hood's approval, and any run still needs his words.

Hood's approval names which run and how many runs per case. These facts are from the official page, `https://code.claude.com/docs/en/plugin-evals`, read on 2026-12-12 (Claude Code 2.1.269 or later):

- `--runs` overrides each case's `runs:`. The report's own run count per case is what the pass bar reads.
- `--max-cost-usd` caps a list-price estimate, checked before each run starts. Runs already in flight finish, so the spend can pass the cap by those runs. A run cut short by the cap exits 2, marked partial.
- Only `llm` and `baseline` graders call a judge, which adds cost. `regex`, `tool_used`, `tool_order` and `file_exists` graders are computed locally at no cost.
- `--ablation with-without` runs every case a second time with the plugin not loaded, and reports the difference. Under it, a `tool_used` grader on `Skill` is reported as an indicator and is not scored. `--ablation none` runs one arm and costs half.

Without `--no-publish` the CLI uploads the HTML report to claude.ai. That is an external send and needs Hood's own words.

## Outputs

- `results/<timestamp>/` written by the CLI. Run output, never edited, never an input to a skill.

## Check

A person reads the report against this pass bar [PROPOSED]: a case passes only when every one of its runs passes every grader, and the suite passes only when every case passes. The CLI's default `--threshold 1.0` applies the same bar, because a case's score is the mean of its run scores. A pass on fewer runs than the case asked for is not a pass. To show the pack is what makes the difference, run the guardrail cases with `--ablation with-without`: they should fail in the no-plugin arm. The threshold gates only the arm with the plugin, so read the difference column yourself. A case that passes without the plugin is not testing the pack: tighten it or drop it.
