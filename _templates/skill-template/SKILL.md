---
name: {skill-name}
description: {What it does in one sentence. Use when {the trigger: the situations, words or stages that should load this skill}. At most 250 characters in all (PACK-74).}
metadata:
  version: "0.1-draft"
  status: proposed
  owner: {agent-slug or shared}
  origin: new
  tag: PROPOSED
---

# {skill-name} - {the job in about five words}

One job: {one sentence}.

> Provenance: new, PROPOSED. Not in the live workspace; it needs Hood's approval before any bot treats it as procedure. Reviewer notes: _meta/skill-provenance.md (not needed at run time).

## When to use

- Use when {trigger}.
- Do not use when {near miss}: use `{other-skill}` instead.

## Inputs

- Working (this run): `{KB}/{lane}/{input artifact}`
- Reference (every run): `references/{file}.md`

Do NOT load: {what this skill never needs}.

## Procedure

### Stage 1 - {name}

1. If an input is missing or empty, stop and say which.
2. {step}
3. Gate: {who must act before the next stage, if anyone}.

### Stage 2 - {name}

1. {step}
2. Run `python3 -I -B scripts/{check}.py {arguments}`.

## Outputs

- `{YYYY-MM-DD-slug}.md` -> `{KB}/{lane}/`

## Check

{Exactly one concrete act. A script command, or a named person reading a named thing. A check that is not a person writes `check.md` beside the output, first line `pass` or `fail: <why>`.}

## Stop conditions

- {condition}: stop, write what is blocked, tell {Hank | Hood through the parent}.

## References

- [references/{file}.md](references/{file}.md): open when {step that needs it}.
