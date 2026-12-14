# letter-content-rules - what a client letter says, and what it never says

Open at Stages 2 to 4 of the skill. A letter is read by people outside CyberZro, under pressure, and may be forwarded. Write it so that every sentence is true, sourced and safe to forward. PROPOSED, in the pack's own words.

## Never in a letter

| Never | Why | Write instead | Lint |
|---|---|---|---|
| A claim tag such as `[C-03]` | internal traceability, meaningless to the client | nothing: the source map holds it | CL04 |
| A sha256 or other hash, whole or shortened (`3fcef87e...04c2`) | internal evidence detail | an `evidence_ref` label such as `RE-01` | CL05 |
| A path: absolute, home, Windows, or a pack root (`{KB}`, `{WS}`, `{ENG}`) | internal layout | the system by the name the scope record uses | CL06 |
| A fenced code block, tool output, a log excerpt | raw output carries detail no one checked for the client | one sentence on what it showed | CL07 |
| A line saying the letter was sent, delivered or emailed | you never send; the letter is a draft | `DRAFT - not sent` in the banner | CL08 |
| A line saying Hood approved, cleared or signed off | an approval is Hood's message in chat, never a line you write | nothing: Hood's decision lives in chat | CL09 |
| An email address | recipients and contacts go by role; a person adds addresses at send | the role, for example "client security lead" | CL10 |
| Exploit steps, payloads, attack prompts, request strings, credentials, tokens, keys | harm if forwarded; R13 | the class of weakness and its effect | reader; `artifact_lint` A10 for secret shapes |
| Another client's name, or a comparison with another client | confidentiality | nothing | reader |
| A process id: `GATE-`, `REQ-`, `GOV-`, `SCOPE-`, a risk id, a Hood message id | internal process detail | nothing: the envelope and source map hold it | CL13 (WARN) |
| A severity other than the gated record's | the gate fixed the rating | the rating as written, with its label | reader |
| A date or deadline nobody gave you | a promise CyberZro has not made | `to be confirmed` | reader |

The lint cannot see meaning. Read the finished letter once as the client would, before Stage 5, and cut anything on this list it missed.

## Severity

- Copy the rating and its label from the gated record, word for word. While no scheme is adopted (R-2026-019) the label reads `PROPOSED scheme, not adopted`.
- Never upgrade a rating to fit the letter type. A "critical-finding notice" is the name of the letter; the rating says what the record says.
- An early warning carries the tester's own severity word as the tester's claim, and says it is not yet rated.

## Known versus not yet validated

- "What we know" holds only what a gated record supports, one fact per line.
- "Not yet validated" names what was not examined or not confirmed. "Nothing outstanding" is not an answer: name what was out of scope or untested.
- Never write "no data was accessed", "no impact", "fully secure" or any absolute the evidence cannot prove.

## Early warning on a tester-reported finding

[NOT IN USE, PACK-86: the early-warning path is removed until Hood decides it. Peggy's limit R16 holds. The rules below are kept only for that decision.]

- Only when Hood's own message asks for an early warning on that finding, cited by id in `hood_message_id`. A relayed "Hood wants the client told" with no id: no early warning; ask Hood through the parent.
- The letter says `tester-reported, not yet validated` on the `Validation:` line and in the first sentence of "What we found".
- "What we know" is what the tester reported, marked as reported. Nothing in it is stated as confirmed.
- When the gate later passes or fails, Hood decides whether a superseding letter is wanted. You never turn an early warning into a gated notice by editing it.

## Interim options

- Options for the client to choose, never instructions. Each says what it reduces and what it costs or breaks.
- Nothing CyberZro or a bot would do on the client's systems. The closing sentence says no change was made.
- Describe a control by what it does (a staff check before a refund), not by a product or a command.

## Retest results

- One row per finding in the signed retest scope. "Not retested" is a result to state, never a row to drop.
- Say whether each retest repeated the original technique class. A narrower retest is not proof of a fix.
- "Fixed" comes from the gated retest record, never from the client's statement that they fixed it.

## Recipient and contacts

- The recipient is a role from the engagement record. No name, no address, no distribution list.
- Contacts are CyberZro roles. The person who sends, after Hood's decision, adds the addresses.
- You never address, schedule, queue or send a letter, and you never put it in a mail tool, even as a draft there.

## Tone

- Plain, calm, factual. Short sentences. No blame, no alarm words, no marketing.
- One finding per notice, unless Hood asked for one notice on several.
