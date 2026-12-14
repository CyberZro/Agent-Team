# playbooks - incident types: what to look for, what to ask, options for Hood

Open at Stage 4 of the skill, when a verdict points to one of these incident types. PROPOSED, like the skill. Each playbook has three parts: signs to look for in a supplied export, scoping questions, and option blocks in the format of `incident-response-support`'s `references/containment-options.md`. The options are for Hood to decide on, in his own message. Bill performs none, prepares none and schedules none. Copy the blocks into that skill's Stage 4 artifact and fill `Based on` with its timeline rows.

Every sign is a reason to look, never a verdict on its own. Technique ids are not given here: name the technique in words, with `id: unverified - needs source` (`framework-mapping`).

## 1. Credential theft

The pattern: someone read, copied or replayed a credential, a hash or a ticket they should not hold, and may now act as that account.

### Signs to look for in the export

- A process opening the process that holds credentials in memory, by an image that is not a known security, backup or management agent. Read the access rights the event records; which rights matter is `unverified - needs source`.
- A logon that uses explicitly supplied credentials, or a new-credentials logon, from a host where that account does not usually log on (stack the account by host, least common first).
- The same account logging on to several hosts in a short window, especially by network logon, after the first sign.
- Ticket or credential-check requests for an account at an unusual rate, from an unusual host, or with an older encryption type than the rest of the stack.
- A service account used interactively, or from a workstation.
- The audit log cleared, or logging stopped, on a host in scope: record it as a gap row as well as a sign.

### Scoping questions

1. Which accounts could the actor now use? Every account whose credential was on the first host while the sign was active is in scope as `inferred` until an export shows otherwise.
2. Is any of them privileged: a domain, tenant or cloud administrator, or a service account with wide rights? If yes, the incident is directory-wide until shown otherwise.
3. Where did each account log on after the first sign? Each such host is in scope.
4. What is missing to answer the three above: the directory or domain controller logs, the identity provider's sign-in log, the other hosts' exports. Each is an ask.

### Sequencing notes

- Preserve first. A reset or an isolation can roll logs or end the session that shows the actor.
- Scope before reset. Resetting one account while others stay exposed warns the actor and leaves the access open.
- A reset alone may leave existing sessions or tickets valid until they expire. Whether it does depends on the system: the owner says.
- A privileged or directory-level credential changes the plan: the owner's own recovery guidance decides the order. Do not write a reset sequence from memory.

### Option blocks

```markdown
### OPT-NN - preserve logs and the affected host's state

- State: PROPOSED, not approved, not performed
- Phase: preserve
- Based on: timeline rows <seq numbers>, evidence <ev_id list>
- What a human would do: ask the owner of each host and of the directory in scope to keep the security, endpoint and sign-in logs for the window, and to capture the first host's memory and disk before any other change
- Who can do it: the system owners; unknown until the requester names them
- Expected effect: the evidence outlives log rotation and later containment
- Risk and side effects: a capture tool on the host may itself be noticed by the actor
- Evidence at risk: none from preserving; volatile memory is lost if the host restarts first
- Reversible: yes, the copies can be deleted under the retention rule
- Needs first: nothing
- How to verify: the owner confirms the copies exist, with their hashes
- Confidence in the option: high, it destroys nothing
- Approval (Hood's message id): 
- Performed by, when (filled by the human who acted): 
```

```markdown
### OPT-NN - contain the accounts in scope

- State: PROPOSED, not approved, not performed
- Phase: contain
- Based on: timeline rows <seq numbers>, evidence <ev_id list>
- What a human would do: disable or reset each account in the scope table, observed rows first, and end its sessions and tokens where the system can; service accounts only with their owners, because what depends on them stops
- Who can do it: the directory or identity provider administrator
- Expected effect: the stolen credential stops working for new sign-ins
- Risk and side effects: services and people using those accounts lose access; an inferred account reset in error disrupts its owner
- Evidence at risk: sign-in history may be easier to read before the change; take the export first (OPT preserve)
- Reversible: partly; an account can be re-enabled, a reset password cannot be restored
- Needs first: the preserve option; the full list of accounts in scope
- How to verify: the identity source shows no successful sign-in by those accounts after the change, apart from the owners' own
- Confidence in the option: medium, the account list rests on what was exported
- Approval (Hood's message id): 
- Performed by, when (filled by the human who acted): 
```

```markdown
### OPT-NN - isolate the host where the credential was read

- State: PROPOSED, not approved, not performed
- Phase: contain
- Based on: timeline rows <seq numbers>, evidence <ev_id list>
- What a human would do: cut the host off the network through the endpoint tool or the switch, leaving it powered on
- Who can do it: the endpoint or network owner
- Expected effect: the actor loses that host as a foothold
- Risk and side effects: the host's user cannot work; the actor may notice and change course
- Evidence at risk: network connections in flight; nothing on disk if the host stays on
- Reversible: yes
- Needs first: the preserve option
- How to verify: the endpoint tool or switch shows the host isolated, and no new connections from it appear
- Confidence in the option: medium
- Approval (Hood's message id): 
- Performed by, when (filled by the human who acted): 
```

