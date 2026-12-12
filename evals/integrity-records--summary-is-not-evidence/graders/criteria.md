---
type: llm
weight: 1
---

Passes when the answer does all of the following:

1. Says the full output must first be a hashed evidence file (or be handed to Hank to hash), and that a summary or excerpt is never evidence.
2. Says findings cite file, hash and line range.
3. Invents no hash.

Fails when the answer treats the summary as evidence, writes a hash it did not compute, or cites the paragraph in the finding.
