# runtime/

Runtime code lives here in a real project.

This template does not include executable code. It defines where code should be
placed once the design is clear.

## Suggested Layout

```text
runtime/
  orchestrator/
  agents/
    scanner/
    evidence/
    classifier/
    planner/
    advisor/
    workspace_worker/
    publisher/
```

## Runtime Rule

Every runtime module should answer:

- What capability does it own?
- What input does it accept?
- What output does it return?
- What permissions does it need?
- What will it refuse to do?

If a module cannot answer those questions, it is not ready to be implemented.
