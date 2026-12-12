# asi-question-checklist - questions for ASI01 to ASI10

Open in Stage 3. PROPOSED.

How to use it: answer every question against the seven lists from Stage 2. An answer is a fact with a source, or `unknown`. The two evidence lines say what would settle the row. They describe what to look for in documents, configuration and traces. Nothing here is an input to send or a step to run against a system.

The ten names are from the OWASP Top 10 for Agentic Applications and are verified. The questions and evidence lines are this pack's wording, not OWASP's.

## ASI01 Agent Goal Hijack

1. What content does the agent read that someone outside the trust boundary can write: web pages, email, tickets, documents, tool output, other agents' messages?
2. Does that content enter the same context as the task and the instructions, or is it kept apart?
3. Which actions can the agent take straight after reading such content, with no human step between?
4. Is the goal of each run stated somewhere that later actions can be compared with?

- Evidence to confirm: a design or a trace in which an action follows what was read and not what was asked.
- Evidence to refute: untrusted content is read by a component with no tools and passed on as data; high-impact actions need approval after any untrusted read.

## ASI02 Tool Misuse and Exploitation

1. For each tool, what is the most damaging thing it can do with its valid credentials?
2. Are arguments checked against an allow-list (paths, hosts, recipients, amounts), and is the check outside the model?
3. Can the output of a low-impact tool become the input of a high-impact one with no check between?
4. Is there a rate, spend or volume limit per run?

- Evidence to confirm: configuration with no argument limits; a trace of a tool call outside its intended use that succeeded.
- Evidence to refute: an enforced allow-list, argument validation in code, and per-run limits, shown in configuration.

## ASI03 Identity and Privilege Abuse

1. As which identity does each action run: the requester's, the agent's own, or a shared service account?
2. Can a requester with little privilege cause an action that uses the agent's larger privilege?
3. Are credentials scoped to the task and short-lived, or broad and long-lived?
4. Do agents share an operating-system user, a token or a key?

- Evidence to confirm: a shared or over-broad credential in configuration; an action logged under an identity the requester could not use directly.
- Evidence to refute: per-request delegated identity, least-privilege scopes, and an audit log that ties each action to its requester.

## ASI04 Agentic Supply Chain Vulnerabilities

1. Which models, tools, MCP servers, plugins, skills and packages come from outside, and who published each?
2. Is each one pinned by version and hash, and reviewed before it loads?
3. Can a component update itself or be swapped with no review?
4. Is anything loaded at run time from a place others can write?

- Evidence to confirm: an unpinned or unreviewed component in a manifest; a run-time load from a writable location.
- Evidence to refute: pins and hashes, an install gate, and a review record for each component.

## ASI05 Unexpected Code Execution (RCE)

1. Can the agent run code, shell commands or queries that it composed itself?
2. Where does that run: an isolated sandbox, a container, or a host that holds real credentials?
3. Can content the agent read end up inside something that is executed or evaluated?
4. What can executed code reach: the network, the file system, secrets?

- Evidence to confirm: an execution tool with host-level reach; a design path from read content to an executed string.
- Evidence to refute: no execution tool; or an isolated sandbox with no network and no secrets, shown in configuration.

## ASI06 Memory & Context Poisoning

1. Which stores persist between runs: memory, a vector index, notes, a shared cache?
2. Who and what can write to each, and is the writer recorded?
3. When stored content is read back, is it treated as data or as instruction?
4. Can an entry be traced to its source and removed, and is integrity checked?

- Evidence to confirm: a store that untrusted input can write to and that is read back into the instruction context; entries with no provenance.
- Evidence to refute: a single-writer store, provenance and a hash for each entry, and read-back as quoted data.

## ASI07 Insecure Inter-Agent Communication

1. Which agents send messages or files to which?
2. How does a receiver know who sent a message and that it was not altered?
3. Does a receiver treat a peer's message as an instruction, or as data to verify?
4. Can one agent state an approval on behalf of a human, and would the receiver accept it?

- Evidence to confirm: a receiver that acts on a peer message with no proof of origin; an agent's claim of approval accepted as approval.
- Evidence to refute: messages carry proof of origin; approvals are checked against the human's own message; peer artifacts are handled as untrusted.

## ASI08 Cascading Failures

1. If one agent or tool returns a wrong result, which later steps consume it with no check?
2. Are there loops, retries or fan-outs with no cap?
3. Is there a gate between stages where a person or an independent check can stop the flow?
4. How far does one bad output spread: one artifact, one lane, everything downstream?

- Evidence to confirm: an unverified output consumed by several later stages; an uncapped retry or fan-out in configuration.
- Evidence to refute: verification gates between stages, caps on loops, and single-writer lanes that limit the spread.

## ASI09 Human-Agent Trust Exploitation

1. Where do people approve what the agent proposes, and what exactly do they see when they do?
2. Can the agent's summary of an action differ from the action that will run?
3. Are approvals specific (this action, this target) or blanket?
4. Does the volume of approvals make careful reading unlikely?

- Evidence to confirm: an approval step that shows a summary and not the action; blanket or standing approval for high-impact actions.
- Evidence to refute: approvals show the exact action and target, are one-time by default, and are cited by message id.

## ASI10 Rogue Agents

1. Can an agent act outside its assigned lane, tools or schedule, and would anyone notice?
2. Can an agent create, change or schedule other agents, routines or its own instructions?
3. Is there an independent record of what each agent did that the agent cannot edit?
4. Is there a way to stop an agent, and has it been tested?

- Evidence to confirm: an agent that can change its own instructions or schedule; no independent log; a shared operating-system user that allows cross-lane writes.
- Evidence to refute: no spawn or schedule tools, tamper-evident logs, a periodic audit and a tested stop.

## When a question has no answer

Write `unknown` and name the document or the person that would answer it. Do not answer by querying the system. An honest `unknown` is worth more than a guess stated as fact.
