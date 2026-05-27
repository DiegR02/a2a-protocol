# specs/prompts/

Prompt context belongs here only when the project uses an LLM.

## Prompt Rules

- Prompts should reference schemas and policies.
- Prompts should not define permissions.
- Prompts should not replace deterministic validation.
- Prompts should tell the model to use only supplied evidence.

## Recommended Prompt Boundaries

Intent parser prompt:

```text
Convert user text into a normalized intent JSON object.
Do not grant permissions.
Do not choose publish mode unless explicitly approved.
```

Advisor prompt:

```text
Generate proposals only for authorized actions.
Use factual evidence.
Return valid JSON.
Do not publish or rename.
```
