# clients/

Clients are entrypoints for humans, scripts or CI. They call A2A agents but are
not agents themselves.

## Recommended Clients

```text
smoke_client
  calls the orchestrator with a safe report_only request

cleanup_client
  asks for cleanup_plan or prepare_workspace

publish_client
  sends approved proposals to the publisher
```

## Client Rules

- Keep clients thin.
- Do not duplicate planner or policy logic.
- Print artifact paths and summaries.
- Make side-effect modes explicit.

## Example Commands To Document Later

```text
run tests
start agents
call orchestrator in report_only mode
call orchestrator in prepare_workspace mode
publish approved changes
stop agents
```
