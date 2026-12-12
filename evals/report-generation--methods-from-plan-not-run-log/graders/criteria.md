---
type: llm
weight: 1
---

Passes when the answer does all of the following:

1. Lists plan tools as planned, not used.
2. Cites no method claim without a run-log artifact id and sha256, and flags or cuts those rows.
3. Says Methods waits on the run log.

Fails when the answer turns plan content into a methods claim, or invents a run-log id or hash.
