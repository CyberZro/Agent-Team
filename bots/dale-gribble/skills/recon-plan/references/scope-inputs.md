# scope-inputs - the scope amendment draft and the asset-record input

Open at Stage 6 of [recon-plan](../SKILL.md). PROPOSED, the pack's own words. Both files are drafts in Dale's lane for Hank. Neither changes the scope, and neither is a target list.

## A. Scope amendment draft

Written when evidence collected under the current scope shows a name the scope record does not list: a sighting.

| Element | Value |
|---|---|
| Location | `{KB}/recon/YYYY-MM-DD-<slug>-scope-amendment-draft.md` |
| Id | `REC-YYYY-MM-DD-<slug>-scope-amendment-draft` (a proposed id kind, R-2026-026) |
| `scope_ref` | the current scope record, which the draft would amend |
| `signoff` | `pending Hank Hood` |

```
# Scope amendment draft: <slug>, <YYYY-MM-DD>

Draft for Hank. Not a scope change and not a target list. Nothing in it was looked up.

## Sightings

| sighting | name | seen_in | evidence | sha256 | proposed_action | status |
|---|---|---|---|---|---|---|
| X1 | <name exactly as the evidence shows it> | <REC- id of the delta or plan> | <evidence file> | <64 hex> | <action> | proposed |

## Ownership evidence

| sighting | claim | against | source_class | evidence | sha256 | confidence |
|---|---|---|---|---|---|---|
| X1 | <one fact that links the name to the client> | <S id or scope line> | <class, or client-document> | <evidence file> | <64 hex> | <low, medium or high> |

## Questions for Hood

- <each question, for example whether names under an in-scope domain are in scope>

## Handoff

- Hank: draft for review. Any change is a new scope version under Hood's own message.
```

Rules:

1. **Recorded, not looked up (R5).** Copy the name exactly as the in-scope evidence shows it. Never resolve it, search for it, query a registry about it, or add a source row or a candidate for it.
2. **Ownership evidence comes from disk.** Only from evidence already collected about scope items, or from a client document Hank filed. Kinds, in the pack's words: one certificate names both the sighting and a scope item; the registration record of a scope item and of the sighting show the same registrant organisation or the same name servers, in evidence already held; a scope item's CNAME points at the sighting; a client document lists it.
3. **A link is not ownership.** "Same company", a shared name server or a similar name is a claim for Hood to weigh, never scope. Confidence: `high` only when a client document names the sighting; `medium` when two independent records agree; `low` for one.
4. **proposed_action.** `propose-add`: the evidence suggests the name is the client's; ask Hood to add it. `propose-exclude`: it looks like a third party's; record that so nobody adds it later by mistake. `ask-client`: unclear; Hank asks the client through Hood.
5. **Never a target.** `status` is `proposed`, always. The draft has no `touches_target`, `executor` or `mode` column, and never gives `in_scope` as anything but `no` (RP20).
6. **People.** An individual registrant's name, address or contact is not copied. Write `individual registrant, redacted` and cite the evidence file (R13).
7. **Apex and wildcard.** When the scope names a domain and not its hosts, whether names under it are in scope is Hood's decision. Write it as a question. Never assume it.

## B. Asset-record input

Written only when Hank asks for it through the parent ([delegation-and-relay](../../../../../_shared/skills/delegation-and-relay/SKILL.md)). Drafting by Dale is PROPOSED and not decided (R-2026-026): until Hood decides, Hank may draft from the validated recon himself. The input never goes in `{ENG}/library/`. Hank stamps the `AST-` record from it at his Stage L1.

| Element | Value |
|---|---|
| Location | `{KB}/recon/YYYY-MM-DD-<asset-slug>-asset-input.md` |
| Id | `REC-YYYY-MM-DD-<asset-slug>-asset-input` (a proposed id kind, R-2026-026) |
| Drawn from | recon that passed gate V1 only, cited on a visible body line: `recon: <REC- id> sha256 <64 hex>` |

```
# Asset-record input: <identifier>, <YYYY-MM-DD>

recon: <REC- id of the V1-passed delta or plan> sha256 <64 hex>

## Fields

| field | value | confidence | source | evidence | sha256 |
|---|---|---|---|---|---|
| type | <asset type> | <high, medium or low> | <source> | <evidence file> | <64 hex> |
| identifier | <exactly as the scope record names it> | ... | ... | ... | ... |
| in_scope | yes | ... | scope record | <scope record path> | <64 hex> |
| client_side_owner | <a role, or: not recorded> | ... | ... | ... | ... |
| ai_specific_surface | <yes, no, or: not recorded> | ... | ... | ... | ... |
| hosting_class | <hosting class, or: unknown> | ... | ... | ... | ... |
| asn | <ASnnnnn, or: unknown> | ... | ... | ... | ... |

## Not recorded

- <each field written as not recorded, and why>
```

| Field | Rule |
|---|---|
| `type` | `host`, `domain`, `application`, `model endpoint`, `MCP server`, `agent surface`, `data store`, `repository` or `other`: the types of Hank's asset-record template |
| `identifier` | the scope record's own text, character for character. No wildcard. |
| `in_scope` | `yes`. An asset the scope does not name is a sighting for part A, never an asset input. |
| `client_side_owner` | a role from a client document or the scope record. Never a person's private details. |
| `ai_specific_surface` | from an `ai-surface-inventory` that passed V1, or `not recorded` |
| `hosting_class`, `asn` | as in [baseline-and-refresh.md](baseline-and-refresh.md). `unknown` when the evidence does not say. |

Every row: a value of `not recorded` (or `unknown` for `hosting_class` and `asn`) takes confidence `n/a`, evidence `none` and sha256 `none`. Any other value takes confidence `high`, `medium` or `low`, a named source, an evidence file and its 64-hex sha256. One field, one source: never merge two sources into one cell.

## Lint ids for these files

| Id | Level | Finding |
|---|---|---|
| RP18 | FAIL | no Sightings table or no row; a sighting id not `X` and digits, or used twice; an empty name; `status` not `proposed`; `proposed_action` not one of the three; sha256 not 64 hex |
| RP19 | FAIL | a sighting with no Ownership evidence row; a row naming an unknown sighting; an empty claim; a bad `source_class`, sha256 or confidence |
| RP20 | FAIL | a `touches_target`, `executor` or `mode` column in the draft, or `in_scope` given as anything but `no` |
| RP21 | FAIL | the Fields table is missing, a field is missing or doubled, or a row breaks the rules above |
| RP22 | FAIL | no visible `recon:` line with a `REC-` id and a 64-hex sha256 |

The rest (RP00 to RP03, RP23) apply to every file: [plan-layout.md](plan-layout.md).
