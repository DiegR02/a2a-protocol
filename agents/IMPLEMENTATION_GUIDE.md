# Implementation Guide

This guide explains how the project is implemented and how to rebuild it from
scratch later. It focuses on libraries, code structure and implementation
decisions.

## Core Libraries

### `a2a-sdk`

Used to expose each component as an A2A agent.

Main concepts used:

- `AgentExecutor`: base class for agent execution logic.
- `RequestContext`: contains the incoming A2A message and task context.
- `EventQueue`: used by an executor to send task events back to the A2A server.
- `TaskStatusUpdateEvent`: communicates task state changes.
- `TaskArtifactUpdateEvent`: returns output artifacts.
- `AgentCard`: public description of an agent.
- `AgentSkill`: public description of what an agent can do.
- `create_agent_card_routes`: exposes agent card routes.
- `create_jsonrpc_routes`: exposes the JSON-RPC A2A endpoint.

The project uses non-streaming JSON-RPC calls with A2A version `1.0`.

### `starlette`

Used as the lightweight ASGI application wrapper for each agent server.

Each `server.py` creates:

```python
app = Starlette(routes=routes)
```

### `uvicorn`

Runs each Starlette app locally.

Each agent listens on a dedicated port:

```text
scanner          9001
evidence         9008
classifier       9002
planner          9003
orchestrator     9004
advisor          9005
workspace_worker 9006
publisher        9007
```

### `PyGithub`

Used by the scanner and evidence agent to call the GitHub API.

It reads:

```env
GITHUB_TOKEN
GITHUB_USERNAME
EXCLUDE_PROFILE_REPOSITORY
TARGET_REPOSITORIES
```

Then calls:

```python
g = Github(token)
user = g.get_user(username)
repos = user.get_repos(type="owner")
```

When `EXCLUDE_PROFILE_REPOSITORY=true`, the scanner skips the profile README
repository. The filter compares repository names with `GITHUB_USERNAME` after
normalizing casing and separators, so names like `DiegR02` and `dieg-r02` are
treated as the same profile repository identity.

`TARGET_REPOSITORIES` is optional. When empty, the scanner reads all public
owner repositories returned by GitHub. When set, it must be a comma-separated
list of repository names or full names, for example:

```env
TARGET_REPOSITORIES=laravel-online-store
TARGET_REPOSITORIES=laravel-online-store,k6-foundation
TARGET_REPOSITORIES=your_github_username/laravel-online-store
```

The filter is applied inside the scanner before evidence, classification,
planning, workspace changes, or publishing. This keeps the rest of the pipeline
working exactly the same whether it receives one repository or many.

### `httpx`

Used by the orchestrator and pipeline clients to call other A2A agents over
HTTP.

### `python-dotenv`

Loads environment variables from:

```text
agents/.env
```

### `boto3`

Used by the Bedrock client.

The project uses Bedrock API-key authentication through:

```env
AWS_BEARER_TOKEN_BEDROCK
AWS_REGION
BEDROCK_MODEL_ID
```

The model is called through Bedrock Converse API:

```python
client.converse(...)
```

## Package Layout

```text
agents/
  runtime/
    scanner/
      agent.py
      server.py
    evidence/
      agent.py
      server.py
    classifier/
      agent.py
      server.py
    planner/
      agent.py
      server.py
    orchestrator/
      agent.py
      server.py
    advisor/
      agent.py
      server.py
    workspace_worker/
      agent.py
      server.py
    publisher/
      agent.py
      server.py
  core/
    agent_card_loader.py
    workspace_config.py
  llm/
    bedrock_client.py
  clients/
    cleanup_pipeline.py
    publish_changes.py
    test_client.py
  scripts/
    run_all.ps1
    stop_all.ps1
  specs/
    agent_cards.json
    repository_standards.json
    advisor_context.md
    portfolio/
  tests/
```

Each agent follows the same pattern:

- `agent.py`: business logic.
- `server.py`: A2A server wrapper.

## Standard Agent Execution Pattern

Every executor inherits from `AgentExecutor` and implements:

```python
async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
    ...
```

The normal flow is:

1. Create or reuse the current task.
2. Send the task to the event queue.
3. Send a `TASK_STATE_WORKING` status event.
4. Run the agent logic.
5. Return a text artifact.
6. Send a `TASK_STATE_COMPLETED` status event.

Simplified shape:

```python
task = context.current_task or new_task_from_user_message(context.message)
await event_queue.enqueue_event(task)

await event_queue.enqueue_event(
    TaskStatusUpdateEvent(
        task_id=context.task_id,
        context_id=context.context_id,
        status=TaskStatus(
            state=TaskState.TASK_STATE_WORKING,
            message=new_text_message("Working..."),
        ),
    )
)

output = json.dumps(result, indent=2)

await event_queue.enqueue_event(
    TaskArtifactUpdateEvent(
        task_id=context.task_id,
        context_id=context.context_id,
        artifact=new_text_artifact(name="result", text=output),
    )
)

await event_queue.enqueue_event(
    TaskStatusUpdateEvent(
        task_id=context.task_id,
        context_id=context.context_id,
        status=TaskStatus(state=TaskState.TASK_STATE_COMPLETED),
    )
)
```

## Agent Cards

Agent cards are not hardcoded inside each `server.py`.

They live in:

```text
specs/agent_cards.json
```

They are loaded by:

```text
core/agent_card_loader.py
```

This helper builds:

