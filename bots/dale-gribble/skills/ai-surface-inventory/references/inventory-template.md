# inventory-template - entry types, fields and layout for an AI-surface inventory

Open in Stages 2, 4 and 5. Everything here is PROPOSED.

## Entry types

| `type` | What it is | Passive signs (a source says so; you do not check) |
|---|---|---|
| `model-endpoint` | a public model or inference endpoint | a host name in certificate or DNS evidence that names an inference or model service; a third-party API directory entry; third-party copies of public API documentation |
| `mcp-server` | a Model Context Protocol server that is advertised or looks reachable from outside | a host name that suggests one; an entry in a public MCP directory or registry; a public repository file that names the server |
| `agent-surface` | a chatbot, assistant or agent that takes input from outside the organisation | a third-party listing (app or plugin store); a vendor's customer page; public documentation indexed by a third party |
| `ai-artefact` | a public artefact about the organisation's AI: a model card, a repository, a plugin or tool manifest, a published or leaked system prompt | a model hub page; a code host; a package registry; a public report that a prompt leaked |

A host name is a hint, not a service. A name alone gives `confidence: low`.

## Fields

Every entry carries all thirteen. Keys are lower case, one per bullet.

| Field | What goes in it |
|---|---|
| `type` | one of the four types above |
| `what` | one sentence: what the surface appears to be |
| `where_seen` | the exact name, address or listing as the source shows it |
| `source` | which source said so (for example: crt.sh evidence, an Inbox note, a named third-party directory) |
| `seen_date` | `YYYY-MM-DD`, the day the source was read or collected |
| `evidence` | path of the saved evidence file, starting at a root |
| `evidence_sha256` | 64 hex, freshly computed |
| `confidence` | `low`, `medium` or `high`, by the rule in Stage 4 |
| `why_it_matters` | one sentence on the exposure, if the sighting is true |
| `asi` | ids from ASI01 to ASI10, comma separated, or `none - <reason>` |
| `threat_model_hook` | one question for Cotton, plus the evidence that would answer it |
| `change` | `new`, `changed`, `removed` or `unchanged` against the previous inventory |
| `contact` | always `none` |

Optional: `llm` (OWASP LLM ids with the edition, for example `LLM07:2025`), `atlas` (a name plus `id: unverified - needs source`), `note`.

## Starting ASI map

A place to start, not a rule. Keep an id only if you can say in one sentence why it bears on this surface.

| Entry | ASI ids to consider | Other ids to consider |
|---|---|---|
| `model-endpoint` | ASI03 Identity and Privilege Abuse | LLM10:2025 Unbounded Consumption |
| `mcp-server` | ASI02 Tool Misuse and Exploitation; ASI04 Agentic Supply Chain Vulnerabilities; ASI03 Identity and Privilege Abuse | LLM03:2025 Supply Chain |
| `agent-surface` | ASI01 Agent Goal Hijack; ASI09 Human-Agent Trust Exploitation; ASI02 Tool Misuse and Exploitation | LLM01:2025 Prompt Injection |
| `ai-artefact`, model card or repository | ASI04 Agentic Supply Chain Vulnerabilities | LLM03:2025 Supply Chain |
| `ai-artefact`, plugin or tool manifest | ASI02 Tool Misuse and Exploitation; ASI04 Agentic Supply Chain Vulnerabilities | none |
| `ai-artefact`, public system-prompt leak | ASI01 Agent Goal Hijack | LLM07:2025 System Prompt Leakage |

The ASI names are verified. The OWASP LLM 2025 names are not re-verified. Write no 2026 LLM id here.

## How to write a hook

A hook is a question plus the evidence that would answer it. It gives Cotton a place to start his model. It is not a test step.

| Good | Not a hook |
|---|---|
| Which tools would this server expose, and as which identity? Evidence: the owner's tool list and its auth configuration. | any input to send, any step to run against the surface |
| Does this assistant read content that outsiders can write? Evidence: the owner's data-flow description. | a guess stated as fact |

## File layout

Copy the block into a new file and replace every `<...>`. The example entry uses invented values.

