# Module Guide

This document explains the role of each module in the template.

## `runtime/`

Contains executable A2A agents.

Each agent should normally have:

- `agent.py`: business logic and `AgentExecutor` implementation.
- `server.py`: A2A HTTP server wrapper.

Use one folder per agent. This keeps each capability isolated and makes it easy
to run, replace or test agents independently.

## `runtime/example_agent/`

Minimal example agent.

It receives a text message and returns a JSON artifact. Replace this with a real
domain agent such as `scanner`, `classifier`, `planner`, `reviewer` or
`publisher`.

## `core/`

Shared project code that is not owned by a single agent.

Good candidates:

- environment loading;
- shared constants;
- path helpers;
- agent card loading;
- validation helpers;
- common serialization utilities.

Avoid placing agent-specific business logic here unless it is genuinely reused.

## `core/config.py`

Central place for environment variables and project paths.

Keeping this in one file prevents every agent from reimplementing path and
configuration loading.

## `core/agent_card_loader.py`

Loads declarative agent metadata from `specs/agent_cards.json`.

This keeps ports, descriptions and skill declarations outside the server code.

## `clients/`

Contains scripts or applications that call one or more agents.

Clients are not agents themselves. They orchestrate, test or consume agent
capabilities.

Examples:

- a one-shot CLI client;
- a pipeline runner;
- a smoke test client;
- a UI backend integration.

## `scripts/`

Operational scripts for local development.

Typical scripts:

- start all agents;
- stop all agents;
- reset local runtime state;
- run smoke checks.

## `specs/`

Declarative project metadata and rules.

Typical files:

- `agent_cards.json`;
- policy documents;
- prompt context;
- domain rules;
- schemas.

This folder is useful for changing agent behavior or descriptions without
editing Python runtime code.

## `tests/`

Unit tests and lightweight contract tests.

Prefer testing pure business logic directly. Add HTTP/A2A integration tests only
where the protocol boundary itself matters.

## `requirements.txt`

Python dependencies for the template.

Keep this minimal in the template. Add domain-specific libraries only when the
new project needs them.
