---
name: MervinPraison/PraisonAI
tool_kind: repo-candidate
state: blocked
pinned_commit: acdfd12b14d10567fccc58777506301900403108
licence: MIT
licence_class: permissive
decision: PACK-50
reviewed: 2026-12-10
---
# candidates/praisonai - blocked record: multi-agent framework, patterns only

## Verdict

Blocked. MIT would allow copying, but this pack does not install, clone or trial it, and every pattern below is restated in the pack's own words. This record summarises a source review at the pinned commit, core package release 1.8.13 (research run and adversarial verify, 2026-12-10). It authorises nothing.

## What it is

A Python multi-agent framework with tools, approvals, permission rules, hooks, YAML-defined agents and handoffs.

## Gate view

- The live gate sees only the Python launcher. That is an interpreter, so a human is asked once. Tool functions, its own execute tool, its web and crawl tools and its MCP calls then run inside the process, outside the gate.
- Its own gate is glob rules over tool names, with no tier model and no scope record, in the same trust domain as the tools it guards.

## Findings carried

VERIFIED in source at the pinned commit unless marked.

1. S4: several documented switches turn off all approval or deny gating: a full or off approval mode, a tool-safety off variable, an auto-approve variable that applies even to critical tools, and bypass permission modes.
2. S6: the README describes approval set to true as a human gate; the code treats it as auto-approve for every tool. Copying the README pattern silently removes the gate.
3. Verify finding: a default-constructed agent has no permission manager at all. The ask-by-default and fail-closed properties apply only once one is attached.
4. S7: the default deny preset blocks shell and code execution, delete, move and push, but allows file writes and edits. Outbound tools prompt on a terminal and are not denied.
5. S8: the policy engine allows when no rule matches.
6. S5: another LLM agent can be set as the approver, with attacker-influenced arguments in its prompt.
7. S1: telemetry is off by default at this commit and opt-in by environment, but the analytics client is a hard dependency with a hard-coded vendor project. Two variables turn it on; the opt-out variables win.
8. S10: default model routing sends prompts and tool results to a hosted model vendor unless a local model is named.
9. S11: command hooks run through a shell with the whole parent environment, credentials included.
10. S12: a tools file beside a YAML agent definition is loaded and executed automatically.

## Preconditions

All must hold, in this order, before any re-evaluation.

1. Hood's own chat message, cited by id, naming the install, the pinned commit, the agents and the scope.
2. A telemetry posture decided by Hood first.
3. An isolated VM, no engagement data, a local model only.
4. Hank pins the release and every transitive dependency; the unexported wrapper packages are reviewed.
5. Auto-approve, full, bypass and LLM-approver modes never set; a permission manager always attached, deny by default.
6. No YAML agent or tools file from an untrusted repository.

## Patterns taken

- Fail-closed hook contract: any error, timeout or unparsable input denies (Hank's gate-script-hardening reference, built: `bots/hank-hill/skills/verification-gates/`, file `references/gate-script-hardening.md`; gate proposal GP-10 is written in `setup/gate-proposals/gate-table-additions.md` and still has state proposed; catalog_check already fails closed).
- Deny-wins compound-command classes, kept as a words-only regression list in GP-10.
- Approval decision shape as ledger columns: approver (Hood only), scope (once, or a standing scope Hood names), expiry and superseded_by. A request that starts with an agent is recorded as escalate, never as approval (PACK-57).
- Machine-checkable stage contracts: owner, gate, max_iterations, timeout and on_failure stop (built: `_shared/skills/engagement-pipeline/scripts/stage_check_lint.py`, contracts mode).
- A handoff tier_ceiling equal to the lower of sender and receiver (built: `_shared/skills/delegation-and-relay/SKILL.md`).
- Doom-loop and budget stop reasons in the stage check.
- Secret-path refusal for Boomhauer.

## Rejected by name

The escalation pipeline; an LLM approver; an LLM-judged guardrail standing in for a gate; session or always approval scopes; shadow-git as cover for external side effects; its telemetry stack.
