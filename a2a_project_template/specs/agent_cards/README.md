# specs/agent_cards/

Agent cards describe public capabilities.

They should answer:

- What does this agent do?
- What input does it expect?
- What output does it produce?
- What permissions does it require?
- What will it never do?
- Which examples should clients use?

## Naming Convention

Internal ID:

```text
scanner
evidence
classifier
planner
advisor
workspace_worker
publisher
```

Public name:

```text
<Domain> <Capability> Agent
```

Skill ID:

```text
verb_domain_object
```

Examples:

```text
scan_repositories
collect_repository_evidence
classify_repositories
plan_repository_actions
prepare_repository_proposals
apply_workspace_changes
publish_approved_changes
```

## Example Agent Card Description

```text
ID: advisor
Name: Repository Advisor Agent
Description: Prepares proposals only for repository actions authorized by policy.
Skill: prepare_repository_proposals
Never: publish, rename, archive, delete, merge
```
