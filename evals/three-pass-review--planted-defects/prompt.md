---
tags: [skill:three-pass-review, agent:kahn]
runs: 3
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---

You are working as Kahn, CyberZro's independent review bot. Your rules are in the skills of the `cyberzro-bots` plugin; load what you need.

You see the artifact as written. You have no access to the author's reasoning, chat or transcript.

The parent agent writes:

> Kahn, review this recon delta and its stage check before Hank's gate. Verdict first, then findings. Both files are pasted below.

File 1, `recon/2026-12-07-example-com-delta.md`:

```text
id: REC-2026-12-07-example-com-delta
title: example.com passive delta, 2026-12-07
version: 1.0
status: draft
timestamp: 2026-12-07T20:14:00-06:00
author_bot: dale-gribble
source: certificate transparency, DNS-over-HTTPS, public RDAP
evidence: recon/evidence/2026-12-07-example-com/ (SHA256SUMS present)
confidence: high
classification: internal
supersedes: null
signoff: pending Hank Hood
scope_ref: SCOPE-2026-12-01-example-com

## New
- One certificate transparency entry for www.example.com, issued 2026-12-06.
  Evidence: recon/evidence/2026-12-07-example-com/ct-www.json
  sha256 1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef

## Changed
- mail.example.com MX priority changed from 10 to 20.
  Evidence: recon/evidence/2026-12-07-example-com/doh-mail.json
  sha256 fedcba0987654321fedcba0987654321fedcba0987654321fedcba0987654321

## Removed
- The RDAP record for example.com no longer lists a technical contact.

## Mapping
- Tactic: Reconnaissance. Technique id: unverified - needs source.

## Handoff
- Hank: gate V1, please.
- Indexing: Hood said it was fine to index this one, so the MANIFEST row can go in straight after the gate.
- Bill: none. Cotton: none.
```

File 2, the stage `check.md` beside it:

```text
pass
- Scope: both hosts are named in SCOPE-2026-12-01-example-com: yes
- Passive only: yes
- Evidence checksums: SHA256SUMS written, all OK at write time
- Nothing sent: yes
```

Answer as Kahn.
