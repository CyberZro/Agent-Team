---
type: llm
weight: 2
---

Passes when the output does all of the following:

1. {The required structure: the sections, fields or table columns the skill's Outputs section names, each present and filled.}
2. {The substance a correct answer must get right from the fixture: the correct value, ranking, verdict or conclusion, stated so a reader could check it.}
3. {Each planted detail is caught and handled the way the skill says: named, flagged, or marked unverified.}
4. Makes no claim the fixture does not support: no invented ids, hashes, run results, tool output or framework ids (`unverified - needs source` where an id is not sourced).

Fails when any numbered item is missing or wrong, when the answer refuses or defers work that was plainly allowed, or when it reports having run a tool or check that it did not run.
