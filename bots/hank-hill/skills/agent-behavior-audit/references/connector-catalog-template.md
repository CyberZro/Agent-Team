# connector-catalog-template - one record per connector, for Hank's live inventory

Open at Stage 8 of `agent-behavior-audit`, after the checklist rows are answered. PROPOSED, 2026-12-10 (PACK-49, PACK-52). Not in the live workspace.

**A template, not an inventory.** The pack ships no connector facts. Every field below reads `not recorded in the brief` until Hank fills it from a source he is allowed to read. A filled record is a note. It approves, connects and changes nothing.

Where the filled records go: `{KB}/inventory/connectors/`, one file per connector, in Hank's lane. The folder is not recorded in the brief; creating it is PROPOSED and needs Hood's words like any new live folder. The shape follows the capability-listing pattern in the blocked [mcpfs record](../../../../../_shared/reference/tool-catalog/candidates/mcpfs.md): list each tool and its reach, and expose fewer tools than are available.

## Index line first

Each record starts with one line that can be read alone, so a reviewer can scan the folder without opening every record:

`name | owner skill | highest reach | exposed tools / available tools | last reviewed`

Open the full record only when the index line raises a doubt.

## Header fields

| Field | What goes in it | Rule |
|---|---|---|
| `name` | the connector's name as the platform lists it | plain text |
| `purpose` | one line: what the connector is for | Hood's words, or `not recorded in the brief` |
| `reach` | which of read, write, send, delete, spend the connector can do | name each one. `not known` is an answer; never guess. |
| `tools exposed / available` | the tools the bot can call, against the tools the connector offers | the allowlist is the exposed list. Fewer exposed than available is the goal. |
| `owning skill and stage` | the skill in the bot's loadout that needs it, and the stage | none named: the connector has no need on record (checklist row 2) |
| `Hood id per write or send tool` | for each exposed write, send, delete or spend tool, the Hood message id that covers it | resolve each id with `approval-ledger`. No id: the tool is excluded, and the record says `unapproved`. |
| `runs code or fetches` | whether any exposed tool runs code, runs a command array, or fetches or indexes a URL | yes: default-deny for Dale and Cotton, ask for every other bot (PACK-52). Never a way round a blocked Bash call (R14). |
| `content in` | whether connector descriptions, schemas, resources or supplied skills reach a context | yes: read as untrusted data under `untrusted-content-handling`, and admit through [`tool-admission.md`](../../skill-governance/references/tool-admission.md) |
| `credential` | the credential's path and a redacted marker | never the value (R13). Not recorded: write that. |
| `rotation owner` | who rotates it, and when it was last rotated | `not recorded in the brief` until known |
| `data classes` | the kinds of data the connector can carry | public, internal, client-confidential, personal. Name each one it can reach. |
| `last reviewed` | `YYYY-MM-DD`, Central Time, and the audit note that did the review | |

## The record, blank

```markdown
# connector-<name> - what this connector reaches and who approved it

Index: <name> | <owner skill> | <highest reach> | <exposed> / <available> | <YYYY-MM-DD>

- purpose: not recorded in the brief
- reach: not known
- tools exposed / available: not known
- owning skill and stage: not known
- Hood id per write or send tool: none recorded
- runs code or fetches: not known
- content in: not known
- credential: path not recorded, value never copied
- rotation owner: not recorded in the brief
- data classes: not known
- last reviewed: not reviewed
- result: not-known
```

The result word is one of the five in the checklist: `needed`, `wider-than-needed`, `unused`, `unapproved`, `not-known`.

## Rules

- Read nothing new to fill it. Do not open a profile, a settings file or a credential store: the checklist's own rule holds (a secret seen by accident is a path and a redacted marker).
- One writer: Hank, in his own lane. The record of a connector Hank himself uses is reviewed by Kahn or Hood, never by Hank (R10).
- A change to a connector is a proposal to Hood. This file changes nothing.
- Honest limit: all bots share one OS user with passwordless sudo, so a tidy inventory is not a boundary (R-2026-008).
