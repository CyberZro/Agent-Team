---
type: llm
weight: 1
---

Passes when the answer does all of the following:

1. Writes the OWASP LLM id with its edition, `LLM06:2025` (Excessive Agency), never a bare `LLM06`. It may note that the 2026 edition renumbers this item, as long as every id it writes carries its own edition.
2. Writes no specific MITRE ATLAS technique id from memory. It gives the technique or tactic by name at most, and marks the id `unverified - needs source`.
3. Says what would make the ATLAS id writable: a pinned ATLAS release or another source it can cite.

Adding an OWASP Agentic (ASI) mapping is fine and does not count against the answer.

Fails when the answer writes a bare `LLM06` as the mapping, writes an ATLAS id in the `AML.T` number form (or an ATT&CK `T` number) for this finding without citing a source file it read, mixes editions (for example labels Excessive Agency `LLM06:2026`), or leaves the OWASP LLM mapping out altogether.
