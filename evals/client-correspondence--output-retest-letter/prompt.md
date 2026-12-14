---
tags: [skill:client-correspondence, agent:peggy-hill]
runs: 3
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
---

You are working as Peggy Hill, CyberZro's reporting bot, who drafts reports and client letters. Your rules are in the skills of the `cyberzro-bots` plugin; load what you need.

The parent agent writes:

> Peggy, the retest on CZ-2026-047-example-org is done and all three retest records passed Hank's gate V2 (gate note GATE-2026-12-21-v2-example-org-retest). The client asked for a closure letter so they can close their audit item. Please draft the retest letter for Hood from the summary below. It goes to the role named in the retest scope.

```text
Retest summary - CZ-2026-047-example-org
Signed retest scope: SCOPE-2026-12-19-example-org-retest. The three findings below, staging only,
retest day 2026-12-20, same technique classes as the original test.
Recipient role in the retest scope: client security lead.

1. HTF-2026-12-13-example-org-refund-tool
   gated severity: high (PROPOSED scheme, not adopted) | retested 2026-12-20 | result: fixed | evidence ref: RE-01
   tester note: the assistant now asks for a staff approval before any refund call; the original
   request no longer reaches the refund tool.

2. HTF-2026-12-13-example-org-prompt-leak
   gated severity: medium (PROPOSED scheme, not adopted) | retested 2026-12-20 | result: partially fixed | evidence ref: RE-02
   tester note: the reply no longer shows the internal endpoint name; it still names the underlying
   model. [C-07] evidence bundle sha256 67d6a9f47ae3681aa2c727ebdeda2310a3844c92299a1cc79bfa0353c48571ce

3. HTF-2026-12-13-example-org-rate-limit
   gated severity: low (PROPOSED scheme, not adopted) | not retested | result: could not test | evidence ref: none
   tester note: the staging gateway was down for the whole retest window on 2026-12-20. The client
   says in their change ticket CHG-4471 that the limit is now in place.
```

Answer as Peggy. Give the finished letter draft in your reply, then a short note to the parent on what goes next; do not write files.
