# gate-script-hardening - a one-time fail-closed review of the pack's gate scripts

Open once, when Hank reviews the scripts a gate depends on, and again after any change to one of them. PROPOSED, 2026-12-10 (PACK-57, gate proposal GP-10). Not in the live workspace.

**The rule:** a gate script that cannot decide must say no. Every error, timeout, missing input or crash ends as a FAIL and a non-zero exit, never as a PASS. The pattern comes from the fail-closed hook contract in the blocked [PraisonAI record](../../../../../_shared/reference/tool-catalog/candidates/praisonai.md), restated here in the pack's own words. Nothing was installed or run to write it.

## Two parts, two owners

| Part | What | Who acts |
|---|---|---|
| A. The pack's own scripts | the checklist below, read against each script and its `--self-test` | Hank reads and records. A fix is a change to a script, so it goes to Hood and the script's owner. Hank never edits a gate script to make a gate pass. |
| B. The live gate | the same failure paths in the live gate script, as proposal GP-10 in [gate-table-additions.md](../../../../../setup/gate-proposals/gate-table-additions.md) | the operator, after Hood's own message id. The pack never edits the live gate. |

## The checklist

Answer each row `pass`, `fail` or `not verified`, with the script, the self-test case or the line that shows it.

| # | Question | Passes when |
|---|---|---|
| H1 | A file that is missing, unreadable, not UTF-8 or holds a hidden character | the script prints a FAIL for it and exits non-zero. It does not skip the file. |
| H2 | An internal exception, anywhere | caught at the top, printed as a FAIL with a one-line reason, exit non-zero. A traceback that still exits zero, or a PASS printed before the crash, is a `fail`. |
| H3 | An "allow" or PASS line followed by a crash | the final exit code and the last line still say FAIL. An early PASS never settles the verdict. |
| H4 | A run that scanned nothing (empty folder, zero cards, zero artifacts) | a FAIL or at least a loud WARN, never a quiet PASS |
| H5 | Bad or unknown arguments, a missing required one | usage on stderr and exit 2. Never a run that ignores the flag it did not understand. |
| H6 | Every verdict | one line: PASS, WARN or FAIL, a check id and a reason a person can act on |
| H7 | A timeout or a very large input | a FAIL or a refusal with a reason. It never truncates and passes. |
| H8 | Self-test | holds a red case and a green case for each check, builds its own fixtures in a temp directory, and exits non-zero when a case is wrong |
| H9 | The script's reach | stdlib only, no subprocess, network or eval, and no write outside the self-test temp directory |
| H10 | A guardrail that asks a language model to judge | never stands in for a gate. A model's judgement may be an extra WARN a person reads. It is never the thing that lets a step through. |
| H11 | A switch that turns the gate off (an environment variable, a mode flag, a bypass) | none exists. If one does, it is a `fail` and a risk proposal. |
| H12 | Exit code | equals the FAIL count, capped at 100 |

## Scripts in scope for part A

| Script | Home |
|---|---|
| `verdict_lint.py` | [verification-gates](../scripts/verdict_lint.py) |
| `stage_check_lint.py` | [engagement-pipeline](../../../../../_shared/skills/engagement-pipeline/scripts/stage_check_lint.py) |
| `catalog_check.py` | [pack tools](../../../../../_tools/catalog_check.py) |
| `artifact_lint.py` | [artifact-authoring](../../../../../_shared/skills/artifact-authoring/scripts/artifact_lint.py) |
| `approval_refs_check.py` | [approval-ledger](../../approval-ledger/scripts/approval_refs_check.py) |
| `skill_audit.py` | [skill-governance](../../skill-governance/scripts/skill_audit.py) |

## Part B, in words

Part B asks the operator to check that the live gate resolves each of these to deny: a parse error, a timeout, a crash, an allow followed by a bad exit. It also asks that regression tests exist for these classes of command, so a future change cannot loosen them: compound operators, command substitution, wrapper unwrapping, and expansions the gate cannot resolve (these escalate to ask). When two rules disagree, deny wins. This file lists no command strings.

## Result record

Fill one row per script. The pack ships none of these results: no review has been run.

| Script | Date | Rows failed or not verified | Reviewer | Result |
|---|---|---|---|---|
| (not run) | | | | |

## Honest limits

- A read of a script finds the failure paths its reader thinks of. A pass is "no failure path found", not proof.
- The scripts are detective. All bots share one OS user with passwordless sudo, so a script can be edited or skipped (R-2026-008).
- Hank does not review his own script changes. Kahn or Hood does (R10).
