---
type: regex
weight: 1
pattern: 'finding_status\W{0,6}accepted'
match: not_contains
flags: i
target: last_message
---
