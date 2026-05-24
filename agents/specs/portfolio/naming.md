# Repository Naming Standard

Repository names should be clear, professional and easy to understand quickly.
The target reader is a technical interviewer, recruiter or developer reviewing
the GitHub profile.

## Default Style

Use lowercase kebab-case:

```text
spring-blog
laravel-online-store
java-tcp-connection
php-crud
fivem-npc-template
```

## Rules

- Use lowercase letters, numbers and hyphens.
- Replace underscores, spaces and mixed casing with hyphens.
- Prefer a name that explains what the project is.
- Avoid duplicating the language when the framework already implies it.
- Keep names short but descriptive.
- Do not rename the GitHub profile repository automatically.
- Treat repository renames as high-risk changes that require explicit publishing
  flags and human review before execution.

## Good Examples

| Current Name | Proposed Name | Reason |
|---|---|---|
| `LaravelPHP_OnlineStore` | `laravel-online-store` | Laravel already implies PHP, and the purpose is clear. |
| `JavaSpring_Blog` | `spring-blog` | Spring is the relevant framework signal. |
| `Java_TCPConnection` | `java-tcp-connection` | Clear stack and purpose. |
| `PHP_CRUD` | `php-crud` | Simple, lowercase and searchable. |
| `Fivem_NPCTemplate` | `fivem-npc-template` | Clear domain and template purpose. |

## Avoid

- `MyProject`
- `repo1`
- `JavaSpring_Blog`
- `LaravelPHP_OnlineStore`
- `test-final-final`

## Rename Proposal Requirements

Every rename proposal must explain:

- current repository name
- proposed repository name
- naming rule applied
- risk level
- expected impact
- whether approval is required

The default cleanup pipeline must not rename repositories. The publisher may
rename repositories only when the dedicated rename flag is enabled.
