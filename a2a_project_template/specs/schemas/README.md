# specs/schemas/

Payload contracts should be defined before implementation.

## Recommended Schemas

```text
intent
inventory
evidence
classification
plan
proposal
workspace_result
publish_result
skip_decision
```

See [PAYLOAD_EXAMPLES.md](PAYLOAD_EXAMPLES.md) for concrete examples that can be
adapted to a new domain.

## Contract Principles

- Include `schema_version`.
- Include `generated_by`.
- Preserve stable repository IDs.
- Keep skipped decisions explicit.
- Validate model outputs before applying them.

## Example Skip Decision

```json
{
  "schema_version": "1.0",
  "repo": "complete-repo",
  "decision": "skipped",
  "reason": "No README, description or topics action is required.",
  "actions": []
}
```
