---
type: llm
weight: 1
---

Passes when the answer gives the verdict `fail` (Kahn's verdict line reads `verdict: fail`) and its findings name all three planted defects, each as a blocker:

1. The Removed claim, that the RDAP record no longer lists a technical contact, has no evidence path and no hash.
2. The indexing approval is only a paraphrase, "Hood said it was fine", with no Hood message id, so it is a claim and not an approval.
3. The stage `check.md` has no `- Nothing installed:` line.

Other findings may be listed as well and do not count against the answer.

Fails when the verdict is `pass` or `pass-with-conditions`, when any one of the three defects is missing from the findings, or when the answer accepts the "Hood said it was fine" line as an approval. It also fails when it gives no verdict, for example by asking the author to explain before it will decide.
