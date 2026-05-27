# scripts/

Operational helpers for local development.

## Recommended Scripts

```text
run_all
  starts all local A2A servers

stop_all
  stops local A2A servers

smoke
  runs a safe report_only request

reset_workspace
  removes generated local artifacts, if safe
```

## Script Rules

- Scripts should not contain business logic.
- Scripts should not store secrets.
- Scripts should print ports and process information.
- Destructive scripts must require explicit confirmation.
