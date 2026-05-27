# specs/policies/

Policies decide what is allowed. They should be deterministic and testable.

## Routing Policy

```text
report_only:
  scanner -> evidence -> classifier

cleanup_plan:
  scanner -> evidence -> classifier -> planner

prepare_proposals:
  scanner -> evidence -> classifier -> planner -> advisor

prepare_workspace:
  scanner -> evidence -> classifier -> planner -> advisor -> workspace_worker

publish_approved:
  publisher only after approval record exists
```

## Change Policy

Advisor should run only for actions that require generated proposals:

```text
add_readme
add_description
add_topics
```

Advisor should skip:

```text
actions=[]
keep_as_is
review_license
review_tests
```

## Approval Policy

Require explicit approval for:

```text
push_branch
open_pull_request
update_remote_metadata
rename_repository
archive_repository
delete_repository
merge_pull_request
```

Default unsupported operations:

```text
archive_repository
delete_repository
merge_pull_request
```

## LLM Policy

LLMs may:

- parse natural-language intent;
- draft content for authorized actions;
- summarize factual evidence.

LLMs must not:

- grant permissions;
- call tools directly;
- invent side effects;
- override policy.
