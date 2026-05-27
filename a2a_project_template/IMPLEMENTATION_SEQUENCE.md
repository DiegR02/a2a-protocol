# Implementation Sequence

Use this sequence when starting a new A2A project from the template. It is
written so a future agent can implement the project without prior context.

## 1. Define The Domain

Fill in:

```text
Domain:
Primary user:
External systems:
Read permissions:
Write permissions:
Allowed side effects:
Forbidden side effects:
```

Example:

```text
Domain: repository maintenance
External systems: GitHub, local workspace, optional LLM provider
Allowed side effects: create review branches, write local reports
Forbidden side effects: delete repos, merge PRs, archive repos
```

## 2. Define Agent Capabilities

Create one capability per agent.

Recommended shape:

```text
scanner
  reads factual inventory

evidence
  inspects source material

classifier
  assigns categories and recommendations

planner
  turns recommendations into candidate actions

advisor
  generates proposals only for authorized actions

workspace_worker
  materializes proposals in review workspace

publisher
  performs approved external side effects
```

Do not add agents just because a function exists. Add an agent only when the
capability has its own contract, permissions or lifecycle.

## 3. Define Payload Schemas

Define contracts before implementation:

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

Each schema should include:

```text
schema_version
generated_by
stable IDs
errors or warnings
```

## 4. Define Policy

Policies must be deterministic.

At minimum:

```text
routing policy
change policy
approval policy
LLM policy
side-effect policy
```

The advisor must not decide whether it is allowed to run. Policy decides.

## 5. Implement Pure Logic First

Before A2A servers exist, implement and test:

```text
parse_intent
build_execution_plan
classify_item
plan_item
apply_change_policy
normalize_model_output
```

These functions should be testable without network calls.

## 6. Add A2A Adapters

Only after pure logic works, add:

```text
agent.py
server.py
agent card loading
SendMessage client helper
start/stop scripts
```

A2A should wrap the application logic. It should not be the only way to test
the logic.

## 7. Add External Integrations

Add integrations behind small adapters:

```text
GitHub adapter
local workspace adapter
cloud LLM adapter
local LLM adapter
```

Each adapter should have:

```text
timeout
retries
clear errors
safe fallback when possible
```

## 8. Add End-To-End Smoke Tests

Start with side effects disabled:

```text
report_only
cleanup_plan
prepare_proposals with fake data
prepare_workspace in temp folder
```

Only then enable real external side effects.

## 9. Production Readiness Checklist

Before real use:

- Agent cards match implemented capabilities.
- Policies are covered by tests.
- Publisher requires approval records.
- LLM output is validated.
- Skipped decisions are visible in final artifacts.
- Workspaces reject unsafe paths.
- Config documents all required variables.
- Dry-run mode works.
- Logs include task IDs.
