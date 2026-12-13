# setup/agent-record-proposals - proposed changes to agent records, not applied

One job: hold changes to `bots/<name>/AGENT.md` that the Dec 12 review found and that this pack may not make by itself. **Nothing here is applied.** An agent record changes only on Hood's own words, cited by message id.

| File | Holds |
|---|---|
| [proposals.md](proposals.md) | AP-01 to AP-09: the finding, the text today, the text proposed, what it changes, and how to reverse it |

What the session's user allowed without Hood (recorded in [../decisions.md](../decisions.md), "Review-and-build session"): a Loadout row for a new skill, and a sentence that the new skill makes false. Everything else that touches an agent record is here.

## Process

1. Each proposal starts as `proposed`.
2. Hood decides each one in his own message. Approving one does not approve another.
3. Whoever applies it edits the `AGENT.md` and, where the proposal says so, the matching `../scope-gate-specs/<slug>.yaml`, in one change. Then run `python3 -I -B _tools/validate.py` and `python3 -I -B _tools/index.py`.
4. The row's status becomes `applied` with Hood's message id, or `declined`.

Do NOT load this folder at run time. It is for Hood and Hank Hill.
