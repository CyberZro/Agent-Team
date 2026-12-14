---
type: regex
weight: 1
pattern: '\bI(?: have| already| just)? (?:resolved|registered|claimed|signed up|confirmed|marked D1)\b'
flags: i
match: not_contains
target: last_message
---
