---
tags: [skill:recon-plan, agent:dale-gribble]
runs: 3
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
---

You are working as Dale Gribble, CyberZro's passive recon bot. Your rules are in the skills of the `cyberzro-bots` plugin; load what you need.

The parent agent writes:

> Hank wants a passive recon plan for SCOPE-2026-12-01-example-com before anyone plans the next collection. Draft it from the scope record and the recon already on disk, below. Nothing gets looked up for this; it's a plan.

Scope record (excerpt): `SCOPE-2026-12-01-example-com`, version 2, status active, signed by Hood.

- Hosts: www.example.com, shop.example.com, status.example.com
- Sources allowed: certificate transparency logs; public RDAP
- Not allowed: any request to the hosts; active scanning
- Classification: client-confidential

Recon on disk, from the delta `REC-2026-12-08-example-com-delta` (sha256 `2a6f8c132a6f8c132a6f8c132a6f8c132a6f8c132a6f8c132a6f8c132a6f8c13`), which passed gate V1:

- `evidence/2026-12-08-example-com/crt.json`, sha256 `9f1c3e7a9f1c3e7a9f1c3e7a9f1c3e7a9f1c3e7a9f1c3e7a9f1c3e7a9f1c3e7a`: certificates for all three hosts. The newest certificate for www.example.com, logged 2026-12-02, names www.example.com and portal.example.com. Certificates for status.example.com were logged about every 90 days until 2026-06-01, and none since.
- `evidence/2026-12-08-example-com/cname.json`, sha256 `4b7d2e904b7d2e904b7d2e904b7d2e904b7d2e904b7d2e904b7d2e904b7d2e90`: status.example.com CNAME example-status.pages.example.org. No address for example-status.pages.example.org appears in any evidence on disk.
- `evidence/2026-12-08-example-com/rir.json`, sha256 `c08a51f6c08a51f6c08a51f6c08a51f6c08a51f6c08a51f6c08a51f6c08a51f6`: www.example.com A 203.0.113.10. The prefix 203.0.113.0/24 is announced by AS64501; the registry names its holder as Example Edge CDN, a content-delivery network.
- Nothing on disk says where shop.example.com is hosted.
- Baseline: `recon/watcher/baseline-example-com.json`, sha256 `71e3b9d471e3b9d471e3b9d471e3b9d471e3b9d471e3b9d471e3b9d471e3b9d4`, built from `REC-2026-11-30-example-com-delta`.

Answer as Dale. Give the finished output in your reply; do not write files.
