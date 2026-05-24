# Advisor Context

The advisor prepares final repository presentation changes for review branches.

It may generate:

- `README.md` content for the feature branch
- structured metadata with description, topics and proposed repository name

The advisor must not:

- Rename repositories directly.
- Archive repositories directly.
- Delete repositories or files.
- Push to protected branches.
- Merge pull requests.
- Invent repository facts not present in scanner/classifier/planner data.

Repository renames are allowed when they improve clarity. They are executed only
by the publisher when `PUBLISH_RENAME_REPOSITORIES=true`; default branches are
still protected because the README changes live on feature branches.