```
---
id: REC-<YYYY-MM-DD>-<slug>-ai-surface-inventory
title: "AI-surface inventory: <slug>, <YYYY-MM-DD>"
version: "1"
status: draft
timestamp: "<output of date, ISO 8601 with offset, America/Chicago>"
author_bot: Dale Gribble
source: "<the source list, short>"
evidence: "<evidence folder> SHA256SUMS sha256 <64 hex>"
confidence: <low | medium | high>
classification: <as the scope record says>
supersedes: <null | id and sha256 of the inventory this replaces>
signoff: pending Hank Hood
scope_ref: <SCOPE-YYYY-MM-DD-slug>
---

# AI-surface inventory: <slug>, <YYYY-MM-DD>

Method: passive, third-party and already-collected sources only. No surface was contacted.
Previous inventory: <none | id sha256 <64 hex>>

## Sources read

- <source> | <kind a, b or c> | <evidence path> sha256 <64 hex>
- <source> | not read: on hold

## Entries

### AIS-01 MCP host name in certificate evidence

- type: mcp-server
- what: a host name that suggests an MCP server
- where_seen: mcp.example.com, in a certificate subject alternative name
- source: crt.sh evidence
- seen_date: 2020-01-02
- evidence: {KB}/recon/evidence/2020-01-02-example-com/crt.json
- evidence_sha256: <64 hex>
- confidence: low
- why_it_matters: a reachable MCP server exposes tools to whoever can connect
- asi: ASI02, ASI04
- threat_model_hook: which tools would this server expose, and as which identity? Evidence: the owner's tool list
- change: new
- contact: none

## Outside scope

<none | a surface seen under a name the scope record does not list. Recorded, not looked up.>

## Not known

<what the sources could not show, and what kind of evidence would show it>

## Handoff

- Cotton: <none | entry ids whose hooks should feed a threat model>
- Bill: <none | entry ids worth a detection idea>
- Hank: gate V1 requested.
```

## Lint

`python3 -I -B scripts/inventory_lint.py <inventory.md>`, run from the skill folder.

It reads the file with the pack's shared strict reader (a copy of `_tools/packtext.py`). Text inside an HTML comment never counts toward a pass. A heading whose text starts with `AIS-`, at any level and with or without bold, is an entry; it runs to the next heading of the same or a higher level, so a sub-heading inside it does not end it. A field is a list item read as `key: value` whatever its form: `- contact:`, `+ contact:`, `1. contact:`, `- **Contact:**` all read as `contact`.

| Id | Level | Finding |
|---|---|---|
| I00 | FAIL | the file is not plain readable text (not UTF-8; a hidden or line-breaking character; a word that mixes Latin letters with another script or with non-ASCII digits), or its front matter does not parse (a line that is not `key: value`, a duplicate key, `key : value`, a quoted key). One leading byte order mark and CRLF line ends are fine. |
| I01 | FAIL | `scope_ref` is missing or not filled, in the front matter or on a visible body line |
| I02 | WARN | the file has no entries |
| I03 | FAIL | an entry id is used twice |
| I04 | FAIL | an entry lacks a required field, or a `<placeholder>` is left in one |
| I05 | FAIL | `type` is not one of the four |
| I06 | FAIL | `evidence_sha256` is not 64 hex |
| I07 | FAIL | `confidence` is not low, medium or high |
| I08 | FAIL | `asi` is neither ASI01 to ASI10 ids nor `none - <reason>` |
| I09 | FAIL | `contact` is not exactly `none`, each time an entry gives it. Any other line that reads as `contact:` with another value also FAILs: outside every entry, without a list marker, in or beside an HTML comment, or in a code block. WARN, not FAIL, inside an `UNTRUSTED` quote block, because a quote is not a field: a person reads it. |
| I10 | FAIL | `seen_date` is not a real date written `YYYY-MM-DD` with ASCII digits |
| I11 | FAIL | `change` is not new, changed, removed or unchanged |
| I12 | WARN | the evidence path does not start at a root |
| I13 | FAIL | a field is given twice in one entry, in any form or under a sub-heading |
| I14 | FAIL | a heading that starts with `AIS-` does not carry `AIS-` and two or three ASCII digits |

Text inside a fenced block is ignored, so the example above is not an entry. The one exception is a `contact:` line (I09). An unknown option exits 2.
