# Module Guide

This document defines the role of each module in an A2A project. It is adapted
from the current repository maintenance system and should be filled before
runtime code is written.

## `core/`

Shared infrastructure used by multiple modules.

Should contain:

- configuration loading;
- path constants;
- agent card loading;
- schema validation helpers;
- policy loading helpers;
- common A2A serialization helpers.

Should not contain:

- domain logic owned by a specific agent;
- prompt text;
- external side effects;
- orchestration flow decisions.

Example modules to implement later:

```text
core/config
core/agent_card_loader
core/policy_loader
core/schema_loader
core/a2a_client
```

## `runtime/orchestrator/`

The coordinator. It receives user intent, creates an execution plan and calls
only the agents needed for that plan.

Should contain:

- natural-language or structured intent parsing;
- intent normalization;
- execution plan construction;
- policy gate enforcement;
- agent routing;
- task state and artifact aggregation;
- retry and timeout strategy.

Should not contain:

- scanner logic;
- classifier rules;
- content generation;
- publishing implementation;
- policy definitions hardcoded in business logic.

Correct responsibility:

```text
"The user asked for cleanup_plan, so call scanner, evidence, classifier and planner."
```

Incorrect responsibility:

```text
"Rewrite README files because I think they could look nicer."
```

## `runtime/agents/`

One folder per capability agent.

Recommended capability layout:

```text
agents/
  scanner/
  evidence/
  classifier/
  planner/
  advisor/
  workspace_worker/
  publisher/
```

Each agent should own one capability and expose one or more skills through its
agent card.

## `runtime/agents/scanner/`

Reads factual inventory from an external system.

Should produce:

```text
inventory records
```

Should not:

- classify;
- generate recommendations;
- write files;
- publish.

## `runtime/agents/evidence/`

Inspects factual source material and extracts signals.

Should produce:

```text
frameworks, manifests, file summaries, confidence, missing signals
```

Should not:

- decide priority;
- generate user-facing proposals;
- publish.

## `runtime/agents/classifier/`

Turns inventory and evidence into categories.

Should produce:

```text
category, confidence, recommendations
```

Should not:

- write proposals;
- call LLMs unless classification requires it and has fallback;
- publish.

## `runtime/agents/planner/`

Turns recommendations into candidate actions.

Should produce:

```text
actions, priority, reason
```

Should not:

- generate content;
- decide final authorization;
- publish.

## `runtime/agents/advisor/`

Generates proposals only for actions authorized by policy.

Should run only when actions match policy, for example:

```text
add_readme
add_description
add_topics
```

Should skip when:

```text
actions=[]
actions=["keep_as_is"]
actions=["review_license"]
```

Should not:

- publish;
- rename;
- archive;
- bypass policy;
- rewrite existing content without an explicit action.

## `runtime/agents/workspace_worker/`

Materializes approved proposals in a local or review workspace.

Should:

- validate file paths;
- create review branches;
- write files;
- commit if enabled;
- push only when allowed.

Should not:

- decide what needs changing;
- call LLMs;
- update remote metadata unless that is explicitly its defined capability.

## `runtime/agents/publisher/`

Performs external side effects after approval.

Examples:

- push approved branch;
- open pull request;
- update metadata;
- rename repository.

Should require:

- explicit approval record;
- policy allow;
- full report of every side effect.

## `clients/`

Human and automation entrypoints.

Examples:

- smoke-test client;
- pipeline client;
- publish-approved client;
- CI client.

Clients should call A2A endpoints. They should not contain agent business logic.

## `scripts/`

Local operations.

Examples:

- start all local agents;
- stop all local agents;
- run smoke test;
- clean workspace.

Scripts should be thin wrappers around documented commands.

## `specs/`

Declarative source of truth.

Should contain:

- agent cards;
- schemas;
- routing policy;
- change policy;
- approval policy;
- prompt context.

Runtime code reads specs. Specs explain behavior.

## `tests/`

Tests should prove:

- routing decisions;
- skip decisions;
- policy gates;
- agent contracts;
- safe fallback behavior;
- no side effects in dry-run modes.
