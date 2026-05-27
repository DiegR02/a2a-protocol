# runtime/agents/

This folder will contain one subfolder per agent in a real implementation.

## Agent Folder Convention

```text
agents/<agent_name>/
```

Use snake_case for internal folder names:

```text
scanner
evidence
classifier
planner
advisor
workspace_worker
publisher
```

Use capability-oriented public names in agent cards:

```text
Repository Scanner Agent
Repository Evidence Agent
Repository Classifier Agent
Repository Planner Agent
Repository Advisor Agent
Repository Workspace Worker Agent
Repository Publisher Agent
```

## Agent Contract

Each agent should define:

- purpose;
- accepted input;
- produced output;
- required permissions;
- refusal rules;
- artifact names;
- expected errors.

## Boundary Checklist

Before implementing an agent, verify:

- It owns one primary capability.
- It can be tested without the orchestrator.
- It does not call unrelated agents directly.
- It does not perform side effects outside its role.
- It returns structured artifacts.
