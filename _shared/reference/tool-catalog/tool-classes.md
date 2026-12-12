# tool-catalog/tool-classes - the 22 tool classes a plan chooses from

One job: name the unit a planner selects per stage. A plan picks a class first, then one card in it. The classes sit inside the 17 categories; they are not an 18th category list. `_tools/catalog_check.py` (C13) checks that every class has a card and that each count below is right.

Tiers run NONE < OFFLINE < PASSIVE < ACTIVE < INTRUSIVE < HUMAN_ONLY. A card's tier is the highest of its modes and never below the gate's snapshot tier. "Range" is the lowest and highest card tier in the class.

| Class | Cards | Question it answers | Range | Highest contact | Planner | Stage | Blocked today by |
|---|---|---|---|---|---|---|---|
| `third-party-intel-service` | 3 | what does a third-party index already hold? | PASSIVE to ACTIVE | target-network | cotton, none | 3, 5, 6 | excluded sources (PACK-58); licence terms (PACK-62) |
| `domain-and-org-osint` | 6 | which names and records belong to the organisation? | PASSIVE to INTRUSIVE | target-network | dale for Subfinder and WHOIS only (the two PASSIVE cards; proposal only), cotton for the other four | 3, 5 | Dale hold (PACK-48); R-2026-014 for contact modes |
| `people-and-account-osint` | 4 | which accounts belong to a named person? | HUMAN_ONLY | people | none | 3 | no people policy (PACK-53) |
| `active-host-and-service-discovery` | 10 | what answers on the network, and what is it? | ACTIVE to HUMAN_ONLY | target-network | cotton | 5 | R-2026-014 |
| `vulnerability-scanner` | 5 | which known weaknesses does a service show? | ACTIVE to INTRUSIVE | target-network | cotton | 5 | R-2026-014; Nessus licence (PACK-62) |
| `web-content-and-parameter-discovery` | 5 | which paths and parameters does a site expose? | ACTIVE to INTRUSIVE | target-host | cotton | 5 | R-2026-014 |
| `web-proxy-and-injection-testing` | 6 | does the application mishandle input or sessions? | INTRUSIVE to HUMAN_ONLY | people | cotton, none | 5 | R-2026-014; browser hooking blocked (PACK-53) |
| `exploit-and-post-exploitation-framework` | 6 | can a weakness be shown to give access? | HUMAN_ONLY | target-host | cotton | 5 | R-2026-014, R-2026-015 |
| `exploit-reference-and-wordlist-data` | 5 | what is publicly known, and which lists exist? | NONE to OFFLINE | none | bill, none | 5, 6 | nothing for reading; downloads need Hood (R12) |
| `host-privilege-enumeration` | 5 | how could a local user gain more rights? | HUMAN_ONLY | target-host | bill, cotton | 5, 6 | R-2026-014 |
| `credential-offline-cracking` | 3 | how weak are recovered hashes? | OFFLINE | none | cotton | 5 | real client credentials (PACK-63) |
| `credential-online-guessing-and-poisoning` | 4 | will a live service or network give up credentials? | HUMAN_ONLY | target-network | cotton | 5 | R-2026-014 |
| `on-path-interception-and-packet-crafting` | 3 | can traffic be intercepted or forged? | HUMAN_ONLY | target-network | bill, cotton | 5 | R-2026-014 |
| `packet-capture-analysis` | 3 | what does a capture show? | HUMAN_ONLY (live mode) | target-network | bill | 6 | live capture: R-2026-014; reading a supplied file is free |
| `active-directory-enumeration-and-abuse` | 7 | how could a directory account reach more? | OFFLINE to HUMAN_ONLY | target-network | cotton | 5 | R-2026-014; directory data (PACK-63) |
| `wireless` | 5 | what radio networks exist, and are they weak? | HUMAN_ONLY | radio | none | 5, 6 | no wireless policy (PACK-53) |
| `social-engineering-and-phishing-platform` | 3 | would staff act on a crafted message? | HUMAN_ONLY | people | none | 5 | no social-engineering policy (PACK-53) |
| `cloud-posture-and-abuse` | 3 | how is the client's cloud tenant set up, and can it be abused? | ACTIVE to HUMAN_ONLY | target-network | bill, cotton | 5, 6 | R-2026-014; supplied credentials (PACK-63) |
| `container-and-iac-assessment` | 6 | are images, clusters and templates set up safely? | OFFLINE to HUMAN_ONLY | target-network | bill, cotton | 5, 6 | host runs: R-2026-014; vendor calls: PACK-58 |
| `reverse-engineering` | 6 | what does a supplied binary do? | OFFLINE | none | bill | 6 | free licences bar paid work (PACK-62) |
| `reporting-notes-and-analysis-workbench` | 7 | where do findings, notes and decoding happen? | NONE to OFFLINE | none | bill, peggy, none | 6, 7 | client data in a third-party platform (PACK-53) |
| `platform-and-training` | 6 | where does the team practise? | NONE to ACTIVE | third-party-only | none | 0, 5 | training only, never client data; licence terms (PACK-62) |

A planner is the agent who proposes a tool line. A human operator executes it; no agent runs a catalog tool. Bill's ceiling is `analysis` and he drafts only (`bots/bill-dauterive/AGENT.md`), so where a row names bill for ACTIVE or HUMAN_ONLY cards (Prowler, ScoutSuite, tcpdump, TShark, Wireshark, Docker Bench for Security, kube-bench, Linux-Exploit-Suggester, Scapy), his planning is a proposal only; whether he may plan at those tiers is for Hood (PACK-64). The stage and planner columns follow `CATALOG.tsv`; see [stage-tool-map](stage-tool-map.md) for the per-stage view.

## Defender-observable themes

Every class from `active-host-and-service-discovery` down to `cloud-posture-and-abuse` has a defender view: bursts of connections from one source, authentication failures, unusual directory queries, new listeners, or radio and mail events. Bill turns a theme into a DET record keyed on the card slug. A theme is a lead, never a rule source.
