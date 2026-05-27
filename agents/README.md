# A2A GitHub Repository Cleanup Agents

This project is a local multi-agent system built with the A2A protocol. It scans
GitHub repositories, classifies their maintenance status, creates cleanup plans,
uses a language model to prepare final repository presentation updates, and
applies those updates to feature branches.

The practical goal is to make a personal GitHub profile cleaner, more consistent
and easier to review in professional contexts.

## What It Does

The system can:

- Read real GitHub repositories from your account.
- Detect missing descriptions, topics and documentation signals.
- Classify repositories as experiments, templates, real projects or legacy work.
- Build a prioritized cleanup plan.
- Generate final README and metadata changes for review branches.
- Clone repositories into a local workspace.
- Create professional `feature/...` branches.
- Commit and push reviewable branch changes.

The advisor only prepares changes for repositories whose plan includes missing
README, missing description or missing topics actions. Repositories that already
have those basics are reported as skipped instead of being rewritten.

By default, it does not:

- Open pull requests.
- Archive repositories.
- Merge anything.

Repository metadata updates and repository renames are controlled by `.env`
flags. Default branches are not changed; the human review point is the eventual
merge.
Archiving repositories is intentionally not implemented.

## Agents

The project currently runs eight local A2A agents:

| Agent | Port | Role |
|---|---:|---|
| Scanner | `9001` | Reads factual repository metadata from GitHub. |
| Evidence | `9008` | Reads repository evidence from files, manifests and README content. |
| Classifier | `9002` | Adds category and recommendations. |
| Planner | `9003` | Converts recommendations into prioritized actions. |
| Orchestrator | `9004` | Interprets the requested goal and routes work through the needed agents. |
| Advisor | `9005` | Generates final repository presentation updates using Bedrock when configured. |
| Workspace Worker | `9006` | Applies final README changes to local feature branches. |
| Publisher | `9007` | Publishes approved README, metadata and rename changes when enabled. |

## Project Layout

```text
agents/
  runtime/
    scanner/
    evidence/
    classifier/
    planner/
    orchestrator/
    advisor/
    workspace_worker/
    publisher/
  core/
  llm/
  clients/
  scripts/
  specs/
  tests/
  workspace/
```

Runtime output lives in `workspace/` and is ignored by Git.

## Quick Start

Run all commands from the folder that contains `agents/`:

```powershell
cd path\to\a2a
```

### 1. Configure `.env`

Edit:

```text
agents\.env
```

Minimum required value for public repository scans:

```env
GITHUB_USERNAME=your_github_username
```

Recommended values:

```env
GITHUB_TOKEN=your_github_token
EXCLUDE_PROFILE_REPOSITORY=true
TARGET_REPOSITORIES=

AWS_BEARER_TOKEN_BEDROCK=your_bedrock_api_key
AWS_REGION=eu-north-1
BEDROCK_MODEL_ID=eu.anthropic.claude-sonnet-4-6
```

`GITHUB_TOKEN` is optional for public repositories, but recommended for private
repositories and to avoid unauthenticated GitHub API rate limits.

`TARGET_REPOSITORIES` is optional. Leave it empty to scan all public owner
repositories visible to the configured credentials, excluding the profile README
repository when `EXCLUDE_PROFILE_REPOSITORY=true`.
If it is set, every value must match an existing repository name or full
`owner/name`; otherwise the scanner can correctly return zero repositories.

To run the pipeline against only one repository:

```env
TARGET_REPOSITORIES=laravel-online-store
```

To run it against several repositories:

```env
TARGET_REPOSITORIES=laravel-online-store,k6-foundation
```

Both plain names and full GitHub names are accepted:

```env
TARGET_REPOSITORIES=your_github_username/laravel-online-store
```

Main behavior flags:

```env
REPOSITORY_OUTPUT_MODE=final
AUTO_PUBLISH=true
ALLOW_PUSH=true
CLEANUP_BRANCH_PREFIX=feature/repository-refresh

PUBLISH_UPDATE_METADATA=true
PUBLISH_RENAME_REPOSITORIES=true
```

Optional local LLM intent routing:

```env
ORCHESTRATOR_INTENT_BACKEND=ollama
OLLAMA_HOST=http://127.0.0.1:11434
OLLAMA_MODEL=qwen3:8b
OLLAMA_TIMEOUT_SECONDS=120
```

When this is not configured, the orchestrator uses deterministic rules. The
local model is only used to translate natural-language instructions into a
validated internal intent; the orchestrator still applies the execution plan and
safety gates.

### 2. Install Dependencies

Create the virtual environment:

```powershell
python -m venv .\agents\.venv
```

Activate the virtual environment:

