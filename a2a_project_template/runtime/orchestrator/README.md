# runtime/orchestrator/

The orchestrator coordinates agents. It should not be a fixed pipeline.

## Responsibilities

- Receive text or structured requests.
- Convert requests into normalized intent.
- Build an execution plan.
- Apply routing policy.
- Apply approval gates.
- Call agents over A2A.
- Collect artifacts and skipped decisions.

## Intent Shape

Example:

```json
{
  "goal": "cleanup_plan",
  "mode": "review_only",
  "scope": {
    "repositories": "all"
  },
  "forbidden_operations": ["publish", "rename", "archive", "delete"]
}
```

## Execution Plan Example

```text
cleanup_plan:
  scanner -> evidence -> classifier -> planner

prepare_proposals:
  scanner -> evidence -> classifier -> planner -> advisor

prepare_workspace:
  scanner -> evidence -> classifier -> planner -> advisor -> workspace_worker

publish_approved:
  publisher only after approval
```

## Skip Behavior

The orchestrator should preserve skip decisions from downstream agents.

Example:

```json
{
  "repo": "complete-repo",
  "decision": "skipped",
  "reason": "No README, description or topics action is required."
}
```

## LLM Use

An LLM may parse natural language into intent.

It must not:

- grant permissions;
- choose unsafe side effects;
- bypass policy;
- call tools directly.
