# specs/

Declarative source of truth for the project.

Runtime code should load rules and metadata from this folder instead of
hardcoding them.

## Recommended Layout

```text
specs/
  agent_cards/
  configuration/
  policies/
  schemas/
  prompts/
```

## What Belongs Here

- agent metadata;
- environment/configuration contracts;
- skill descriptions;
- routing rules;
- change policy;
- approval policy;
- payload schemas;
- LLM prompt context.

## What Does Not Belong Here

- generated reports;
- secrets;
- temporary workspace files;
- code implementation.