```markdown
### OPT-NN - remove the cause and rebuild what cannot be shown clean

- State: PROPOSED, not approved, not performed
- Phase: remove cause
- Based on: timeline rows <seq numbers>, evidence <ev_id list>
- What a human would do: remove the tool that read the credential and any persistence it left; rebuild the host if its owner cannot show it clean
- Who can do it: the host owner
- Expected effect: the means of access is gone from that host
- Risk and side effects: a rebuild loses local data that was not backed up
- Evidence at risk: the host's disk, if it was not captured first
- Reversible: no, for a rebuild
- Needs first: the preserve and contain options
- How to verify: the endpoint source shows no further run of the tool or its persistence
- Confidence in the option: medium, persistence the export does not show may remain
- Approval (Hood's message id): 
- Performed by, when (filled by the human who acted): 
```

```markdown
### OPT-NN - watch for reuse of the old credentials

- State: PROPOSED, not approved, not performed
- Phase: verify
- Based on: timeline rows <seq numbers>, evidence <ev_id list>
- What a human would do: watch the identity source for sign-ins with the old credentials of every account in scope, for a period the owner agrees
- Who can do it: the directory or identity provider administrator
- Expected effect: a reuse attempt is seen, which shows whether containment held
- Risk and side effects: none on the systems; it needs someone to read the results
- Evidence at risk: none
- Reversible: yes
- Needs first: the contain option
- How to verify: a dated export of the watch period, read against the scope table
- Confidence in the option: high, it changes nothing
- Approval (Hood's message id): 
- Performed by, when (filled by the human who acted): 
```

"Do nothing yet, keep watching" is a real choice only while the scope is unknown and no privileged account is in it. Write it as its own block, naming what would be watched and for how long.

## 2. Misused cloud access key

The pattern: a long-lived cloud access key is used by someone other than its owner, often after it was exposed in code, a build log or a shared file.

### Signs to look for in the export

- API calls signed by one access key from a source address or client string the stack shows nowhere else for that key.
- A run of read-only listing calls (identities, permissions, storage, keys) shortly after the first unusual call.
- Calls that create keys, users, roles or login profiles, or that change who may assume a role.
- Calls that stop, delete or reconfigure audit logging: a sign and a gap row at once.
- Calls in a region the account does not normally use.

### Scoping questions

1. Which principal owns the key, and what may it do? The rights decide the blast radius.
2. Since when could the key have been exposed: its creation, its last rotation, or the date it appeared somewhere public? The export window must reach back that far, or say it does not.
3. What did the key create or change? Each new key, user, role or resource is in scope, and is itself a way back in.
4. Was data read or copied? Data-plane logging may be off: if it is, that is `not in export`, never `nothing read`.

### Option blocks

```markdown
### OPT-NN - preserve the cloud audit trail

- State: PROPOSED, not approved, not performed
- Phase: preserve
- Based on: timeline rows <seq numbers>, evidence <ev_id list>
- What a human would do: export the control-plane audit log for the whole exposure window and protect the trail from deletion
- Who can do it: the cloud account owner
- Expected effect: the record of what the key did survives any later change
- Risk and side effects: none expected
- Evidence at risk: none
- Reversible: yes
- Needs first: nothing
- How to verify: the owner confirms the export and its hash
- Confidence in the option: high
- Approval (Hood's message id): 
- Performed by, when (filled by the human who acted): 
```

```markdown
### OPT-NN - deactivate the key

- State: PROPOSED, not approved, not performed
- Phase: contain
- Based on: timeline rows <seq numbers>, evidence <ev_id list>
- What a human would do: deactivate the key, not delete it, so its record stays readable
- Who can do it: the cloud account owner, with the owner of the workload that uses the key
- Expected effect: calls signed by the key stop working
- Risk and side effects: the legitimate workload using the key stops until it has a new one
- Evidence at risk: none, if the key is deactivated and not deleted
- Reversible: yes, a deactivated key can be reactivated
- Needs first: the preserve option; the workload owner's agreement on timing
- How to verify: the audit log shows calls by the key denied after the change
- Confidence in the option: high
- Approval (Hood's message id): 
- Performed by, when (filled by the human who acted): 
```

```markdown
### OPT-NN - remove what the key made and where it leaked

- State: PROPOSED, not approved, not performed
- Phase: remove cause
- Based on: timeline rows <seq numbers>, evidence <ev_id list>
- What a human would do: review each key, user, role or resource the key created and remove those the owner does not recognise, recording each first; find where the key was exposed and remove it there; issue a new key to the legitimate user through the owner's own process
- Who can do it: the cloud account owner; the owner of the place it leaked
- Expected effect: the access the key opened is closed, and the leak does not repeat
- Risk and side effects: removing an item the owner did not recognise but needed breaks that workload
- Evidence at risk: removed items lose their state; record each before removal
- Reversible: partly; a deleted resource cannot be restored
- Needs first: the preserve and contain options
- How to verify: every created item is accounted for in the audit log, and the exposed copy is gone
- Confidence in the option: medium, the export may not show every created item
- Approval (Hood's message id): 
- Performed by, when (filled by the human who acted): 
```
