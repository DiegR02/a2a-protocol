# A2A Project Template

Documentation-first template for building future Agent-to-Agent projects.

This template is based on the repository maintenance system in this workspace:
scanner, evidence, classifier, planner, advisor, workspace worker, publisher and
an orchestrator that routes by intent instead of running a fixed pipeline.

It intentionally does not include executable agent code. The files here define
the structure, naming, responsibilities and policies a real implementation
should follow.

## Kickstart

1. Copy this folder into a new repository.

   ```powershell
   Copy-Item -Recurse .\a2a_project_template ..\my-a2a-project
   ```

2. Rename the package/project in the copied README.

3. Fill the domain section:

   ```text
   Domain:
   Primary user:
   External systems:
   Allowed side effects:
   Forbidden side effects:
   ```

4. Define agents in [specs/agent_cards/README.md](specs/agent_cards/README.md).

5. Define routing and skip behavior in [specs/policies/README.md](specs/policies/README.md).

6. Define payload contracts in [specs/schemas/README.md](specs/schemas/README.md).

7. Document configuration in [specs/configuration/README.md](specs/configuration/README.md).

8. Follow [IMPLEMENTATION_SEQUENCE.md](IMPLEMENTATION_SEQUENCE.md) when turning
   the template into code.

9. Only then implement runtime code under `runtime/`.

## Target Structure

```text
a2a_project_template/
  README.md
  MODULES.md
  core/
    README.md
  runtime/
    README.md
    orchestrator/
      README.md
    agents/
      README.md
  clients/
    README.md
  scripts/
    README.md
  specs/
    README.md
    configuration/
      README.md
    agent_cards/
      README.md
    policies/
      README.md
    schemas/
      README.md
    prompts/
      README.md
  tests/
    README.md
  IMPLEMENTATION_SEQUENCE.md
```

## How A Real Project Should Run

The final implementation should support at least three entrypoints:

```text
CLI client -> A2A orchestrator -> selected agents
HTTP/API client -> A2A orchestrator -> selected agents
direct tests -> internal services without A2A transport
```

The recommended local workflow is:

```text
1. configure environment
2. run tests
3. start agents
4. call the orchestrator with a goal
5. inspect artifacts
6. publish only approved changes
```

## Design Rule

Do not build this:

```text
scanner -> evidence -> classifier -> planner -> advisor -> worker -> publisher
```

as an unconditional pipeline.

Build this:

```text
intent -> execution plan -> selected agents -> policy gates -> artifacts
```

If there is no authorized action, the advisor should be skipped and the result
should explain why.

## Example Goals

```text
report_only
  inventory and classify, but do not generate changes

cleanup_plan
  produce an action plan, but do not write files

prepare_proposals
  generate proposals only for actions authorized by policy

prepare_workspace
  materialize approved proposals in a review workspace

publish_approved
  publish only changes with explicit approval records
```

## Safety Defaults

- No destructive operations.
- No default branch changes.
- No publishing unless explicitly approved.
- No LLM-controlled permissions.
- No advisor generation when the planner has no relevant action.
- Every skipped decision is recorded.

## What To Implement Later

This template does not ship code, but a future implementation should add:

- A2A server wrappers.
- Agent executors.
- Agent card loader.
- Environment config.
- CLI clients.
- Start/stop scripts.
- Tests for policy and routing.

## Can This Be Used Without Prior Context?

Yes, if the future implementation starts from these files in order:

```text
README.md
MODULES.md
IMPLEMENTATION_SEQUENCE.md
specs/configuration/README.md
specs/agent_cards/README.md
specs/policies/README.md
specs/schemas/README.md
specs/schemas/PAYLOAD_EXAMPLES.md
runtime/orchestrator/README.md
runtime/agents/README.md
tests/README.md
```

Those documents define the target architecture, how the orchestrator should
route, how agents should stay scoped, when the advisor should skip work, and how
to connect external APIs or local/cloud LLMs safely.
