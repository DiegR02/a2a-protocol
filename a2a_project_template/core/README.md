# core/

Shared infrastructure for the A2A project.

This folder should be small. Put code here only when several agents need the
same helper.

## Expected Future Files

```text
config
  loads environment variables and paths

agent_card_loader
  loads agent cards from specs

policy_loader
  loads routing, change and approval policies

schema_loader
  loads payload contracts

a2a_client
  sends SendMessage requests to other A2A agents
```

## Rules

- Keep domain decisions out of `core`.
- Keep secrets out of source files.
- Prefer explicit config names.
- Let tests import core helpers without starting A2A servers.
