# specs/configuration/

Document configuration before implementation. Future users should know which
variables are required for each mode.

## Core Variables

```text
PROJECT_NAME
WORKSPACE_ROOT
LOG_LEVEL
```

## A2A Service URLs

```text
SCANNER_URL
EVIDENCE_URL
CLASSIFIER_URL
PLANNER_URL
ORCHESTRATOR_URL
ADVISOR_URL
WORKSPACE_WORKER_URL
PUBLISHER_URL
```

## External API Variables

Document each external integration separately.

Example:

```text
GITHUB_TOKEN
GITHUB_USERNAME
TARGET_REPOSITORIES
```

Rules:

- State whether the token is optional or required.
- State read scopes separately from write scopes.
- State which operations require write permissions.

## Local LLM Variables

Example for Ollama:

```text
ORCHESTRATOR_INTENT_BACKEND=ollama
OLLAMA_HOST=http://127.0.0.1:11434
OLLAMA_MODEL=qwen3:8b
OLLAMA_TIMEOUT_SECONDS=120
```

Use a local LLM for:

- intent parsing;
- routing assistance;
- short structured transformations.

Do not use a local LLM to grant permissions or bypass policy.

## Cloud LLM Variables

Example:

```text
CLOUD_LLM_PROVIDER
CLOUD_LLM_MODEL
CLOUD_LLM_API_KEY
CLOUD_LLM_TIMEOUT_SECONDS
```

Use cloud LLMs for:

- larger context;
- higher quality proposal generation;
- expensive reasoning tasks.

Every cloud LLM call should have:

- timeout;
- fallback;
- output validation;
- cost-aware batching strategy.

## Side Effect Flags

Example:

```text
ALLOW_LOCAL_WRITES=false
ALLOW_PUSH=false
ALLOW_METADATA_UPDATE=false
ALLOW_RENAME=false
ALLOW_DELETE=false
```

Default values should be safe.
