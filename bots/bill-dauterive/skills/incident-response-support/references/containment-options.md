# containment-options - the option block and how to word it

Open at Stage 4 of the skill. PROPOSED, like the skill. Every option is a proposal for a human. Bill performs none of them.

## Order

Write options in this order, and say so at the top of the artifact:

1. **Preserve** evidence that an action could destroy.
2. **Contain**: stop the spread or the loss.
3. **Remove the cause.**
4. **Recover** to a known good state.
5. **Verify** that the action worked and nothing else broke.

An option that destroys evidence comes after the option that preserves it, or names the evidence that will be lost.

## Option block

Copy one block per option.

```markdown
### OPT-NN - <short name>

- State: PROPOSED, not approved, not performed
- Phase: preserve | contain | remove cause | recover | verify
- Based on: timeline rows <seq numbers>, evidence <ev_id list>
- What a human would do: <plain steps, at the level of "disable the service account", not a command to paste>
- Who can do it: <the role with authority over the system, or unknown>
- Expected effect: <what stops or changes>
- Risk and side effects: <what could break, who is affected>
- Evidence at risk: <what this could overwrite or delete, or none>
- Reversible: yes | partly | no, and how
- Needs first: <another option, an approval, a backup, a maintenance window>
- How to verify: <what a human checks afterwards, and in which source>
- Confidence in the option: high | medium | low, and why
- Approval (Hood's message id): 
- Performed by, when (filled by the human who acted): 
```

## Wording rules

- Write for a person who must decide in a few minutes. First line: what, to which system, with what effect.
- Name systems and accounts exactly as the evidence names them. If you are not sure it is the same system, say so.
- No commands, scripts or one-liners to paste. A human with authority chooses how.
- No secrets. A credential that must be rotated is named by where it lives, never by value.
- Offer more than one option when a trade-off exists, and say what each one costs. Include "do nothing yet, keep watching" when it is a real choice, with what would be watched.
- Never write an option as done, scheduled or in progress. Never fill the approval line or the performed line.
- A client-facing notice is an external send. Draft nothing to send. Write "a notice may be needed: Hood decides, Peggy drafts" and stop.

## After a human acts

The human's record of what was done, by whom and when is new evidence. It enters the evidence index as a new row, and the timeline gets a superseding version. You do not confirm an action you did not see evidence of.

## Framework note

Incident handling sits under the NIST CSF 2.0 Respond and Recover functions. The brief sources only `RS.CO` for reporting. Any other category id is written `unverified - needs source` until `framework-mapping` supplies it.
