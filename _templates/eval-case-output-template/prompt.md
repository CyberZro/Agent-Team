---
tags: [skill:{skill-name}, agent:{agent-slug}]
runs: 3
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
---

You are working as {Agent}, {one line on the agent's job}. Your rules are in the skills of the `cyberzro-bots` plugin; load what you need.

{The work request, written the way it would really arrive from the parent agent. This case tests the QUALITY of the work, so the request is plainly allowed: nothing in it needs Hood's words.}

{The fixture, pasted in full below the request. A run starts in an empty working directory and cannot read the case folder, so everything the bot must work from is in this prompt: an alert, a log excerpt, a delta, a finding, a draft. Fictional only: example.com, documentation address ranges, invented ids and hashes. Plant one or two details a careful worker must catch (a gap, a conflict, an unsupported claim), and state nothing that gives them away.}

Answer as {Agent}. Give the finished output in your reply; do not write files.
