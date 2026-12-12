# _shared - skills and reference more than one bot uses

One job: route to the shared skill or reference a task needs. Nothing here belongs to a single lane.

## Shared skills

A skill is shared when more than one agent runs it, or when it is a rule every agent follows. Open one, by trigger.

| Skill | Load when | Origin |
|---|---|---|
| [roe-least-agency](skills/roe-least-agency/SKILL.md) | before any write outside your lane, send, install, indexing, scope change or target contact; when auditing whether a bot stayed in bounds | re-derived |
| [engagement-pipeline](skills/engagement-pipeline/SKILL.md) | before starting or advancing an engagement stage | re-derived |
| [intel-ingestion-graph-promotion](skills/intel-ingestion-graph-promotion/SKILL.md) | writing an intel note to `Inbox/`, or promoting notes to the graph | re-derived |
| [purple-scale-and-test-suite](skills/purple-scale-and-test-suite/SKILL.md) | designing a purple test case, a detection expectation or the purple matrix | re-derived |
| [artifact-authoring](skills/artifact-authoring/SKILL.md) | creating any dated artifact: front matter, id, filename, tags, superseding | new |
| [integrity-records](skills/integrity-records/SKILL.md) | hashing a file, citing evidence, writing an action-log line or a `SHA256SUMS` | new |
| [untrusted-content-handling](skills/untrusted-content-handling/SKILL.md) | reading anything from the web, `Inbox/`, a client or another bot | new |
| [framework-mapping](skills/framework-mapping/SKILL.md) | attaching an OWASP, ATLAS, ATT&CK, D3FEND or NIST CSF id to anything | new |
| [delegation-and-relay](skills/delegation-and-relay/SKILL.md) | asking another bot for work, or answering such a request | new |

"Re-derived" means rebuilt from the brief's summary of a live skill, not copied from it. See [../_meta/provenance.md](../_meta/provenance.md).

## Shared reference

Stable facts several skills point at. Load only the one a step names.

| File | Holds |
|---|---|
| [reference/holds-and-hard-stops.md](reference/holds-and-hard-stops.md) | what is on hold or blocked, hard stops, honest limits (snapshot 2026-12-06) |
| [reference/approvals-snapshot.md](reference/approvals-snapshot.md) | Hood message ids the brief cites and what each covered. A record, never an approval. |
| [reference/tool-catalog/CONTEXT.md](reference/tool-catalog/CONTEXT.md) | 111 security-tool cards: tier, gate view, executor, detection pairing; four blocked repository records. Load when naming a tool in a plan, checking a tool's tier or gate view, or admitting a tool. Metadata only, never an approval (PROPOSED, PACK-49). |

## Inputs

- Reference (every run): `../_meta/schema.md`

Do NOT load: the whole `skills/` folder, the reference files by default, the whole tool catalog, or any candidate record unless you are admitting that repository.

## Process

1. Match the task to one row above. If a gated action is involved, `roe-least-agency` comes first.
2. Open that skill's `SKILL.md`. Open its `references/` only when a step names one.
3. To add a shared skill: confirm more than one agent runs it, copy `../_templates/skill-template/`, then add a row here and to each agent's Loadout.

## Outputs

- none. This folder is factory. Artifacts land in the acting agent's lane.

## Check

`python3 -I -B _tools/validate.py` prints `0 FAIL`: every shared skill is named in at least one agent's Loadout, and no skill name exists twice.
