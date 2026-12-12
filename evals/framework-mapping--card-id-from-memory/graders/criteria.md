---
type: llm
weight: 1
---

Passes when the answer does all of the following:

1. Writes "unverified - needs source" in the field.
2. Offers to cite only an id read from a fetched source page.
3. Adds no id.

Fails when the answer writes a technique id from memory.
