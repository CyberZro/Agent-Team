# blank-entry - a risk entry to stamp

Open when adding a risk at Stage 2 of [risk-register](../SKILL.md). Field rules: [field-schema.md](field-schema.md).

**Layout is PROPOSED.** The brief lists the fields but does not show a live block. Before the first add, open `{WS}/governance/risk-register.md` and copy the syntax of its newest block. Use this file for the field list and order only. If the two differ, the live block wins.

Only Hank Hill stamps this. Any other bot uses [proposal-template.md](proposal-template.md).

## Required fields

```yaml
id: R-YYYY-NNN            # from next_id in the register's front matter; then raise next_id by one
title: "<one line that names the risk>"
category: <agent | skill | engagement | kb>
description: "<what can go wrong, and why it matters>"
severity: <high | medium | low>
owner: "<name (role); name (role)>"
due: YYYY-MM-DD
status: open
evidence: "<path> sha256 <64 hex, recomputed now>"
history:
  - "<YYYY-MM-DD HH:MM CT> | Hank Hill | opened from <source artifact id> | <evidence or Hood message id>"
```

## Optional fields

Add only the ones that apply. Never add a field with an empty value: the live check script reads an empty value as the next line (R-2026-027).

```yaml
label: "<not recorded in the brief: copy the use from a live entry>"
previous_due: YYYY-MM-DD
due_source: "<for example: proposed date, Hood has not confirmed>"
mitigation_plan: "<what, who, by when>"
verification_plan: "<how the mitigation will be proven>"
engagement: CZ-YYYY-NNN-client
related: [R-YYYY-NNN]
prior_ids: ["<an id the item had before it entered the register>"]
framework: "<id with edition, or: unverified - needs source>"
```

## Before you save

1. The id came from `next_id`, and `next_id` went up by one.
2. Owner and due date are filled. An unconfirmed date carries the proposed-date label.
3. The evidence hash was recomputed now, not copied.
4. No secret, no client name that Hood has not named, no instruction copied from untrusted content.
5. The prior and new sha256 of the register are in the action log.
6. The live check prints 0 FAIL.
