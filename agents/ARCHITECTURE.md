# Architecture

This document describes how the A2A GitHub Repository Cleanup Agents are
structured and how data flows through the system.

## Design Goal

The project is both a learning exercise for Agent-to-Agent systems and a useful
tool for preparing a personal GitHub portfolio.

The system is intentionally split into small agents with clear responsibilities.
Each agent receives a plain text payload, produces a JSON artifact, and avoids
doing work outside its own role.

## High-Level Flow

```text
scanner
  -> evidence
  -> classifier
  -> planner
  -> advisor
  -> workspace_worker
  -> publisher
```

The orchestrator coordinates the first three agents:

```text
orchestrator = scanner -> evidence -> classifier -> planner
```

The full pipeline is:

```text
clients/cleanup_pipeline.py = orchestrator -> advisor -> workspace_worker -> publisher
```

Publishing approved changes is a separate step:

```text
clients/publish_changes.py = publisher
```

## Agent Responsibilities

### Scanner

Location:

```text
runtime/scanner/agent.py
```

Role:

- Reads repositories from GitHub using `PyGithub`.
- Uses `GITHUB_TOKEN` and `GITHUB_USERNAME`.
- Excludes the GitHub profile repository when `EXCLUDE_PROFILE_REPOSITORY=true`.
- Restricts the scan to `TARGET_REPOSITORIES` when that optional comma-separated
  filter is set.
- Returns factual metadata only.

Output fields include:

```json
{
  "name": "repo-name",
  "full_name": "owner/repo-name",
  "html_url": "https://github.com/owner/repo-name",
  "clone_url": "https://github.com/owner/repo-name.git",
  "default_branch": "main",
  "language": "Python",
  "days_since_update": 123,
  "has_description": true,
  "has_topics": false,
  "has_readme": true,
  "is_archived": false
}
```

### Evidence

Location:

```text
runtime/evidence/agent.py
```

Role:

- Reads factual repository evidence from GitHub files.
- Inspects root files, a filtered repository tree, README text and common
  manifests.
- Detects frameworks, project type signals, learning signals, quality signals
  and missing signals.
- Suggests controlled topics from factual evidence.

Output fields include:

```json
{
  "evidence": {
    "frameworks": ["laravel"],
    "project_kind_signals": ["web-application"],
    "learning_signals": [],
    "quality_signals": ["has-tests"],
    "missing_signals": ["missing-license"],
    "suggested_topics": ["php", "laravel", "web-application"],
    "structure_summary": {
      "top_level_directories": ["app", "routes", "resources"],
      "sample_paths": ["app/Http/Controllers/ProductController.php"]
    }
  }
}
```

### Classifier

Location:

```text
runtime/classifier/agent.py
```

Role:

- Adds `category`.
- Adds `recommendations`.
- Uses deterministic rules.

Categories include:

- `abandoned`
- `learning_project`
- `practice_project`
- `experiment`
- `portfolio_project`
- `template`
- `real_project`

Recommendations include:

- `add_readme`
- `add_description`
- `add_topics`
- `normalize_name`

### Planner

Location:

```text
runtime/planner/agent.py
```

Role:

- Converts repository recommendations into prioritized actions.

Output shape:

```json
{
  "name": "repo-name",
  "category": "experiment",
  "priority": "medium",
  "actions": ["add_topics"],
  "reason": "Missing metadata."
}
```

### Orchestrator

Location:

```text
runtime/orchestrator/agent.py
```

Role:

- Calls scanner, classifier and planner using A2A JSON-RPC.
- Returns one combined JSON object:

```json
{
  "scanner": [],
  "classifier": [],
  "planner": []
}
```

### Advisor

Location:

```text
runtime/advisor/agent.py
```

Role:

- Receives the orchestrated result.
- Loads portfolio specs from `specs/portfolio`.
- Uses Bedrock when configured.
- Falls back to deterministic output if the model is unavailable.
- Produces final repository presentation updates for feature branches.

Generated branch files:

```text
README.md
```

Repository metadata and rename decisions are carried as structured advisor
payload fields and can be applied by the publisher when enabled.

### Workspace Worker

Location:

```text
runtime/workspace_worker/agent.py
```

Role:

- Clones repositories into `agents/workspace/repos`.
- Creates feature branches.
- Writes final README files.
- Creates local commits when `ALLOW_LOCAL_COMMITS=true`.
- Pushes branches when `ALLOW_PUSH=true`.

Safety checks:

- Rejects branches outside the configured cleanup prefix.
- Rejects protected branches.
- Rejects unsafe file paths.
- Requires a clean worktree before applying changes.

### Publisher

Location:

```text
runtime/publisher/agent.py
```

Role:

- Supports legacy `README_PROPOSAL.md` application when enabled.
- Can push branches when enabled, although final mode normally pushes in the worker.
- Updates GitHub descriptions and topics when enabled.
- Renames repositories when enabled.
- Never archives repositories.

Publishing flags:

```env
PUBLISH_APPLY_README=false
PUBLISH_PUSH_BRANCH=false
PUBLISH_UPDATE_METADATA=false
PUBLISH_RENAME_REPOSITORIES=false
```

## A2A Server Pattern

Each agent has:

```text
runtime/agent_name/
  agent.py
  server.py
```

`agent.py` contains the execution logic.

`server.py` exposes the executor as an A2A JSON-RPC server.

The common server pattern:

```python
agent_card = build_agent_card(AGENT_ID)

request_handler = DefaultRequestHandler(
    agent_executor=Executor(),
    task_store=InMemoryTaskStore(),
    agent_card=agent_card,
)

routes = []
routes.extend(create_agent_card_routes(agent_card))
routes.extend(create_jsonrpc_routes(request_handler, "/"))

app = Starlette(routes=routes)
```

## Agent Cards And Specs

Agent cards are not embedded directly in the server files.

They live in:

```text
specs/agent_cards.json
```

They are loaded by:

```text
core/agent_card_loader.py
```

This keeps agent metadata, skills, ports and examples editable without changing
server execution code.

## Portfolio Standards

The language model receives project-specific standards from:

```text
specs/portfolio/naming.md
specs/portfolio/readme_template.md
specs/portfolio/metadata.md
specs/portfolio/review_policy.md
specs/portfolio/repository_categories.md
```

Those files define:

- repository naming style
- README structure
- metadata conventions
- review policy
- category meanings

This is the right place to tune how the portfolio should look.

## Bedrock Integration

The Bedrock client lives in:

```text
llm/bedrock_client.py
```

It uses `boto3` and Bedrock API-key authentication through:

```env
AWS_BEARER_TOKEN_BEDROCK=...
AWS_REGION=...
BEDROCK_MODEL_ID=...
```

The advisor calls the language model repository by repository. This scales better
than sending all repositories in a single prompt and avoids one failure breaking
the whole batch.

## Safety Model

Low-risk local actions are allowed:

- clone repositories
- create feature branches
- write final branch files
- create local commits
- push feature branches when enabled

Medium-risk actions require explicit approval:

- push branches
- open draft pull requests
- update descriptions
- update topics

High-risk actions require repository-by-repository approval:

- rename repositories
- change default branches
- delete branches or files

Never automatic:

- merge pull requests
- push to `main` or `master`
- archive repositories
- delete repositories
- change secrets or permissions

## Tests

Run:

```powershell
cd path\to\a2a
.\agents\.venv\Scripts\python.exe -m unittest discover -s agents\tests
```

Current tests cover:

- classifier behavior
- planner behavior
- advisor update shape
- naming normalization
