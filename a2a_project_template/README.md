# A2A Project Template

Template structure for future local A2A multi-agent projects.

The goal is to keep agent runtime code, shared helpers, clients, scripts,
declarative specs and tests separated from the beginning.

## Structure

```text
a2a_project_template/
  runtime/
    example_agent/
      agent.py
      server.py
  core/
    config.py
    agent_card_loader.py
  clients/
    example_client.py
  scripts/
    run_all.ps1
    stop_all.ps1
  specs/
    agent_cards.json
  tests/
    test_example_agent.py
  requirements.txt
  MODULES.md
```

## Basic Flow

1. Define each agent in `runtime/<agent_name>/`.
2. Declare agent metadata in `specs/agent_cards.json`.
3. Load shared settings from `core/config.py`.
4. Start local A2A servers with `scripts/run_all.ps1`.
5. Call agents from `clients/`.
6. Add unit tests in `tests/`.

## Usage

Copy this folder into a new project and rename it as needed.

Install dependencies:

```powershell
python -m venv .\.venv
.\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
```

Run tests:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

Start the example agent:

```powershell
.\scripts\run_all.ps1
```

Call it:

```powershell
.\.venv\Scripts\python.exe .\clients\example_client.py
```
