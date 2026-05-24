# Human Review Policy

The workspace pipeline prepares final repository presentation changes on feature
branches. It may publish those branches and metadata changes when the matching
environment flags are enabled. It never merges default branches.

## Low-Risk Actions

Allowed locally:

- Clone public repositories.
- Create feature branches.
- Write final `README.md` changes on those branches.
- Create local commits.
- Push feature branches when `ALLOW_PUSH=true`.
- Generate workspace review summaries.

## Medium-Risk Actions

Controlled by `.env` flags:

- Open draft pull requests.
- Update repository descriptions.
- Update repository topics.
- Rename repositories.

## High-Risk Actions

Not implemented or intentionally blocked:

- Archive repositories.
- Change default branches.
- Delete branches.
- Delete files from existing projects.

## Never Automatic

- Merge pull requests.
- Push to `main` or `master`.
- Delete repositories.
- Change secrets.
- Change permissions.

## Review Artifacts

Each repository branch should contain:

- `README.md`

The workspace should also contain:

- `workspace_review_summary.md`
