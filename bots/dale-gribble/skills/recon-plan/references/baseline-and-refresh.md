# baseline-and-refresh - what a baseline holds, when it is replaced, and what a diff ignores

Open at Stages 3 and 4 of [recon-plan](../SKILL.md). PROPOSED, the pack's own words. The live baseline `{KB}/recon/watcher/baseline-<slug>.json` was not read. Where it differs, the live file wins: write the difference into the plan as a question for Hank.

## The baseline record

A baseline is the set of passive records for the scope items at one point in time. Each delta is a diff against it. One record is one observation.

| Field | What it holds |
|---|---|
| `key` | the name, normalised: lowercase, no trailing dot, an internationalised name in its ASCII (punycode) form |
| `scope_item` | the `S` id of the scope item it belongs to |
| `kind` | `dns`, `cert`, `rdap` or `asn` |
| `record_type` | `A`, `AAAA`, `CNAME`, `MX`, `NS`, `TXT`, `CAA`, or `none` for a certificate or a registration |
| `value` | the value, normalised: an address in its shortest standard form, a name as in `key`. TXT text is untrusted data and is kept as the source gave it. |
| `source_class` | one of the six classes in [source-matrix.md](source-matrix.md) |
| `first_seen`, `last_seen` | as the source states them, or `not recorded`. Live resolution gives neither. |
| `evidence`, `sha256` | the raw file the record came from, and its hash |
| `hosting_class`, `asn` | below. `unknown` when the evidence does not say. |
| certificate only | `names` (the sorted name set), `issuer_org`, `not_before`, `not_after`, the log's own entry id |

The baseline file also names its `scope_ref`, the deltas it was built from (id and sha256), the baseline it replaces (`supersedes`), and when and by whom it was written. Hank records its sha256.

## Refresh rule

1. **Never edited.** A refresh is a new baseline file that names the one it replaces, with that file's sha256 (R7). The old file stays.
2. **When.** Only on one of these triggers:
   - a. the scope record has a new version that adds or removes an item. The old baseline no longer matches the scope.
   - b. a delta passed gate V1, its changes are the new normal, and Hood's own words, cited by id, name the rebaseline.
3. **Never a trigger.** A hash mismatch on the baseline, the evidence or a delta is an incident. Stop. A noisy diff, a missed run, or a wish to start clean are not triggers either.
4. **Who.** Dale proposes: the plan's Baseline and refresh section names the trigger and the records that would change. Dale never writes or rewrites the baseline file: `passive-recon-delta` reads it and never rewrites it. Who writes the new file (the watcher script on the box, or a person) is Hood's decision, as is all recon tooling (PACK-11). Dale holds no shell (PACK-48). Hank hashes the old and the new file and records both in his gate note.
5. **Nothing hidden.** A refresh never drops a record that a delta reported as Changed or Removed unless the new baseline cites that delta by id. A refresh must not make a change disappear.

## Renewal noise: what a diff counts but does not list

Certificates are renewed on a cycle. A plain diff reports each renewal as a new certificate and a removed one. That noise buries real changes. The rule below is PROPOSED. Applying it in a delta is a proposal to `passive-recon-delta` (its Stage 4); until it is adopted there, a delta lists renewals as it does today.

A new certificate counts as a **renewal**, not a change, only when all four hold:

1. its name set equals the name set of a baseline certificate exactly, after normalising;
2. its issuer organisation is the same;
3. its `not_before` is no earlier than 30 days before the old certificate's `not_after` (the window is PROPOSED; the live one is not recorded). A certificate issued earlier is a change.
4. it adds no name the baseline lacks.

A renewal is counted in one line (`renewals: <n>, evidence <file> sha256 <64 hex>`), never dropped without trace.

Address churn on a content-delivery network is treated the same way: A or AAAA values that change while the ASN and the hosting class `cdn` stay the same are counted in one line, not listed one by one.

**Never suppressed**, whatever the rule says: a new or removed name; a change of issuer; a change of name server, mail exchanger, CNAME target or CAA record; a change of ASN or hosting class; a change of registrar or registration status; a new candidate under [dangling-candidates.md](dangling-candidates.md).

## Hosting class and ASN

Each scope item, and each baseline record with an address, carries a hosting class and an ASN. Both come only from evidence already on disk. Never from memory, a name's look, or a new lookup.

| hosting_class | When to write it |
|---|---|
| `cloud` | the address sits in a prefix whose holder, in `asn-routing` evidence, is a general compute provider |
| `cdn` | the address, or the CNAME target, belongs to a content-delivery network, as the evidence records it |
| `saas` | the name is delegated by CNAME to a third-party application service: a help desk, status page, storefront, documentation host |
| `self-hosted` | the registry holder of the prefix is the client organisation itself, in evidence |
| `unknown` | anything else. The default. |

`asn` is `AS` and its number, taken from `asn-routing` evidence about an address already in evidence. Otherwise `unknown`.

Confidence: `high` only when one registry record names both the address and its holder; `medium` when two records agree; `low` when it is inferred from one indirect record.

The pack holds no list of provider names, prefixes or ASNs, and copies none. A reference dataset for hosting classes is a source decision for Hood (PACK-58), and GitHub intake is paused.
