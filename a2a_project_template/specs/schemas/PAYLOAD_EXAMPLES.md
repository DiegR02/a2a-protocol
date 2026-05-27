# Payload Examples

These examples define the shape of data exchanged between agents. Adapt fields
to the domain, but keep the pattern: factual data first, decisions later, side
effects last.

## Intent

```json
{
  "schema_version": "1.0",
  "generated_by": "orchestrator",
  "goal": "cleanup_plan",
  "mode": "review_only",
  "scope": {
    "items": "all"
  },
  "allowed_operations": ["scan", "inspect", "classify", "plan"],
  "forbidden_operations": ["publish", "rename", "archive", "delete"]
}
```

## Inventory

```json
{
  "schema_version": "1.0",
  "generated_by": "scanner",
  "items": [
    {
      "id": "owner/repo",
      "name": "repo",
      "url": "https://example.com/owner/repo",
      "has_description": true,
      "has_tags": true,
      "has_readme": false,
      "last_updated_days": 32
    }
  ]
}
```

## Evidence

```json
{
  "schema_version": "1.0",
  "generated_by": "evidence",
  "items": [
    {
      "id": "owner/repo",
      "signals": {
        "frameworks": ["python"],
        "quality": ["has-tests"],
        "missing": ["missing-readme"],
        "confidence": 0.85
      }
    }
  ]
}
```

## Classification

```json
{
  "schema_version": "1.0",
  "generated_by": "classifier",
  "items": [
    {
      "id": "owner/repo",
      "category": "portfolio_project",
      "recommendations": ["add_readme"],
      "confidence": 0.82
    }
  ]
}
```

## Plan

```json
{
  "schema_version": "1.0",
  "generated_by": "planner",
  "items": [
    {
      "id": "owner/repo",
      "priority": "medium",
      "actions": ["add_readme"],
      "reason": "README is missing."
    }
  ]
}
```

## Advisor Output

```json
{
  "schema_version": "1.0",
  "generated_by": "advisor",
  "updates": [
    {
      "id": "owner/repo",
      "actions": ["add_readme"],
      "files": [
        {
          "path": "README.md",
          "operation": "upsert",
          "content": "..."
        }
      ],
      "safety": {
        "requires_human_review": true
      }
    }
  ],
  "skipped": []
}
```

## Skip Decision

```json
{
  "schema_version": "1.0",
  "generated_by": "advisor",
  "skipped": [
    {
      "id": "owner/complete-repo",
      "reason": "No README, description or tags action is required.",
      "actions": []
    }
  ]
}
```

## Workspace Result

```json
{
  "schema_version": "1.0",
  "generated_by": "workspace_worker",
  "results": [
    {
      "id": "owner/repo",
      "status": "ok",
      "branch": "feature/review-2026-05-27",
      "changed_files": ["README.md"],
      "pushed": false
    }
  ]
}
```
