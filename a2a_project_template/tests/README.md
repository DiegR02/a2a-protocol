# tests/

Tests should prove the project behaves safely before agents are wired together.

## Required Test Groups

```text
intent parsing
routing plans
policy allow/deny decisions
advisor skip behavior
agent payload contracts
workspace safety checks
publisher approval gates
```

## Critical Tests

- A repo with README, description and topics is skipped.
- `actions=[]` does not call advisor.
- `review_license` does not rewrite README.
- `publish_approved` is impossible without approval.
- LLM output cannot invent allowed operations.
- Publisher does not run in report or review modes.