```powershell
.\agents\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, allow it for the current session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\agents\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
.\agents\.venv\Scripts\python.exe -m pip install -r .\agents\requirements.txt
```

Activation is convenient, but the commands below also work without it because
they call `.\agents\.venv\Scripts\python.exe` directly.

### 3. Run Tests

```powershell
.\agents\.venv\Scripts\python.exe -m unittest discover -s agents\tests
```

Expected result:

```text
OK
```

### 4. Start Agents

```powershell
.\agents\scripts\run_all.ps1
```

Expected ports:

```text
9001 scanner
9008 evidence
9002 classifier
9003 planner
9004 orchestrator
9005 advisor
9006 workspace worker
9007 publisher
```

### 5. Optional: Run Basic Analysis

Use this to verify the agents without writing repository changes:

```powershell
.\agents\.venv\Scripts\python.exe .\agents\clients\test_client.py
```

You can also pass a natural-language instruction to exercise orchestrator
routing:

```powershell
.\agents\.venv\Scripts\python.exe .\agents\clients\test_client.py "Solo dime que repos estan abandonados, sin preparar cambios ni publicar"
```

With `ORCHESTRATOR_INTENT_BACKEND=ollama`, the orchestrator asks the local model
to translate that instruction into a validated internal intent before selecting
which agents to call.

### 6. Run Full Pipeline

This is the main command:

```powershell
.\agents\.venv\Scripts\python.exe .\agents\clients\cleanup_pipeline.py
```

It will:

- scan repositories
- collect repository evidence
- pass real repository structure evidence into README generation
- classify projects
- generate final `README.md` updates
- create `feature/repository-refresh-YYYY-MM-DD` branches
- commit and push branches when `ALLOW_PUSH=true`
- update metadata and rename repositories when publisher flags are enabled

It never merges branches and never archives repositories.

### 7. Review Results

Reports:

```text
agents/workspace/reports/workspace_review_summary.md
agents/workspace/reports/last_cleanup_pipeline_output.json
agents/workspace/reports/last_publish_run.json
```

Cloned repositories:

```text
agents/workspace/repos/
```

Review a generated branch:

```powershell
cd .\agents\workspace\repos\<repo-name>
git status
git branch
git show --stat
git diff main...feature/repository-refresh-YYYY-MM-DD
```

### 8. Stop Agents

```powershell
.\agents\scripts\stop_all.ps1
```

## Specs

Agent cards and editorial standards live outside the Python execution code:

```text
agents/specs/agent_cards.json
agents/specs/repository_standards.json
agents/specs/advisor_context.md
agents/specs/portfolio/
```

Portfolio standards:

```text
agents/specs/portfolio/naming.md
agents/specs/portfolio/readme_template.md
agents/specs/portfolio/metadata.md
agents/specs/portfolio/review_policy.md
agents/specs/portfolio/repository_categories.md
```

Edit those files to change naming rules, README structure, metadata style or
review policy without changing agent execution code.

## Further Documentation

- [Architecture](ARCHITECTURE.md): system design, data flow and safety model.
- [Implementation Guide](IMPLEMENTATION_GUIDE.md): libraries, code structure,
  contracts and how to rebuild the project from scratch.

## Troubleshooting

### `ModuleNotFoundError: No module named 'agents'`

Run commands from:

```powershell
path\to\a2a
```

### Missing GitHub Credentials

Check:

```text
agents\.env
```

It must include `GITHUB_TOKEN` and `GITHUB_USERNAME`.

### Bedrock Falls Back To Deterministic Updates

Check the advisor result in:

```text
agents/workspace/reports/last_cleanup_pipeline_output.json
```

Look for:

```json
{
  "llm_used": true,
  "llm_success_count": 13,
  "llm_error_count": 0
}
```

If `llm_used` is false, verify:

- `AWS_BEARER_TOKEN_BEDROCK`
- `AWS_REGION`
- `BEDROCK_MODEL_ID`
- Bedrock model access in that region

If Bedrock returns `Invalid API Key format`, the value in
`AWS_BEARER_TOKEN_BEDROCK` is not a valid Bedrock API key for bearer-token auth.
The advisor will keep using deterministic fallback updates until that value is
fixed.

For `eu-north-1`, this project currently uses:

```env
BEDROCK_MODEL_ID=eu.anthropic.claude-sonnet-4-6
```

### Scanner Returns Zero Repositories

Check `TARGET_REPOSITORIES` in `agents\.env`. Leave it empty to scan all
repositories, or set it to exact repository names/full names that exist for
`GITHUB_USERNAME`.

### Ports Already In Use

Stop existing agents:

```powershell
.\agents\scripts\stop_all.ps1
```

Then restart:

```powershell
.\agents\scripts\run_all.ps1
```