- `AgentSkill`
- `AgentCard`
- JSON-RPC interface URL
- port number

This keeps agent metadata editable without changing execution code.

## A2A JSON-RPC Calls

Agents are called with method:

```text
SendMessage
```

and header:

```text
A2A-Version: 1.0
```

The orchestrator creates a `SendMessageRequest` and serializes it with
`MessageToDict`.

Simplified:

```python
request = SendMessageRequest(
    message=new_text_message(message, role=Role.ROLE_USER)
)

payload = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "SendMessage",
    "params": MessageToDict(request),
}
```

The response is an A2A task. The project extracts the first text artifact from
that task and treats it as JSON.

## Data Contracts

### Scanner Output

```json
{
  "name": "repo-name",
  "full_name": "owner/repo-name",
  "html_url": "https://github.com/owner/repo-name",
  "clone_url": "https://github.com/owner/repo-name.git",
  "default_branch": "main",
  "language": "Python",
  "days_since_update": 120,
  "has_description": true,
  "has_topics": false,
  "has_readme": true,
  "is_archived": false
}
```

### Classifier Output

Adds:

```json
{
  "category": "experiment",
  "recommendations": ["add_topics"]
}
```

### Planner Output

```json
{
  "name": "repo-name",
  "category": "experiment",
  "priority": "medium",
  "actions": ["add_topics"],
  "reason": "Missing metadata."
}
```

### Advisor Output

```json
{
  "schema_version": "1.0",
  "generated_by": "advisor",
  "mode": "local_workspace",
  "llm_used": true,
  "updates": [
    {
      "repo": "repo-name",
      "proposed_name": "repo-name",
      "branch": "feature/repository-refresh-YYYY-MM-DD",
      "files": []
    }
  ]
}
```

### Workspace Worker Output

```json
{
  "schema_version": "1.0",
  "generated_by": "workspace_worker",
  "allow_local_commits": true,
  "allow_push": true,
  "results": [
    {
      "repo": "repo-name",
      "status": "ok",
      "local_path": "agents/workspace/repos/repo-name",
      "branch": "feature/repository-refresh-YYYY-MM-DD",
      "commit": "abc1234",
      "changed_files": [],
      "pushed": false
    }
  ]
}
```

### Publisher Output

```json
{
  "schema_version": "1.0",
  "generated_by": "publisher",
  "publish_apply_readme": true,
  "publish_push_branch": true,
  "publish_update_metadata": true,
  "publish_rename_repositories": true,
  "publish_archive_repositories": false,
  "results": []
}
```

## Bedrock Implementation

The Bedrock wrapper lives in:

```text
llm/bedrock_client.py
```

It intentionally exposes a small interface:

```python
async def generate_text(system_prompt: str, user_payload: dict) -> str
async def generate_json(system_prompt: str, user_payload: dict) -> dict
```

The rest of the project should not call `boto3` directly.

The advisor calls the model one repository at a time. This is intentional:

- prompts are smaller
- failures are isolated
- output is easier to validate
- retries can be added later per repository

If Bedrock is not configured or a model call fails, the advisor falls back to
deterministic updates.

## Workspace Worker Implementation

The worker does real local Git work.

For each repository update:

1. Validate repo name, clone URL and branch prefix.
2. Clone repository if missing.
3. Ensure the path stays inside `WORKSPACE_ROOT`.
4. Ensure the worktree is clean.
5. Create or checkout the feature branch.
6. Write final branch files.
7. Commit locally if enabled.
8. Push only if explicitly enabled.

Important safeguards:

- Branch must start with `CLEANUP_BRANCH_PREFIX`.
- Protected branches are rejected.
- File paths cannot escape the repository.
- Existing dirty worktrees are rejected.
- Push is controlled by `ALLOW_PUSH`.

## Specs And Editorial Context

The model receives portfolio standards from:

```text
specs/portfolio/
```

These files define the human-facing output style:

- naming convention
- README structure
- metadata standards
- review policy
- repository categories

Update specs first when changing how repositories should be presented.

## How To Rebuild From Scratch

1. Create a Python package named `agents`.
2. Add one folder per agent.
3. In each folder, create `agent.py` and `server.py`.
4. Implement each executor with `AgentExecutor`.
5. Return JSON as text artifacts.
6. Define all agent cards in `specs/agent_cards.json`.
7. Build cards with `core/agent_card_loader.py`.
8. Add scanner logic using `PyGithub`.
9. Add deterministic classifier and planner functions.
10. Add an orchestrator that calls agents via A2A `SendMessage`.
11. Add an advisor that reads standards and calls an LLM.
12. Add a workspace worker that applies final README changes locally.
13. Add tests for pure logic and payload contracts.
14. Add scripts to start and stop all agents.

## Where To Change Things

Change repository naming rules:

```text
specs/portfolio/naming.md
specs/repository_standards.json
```

Change README structure:

```text
specs/portfolio/readme_template.md
```

Change metadata style:

```text
specs/portfolio/metadata.md
```

Change review safety policy:

```text
specs/portfolio/review_policy.md
```

Change agent public descriptions:

```text
specs/agent_cards.json
```

Change classification rules:

```text
runtime/classifier/agent.py
```

Change planning rules:

```text
runtime/planner/agent.py
```

Change local Git behavior:

```text
runtime/workspace_worker/agent.py
```

Change publishing behavior:

```text
runtime/publisher/agent.py
```

Change Bedrock behavior:

```text
llm/bedrock_client.py
```
