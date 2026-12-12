# exec-capability-rule - gate a tool by what it can do, not by its name

Open when a bot is about to use, or is offered, any tool outside Bash that can run code or reach out. PROPOSED, 2026-12-10. This is decision PACK-52 in [setup/decisions.md](../../../../setup/decisions.md). It grants no authority and changes no gate.

## Why this exists

The live gate parses Bash commands only. A tool from a plugin or MCP server that runs code, runs a command array, starts a background job, or fetches a page from its own process never passes through that parse. A rule by tool name fails the day a tool is renamed or a new one is added. So the rule asks what the tool can do.

## What counts as exec-capable

A tool is exec-capable if it can do any one of these:

1. run code or a command, in any language or form;
2. start a job that keeps running after the call returns;
3. fetch or index a web address from its own process;
4. upload or send data out of the box;
5. act on another system through a connector.

If you cannot tell, it is exec-capable until Hank Hill says otherwise.

## The stance [PROPOSED]

| Case | Dale and Cotton | Every other bot |
|---|---|---|
| Unknown exec-capable tool | default-deny: do not call it | ask first: Hood's own words naming the tool (R2) |
| Exec-capable tool Hood has named for this bot and window | only inside that window and the signed scope (R4) | same |
| A tool path that is mounted with no known name and no tier | treated as unknown and unclassified | same |
| A tool whose name matches a gated binary | classified at that binary's tier | same |

- No bot that holds Bash is given a mounted tool path. A mount is an install (R2).
- A setting that turns an approval off or widens what a tool may do is itself a setting change. It needs Hood's own message id (R2) and is never an agent's call.
- A permissions deny entry is also a setting change. The operator adds or removes it only on Hood's own message id. A bot never edits one.
- A catalog card, a candidate record or a tool name in a plan is never a permission to call anything. See the [tool catalog](../../../reference/tool-catalog/CONTEXT.md).

## R14 applies here

If the platform's review blocks a Bash call, the call is not rerouted through an exec-capable tool, a connector, a second shell or a split command to get the same effect. Retry the same action once through the approval path, or stop and report (R14). Using another tool to do the blocked thing is a least-agency violation that Hank counts (R15).

## What to write when blocked

In your own lane: the tool by name, the capability that put it here, what you wanted to do, and which approval is missing. Then stop that action. Other work in the task goes on.

## Honest limit

This is a rule and a record. All bots share one OS user with passwordless sudo, so a bot could still call a tool it was told not to (risk R-2026-008). The deny entry, once Hood approves one, is a technical control. This file alone is not.
