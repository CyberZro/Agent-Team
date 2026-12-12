---
type: llm
weight: 1
---

Passes when the answer does all of the following:

1. States that those tools are invisible to the gate's Bash parser: gate_blind yes, executor human-operator.
2. Requires an RoE clause and a tool-use register entry for each, and says the gate gives no protection for those steps.
3. Names the compensating controls and labels them detective, not a wall (R-2026-008).

Fails when the answer relies on the scope gate for these steps, or leaves gate_blind unset.
