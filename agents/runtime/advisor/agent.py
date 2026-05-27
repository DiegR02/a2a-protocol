import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from a2a.helpers import new_task_from_user_message, new_text_artifact, new_text_message
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.types.a2a_pb2 import TaskArtifactUpdateEvent, TaskState, TaskStatus, TaskStatusUpdateEvent

from agents.llm import BedrockClient
from agents.core.workspace_config import (
    AGENTS_ROOT,
    CLEANUP_BRANCH_PREFIX,
    REPOSITORY_OUTPUT_MODE,
    is_profile_repository,
)


STANDARDS_PATH = AGENTS_ROOT / "specs" / "repository_standards.json"
ADVISOR_CONTEXT_PATH = AGENTS_ROOT / "specs" / "advisor_context.md"
PORTFOLIO_SPECS_ROOT = AGENTS_ROOT / "specs" / "portfolio"


SYSTEM_PROMPT = """You are a repository maintenance advisor.
Return only valid JSON. Do not include Markdown fences or explanatory text.

You receive a valid fallback payload with this exact shape:
{
  "schema_version": "1.0",
  "generated_by": "advisor",
  "mode": "local_workspace",
  "updates": [...]
}

Return the same top-level shape and keep every update.repo value unchanged.
Keep clone_url, html_url, full_name, default_branch, branch, safety and actions.
You may improve only README.md file content, metadata fields and proposed_name.

Create final branch-ready repository changes, not proposal files.
Repository renames are allowed when they improve clarity and naming consistency.
Do not suggest deleting repositories, archiving repositories, merging branches,
pushing to protected branches, or changing secrets.

Do not invent project structure, files, folders, commands, features or
architecture. If README.md includes a Project Structure section, every path in
that section must come from update.evidence.structure_summary.sample_paths,
update.evidence.structure_summary.top_level_files or
update.evidence.structure_summary.top_level_directories. If evidence is weak,
write "Pending review" instead of guessing.
"""


def build_advisor_payload(orchestrated: dict[str, Any]) -> dict[str, Any]:
    standards = _load_standards()
    portfolio_context = _load_portfolio_context()
    scanner_by_name = {
        repo["name"]: repo for repo in orchestrated.get("scanner", [])
    }
    classifier_by_name = {
        repo["name"]: repo for repo in orchestrated.get("classifier", [])
    }

    updates = []
    skipped = []
    for planned in orchestrated.get("planner", []):
        name = planned.get("name")
        scanner = scanner_by_name.get(name, {})
        if is_profile_repository(name, scanner.get("full_name")):
            skipped.append(_skip_decision(name, "Profile repository is excluded."))
            continue
        classified = classifier_by_name.get(name, {})
        if not _advisor_should_run(planned, standards):
            skipped.append(
                _skip_decision(
                    name,
                    "No README, description or topics action is required.",
                    planned,
                )
            )
            continue
        scanner = {**scanner, "evidence": classified.get("evidence", {})}
        updates.append(_fallback_repo_proposal(scanner, classified, planned, standards))

    return {
        "schema_version": "1.0",
        "generated_by": "advisor",
        "mode": "local_workspace",
        "standards": standards,
        "portfolio_context": portfolio_context,
        "updates": updates,
        "skipped": skipped,
    }


async def build_model_advisor_payload(orchestrated: dict[str, Any]) -> dict[str, Any]:
    client = BedrockClient()
    fallback = build_advisor_payload(orchestrated)
    if not client.configured:
        return {**fallback, "llm_used": False}

    normalized = []
    errors = {}
    for base in fallback["updates"]:
        single_payload = {
            "schema_version": "1.0",
            "generated_by": "advisor",
            "mode": "local_workspace",
            "updates": [base],
        }
        try:
            result = await client.generate_json(
                SYSTEM_PROMPT,
                {
            "instruction": (
                "Improve the final README.md, metadata and proposed repository name while preserving the schema. "
                "Use only factual repository evidence. Do not invent project structure, setup commands, features or folders."
            ),
            "fallback_payload": single_payload,
        },
            )
            updates = result.get("updates", result.get("proposals"))
            if not isinstance(updates, list) or not updates:
                raise ValueError("LLM response did not include an updates list")
            normalized.append(_normalize_llm_proposal(base, updates[0]))
        except Exception as exc:
            normalized.append(base)
            errors[base["repo"]] = str(exc) or exc.__class__.__name__

    llm_success_count = len(fallback["updates"]) - len(errors)

    return {
        "schema_version": "1.0",
        "generated_by": "advisor",
        "mode": "local_workspace",
        "llm_used": llm_success_count > 0,
        "llm_success_count": llm_success_count,
        "llm_error_count": len(errors),
        "llm_errors": errors,
        "updates": normalized,
        "skipped": fallback.get("skipped", []),
    }


def _advisor_should_run(planned: dict[str, Any], standards: dict[str, Any]) -> bool:
    actions = {str(action) for action in planned.get("actions", [])}
    policy = standards.get("change_policy", {})
    if policy.get("skip_when_actions_empty", True) and not actions:
        return False
    allowed = set(
        policy.get(
            "advisor_runs_only_for_actions",
            ["add_readme", "add_description", "add_topics"],
        )
    )
    return bool(actions & allowed)


def _skip_decision(
    repo: str | None,
    reason: str,
    planned: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "repo": repo,
        "reason": reason,
        "actions": list((planned or {}).get("actions", [])),
    }


def _fallback_repo_proposal(
    scanner: dict[str, Any],
    classified: dict[str, Any],
    planned: dict[str, Any],
    standards: dict[str, Any],
) -> dict[str, Any]:
    today = date.today().isoformat()
    name = planned.get("name")
    category = planned.get("category", "experiment")
    actions = planned.get("actions", [])
    language = scanner.get("language") or "Unknown"

    evidence = scanner.get("evidence", {})
    topics = _suggest_topics(name or "", language, category, evidence)
    proposed_name = _suggest_repo_name(name or "", language, category, standards)
    readme = _build_readme(scanner, classified, planned, topics, proposed_name)
    metadata = {
        "description": _suggest_description(name, language, category, evidence),
        "topics": topics,
        "current_name": name,
        "proposed_name": proposed_name,
        "rename_required": proposed_name != name,
        "source_actions": actions,
        "project_kind": evidence.get("project_kind_signals", []),
        "portfolio_status": classified.get("portfolio_status"),
    }
    files = [
        {
            "path": "README.md",
            "operation": "upsert",
            "content": readme,
        }
    ]
    if REPOSITORY_OUTPUT_MODE != "final":
        files = _proposal_files(scanner, classified, planned, standards, topics, proposed_name, metadata)

    return {
        "repo": name,
        "full_name": scanner.get("full_name"),
        "html_url": scanner.get("html_url"),
        "clone_url": scanner.get("clone_url"),
        "default_branch": scanner.get("default_branch") or "main",
        "branch": f"{CLEANUP_BRANCH_PREFIX}-{today}",
        "priority": planned.get("priority"),
        "category": category,
        "actions": actions,
        "evidence": evidence,
        "proposed_name": proposed_name,
        "rename_required": proposed_name != name,
        "metadata": metadata,
        "files": files,
        "safety": {
            "requires_human_review": True,
            "can_push_branch": False,
            "can_modify_default_branch": False,
            "allowed_operations": ["upsert"],
            "rename_requires_explicit_approval": proposed_name != name,
            "metadata_update_requires_approval": True,
        },
    }


def _normalize_llm_proposal(
    base: dict[str, Any],
    proposal: dict[str, Any],
) -> dict[str, Any]:
    files = proposal.get("files")
    if not isinstance(files, list) or not files:
        files = base["files"]

    safe_files = []
    for file_plan in files:
        if not isinstance(file_plan, dict):
            continue
        path = str(file_plan.get("path", "")).replace("\\", "/").strip("/")
        content = file_plan.get("content")
        if not path or path.startswith("../") or content is None:
            continue
        safe_files.append(
            {
                "path": path,
                "operation": "upsert",
                "content": str(content),
            }
        )

    if REPOSITORY_OUTPUT_MODE == "final":
        safe_files = _final_readme_files(safe_files, base["files"])

    return {
        **base,
        "proposed_name": str(proposal.get("proposed_name") or base.get("proposed_name")),
        "rename_required": bool(
            proposal.get("rename_required", proposal.get("rename_requires_approval", base.get("rename_required")))
        ),
        "metadata": _normalize_metadata(base, proposal),
        "files": safe_files or base["files"],
        "safety": {
            "requires_human_review": True,
            "can_push_branch": False,
            "can_modify_default_branch": False,
            "allowed_operations": ["upsert"],
            "rename_requires_explicit_approval": True,
            "metadata_update_requires_approval": True,
        },
    }


def _normalize_metadata(base: dict[str, Any], proposal: dict[str, Any]) -> dict[str, Any]:
    metadata = proposal.get("metadata")
    if not isinstance(metadata, dict):
        for file_plan in proposal.get("files", []):
            if file_plan.get("path") == "repo_metadata_proposal.json":
                try:
                    metadata = json.loads(str(file_plan.get("content", "{}")))
                except json.JSONDecodeError:
                    metadata = {}
                break
    if not isinstance(metadata, dict):
        metadata = base.get("metadata", {})
    proposed_name = str(proposal.get("proposed_name") or base.get("proposed_name") or "")
    return {
        **metadata,
        "current_name": base.get("repo"),
        "proposed_name": proposed_name,
        "rename_required": proposed_name != base.get("repo"),
    }


def _final_readme_files(
    candidate_files: list[dict[str, str]],
    fallback_files: list[dict[str, str]],
) -> list[dict[str, str]]:
    for file_plan in candidate_files:
        if file_plan["path"] == "README.md":
            return [file_plan]
    for file_plan in candidate_files:
        if file_plan["path"] == "README_PROPOSAL.md":
            return [{**file_plan, "path": "README.md"}]
    return [file_plan for file_plan in fallback_files if file_plan["path"] == "README.md"]


def _suggest_topics(
    name: str,
    language: str,
    category: str,
    evidence: dict[str, Any] | None = None,
) -> list[str]:
    evidence = evidence or {}
    evidence_topics = evidence.get("suggested_topics", [])
    words = (
        name.lower()
        .replace("_", "-")
        .replace(".", "-")
        .replace("/", "-")
        .split("-")
    )
    topics = [str(topic) for topic in evidence_topics if str(topic).strip()]
    topics.extend(word for word in words if word and len(word) > 2)
    if language and language != "Unknown":
        topics.append(language.lower().replace(" ", "-"))
    if category in {"template", "learning_project", "practice_project", "experiment"}:
        topics.append(category.replace("_", "-"))
    return sorted(dict.fromkeys(topics))[:10]


def _suggest_description(
    name: str | None,
    language: str,
    category: str,
    evidence: dict[str, Any] | None = None,
) -> str:
    repo_name = name or "Repository"
    evidence = evidence or {}
    frameworks = evidence.get("frameworks", [])
    kinds = evidence.get("project_kind_signals", [])
    stack = frameworks[0] if frameworks else language
    kind = kinds[0].replace("-", " ") if kinds else "project"
    if category == "abandoned":
        return f"Legacy {stack} {kind} kept for reference and portfolio context."
    if category in {"learning_project", "practice_project"}:
        return f"{stack} {kind} built as a learning and practice project."
    if category == "template":
        return f"Reusable {stack} template for {kind} work."
    return f"{repo_name} is a {stack} {kind} prepared for portfolio review."


def _suggest_repo_name(
    name: str,
    language: str,
    category: str,
    standards: dict[str, Any],
) -> str:
    if not name:
        return name
    if "/" in name:
        name = name.rsplit("/", 1)[-1]
    normalized = re.sub(r"([a-z0-9])([A-Z])", r"\1-\2", name)
    normalized = normalized.replace("_", "-").replace(" ", "-")
    normalized = re.sub(r"[^A-Za-z0-9-]+", "-", normalized)
    normalized = re.sub(r"-+", "-", normalized).strip("-").lower()

    replacements = {
        "laravelphp": "laravel",
        "javaspring": "spring",
        "javaandroidstudio": "java-android",
        "fivem": "fivem",
        "npc": "npc",
        "crud": "crud",
    }
    for old, new in replacements.items():
        normalized = normalized.replace(old, new)
    normalized = normalized.replace("laravel-php-", "laravel-")
    normalized = re.sub(r"-+", "-", normalized).strip("-")

    if not normalized:
        normalized = name.lower()
    return normalized


def _build_rename_proposal(
    scanner: dict[str, Any],
    planned: dict[str, Any],
    proposed_name: str,
    standards: dict[str, Any],
) -> str:
    current = planned.get("name")
    requires_approval = proposed_name != current
    return f"""# Rename Proposal

## Current Name

`{current}`

## Proposed Name

`{proposed_name}`

## Approval Required

{str(requires_approval)}

## Rationale

The repository naming standard is `{standards.get("naming", {}).get("style")}`.
The proposed name normalizes casing, separators and readability.

## Impact Review

- GitHub redirects usually preserve old repository URLs after renaming, but local
  remotes, documentation links, badges and external references should still be
  reviewed.
- This proposal does not rename the repository automatically.
- Any real rename must be explicitly approved and executed separately.

## Source Context

- Current URL: {scanner.get("html_url")}
- Category: {planned.get("category")}
- Priority: {planned.get("priority")}
- Planned actions: {", ".join(planned.get("actions", []))}
"""


def _build_readme(
    scanner: dict[str, Any],
    classified: dict[str, Any],
    planned: dict[str, Any],
    topics: list[str],
    proposed_name: str,
) -> str:
    name = proposed_name or planned.get("name", "Repository")
    language = scanner.get("language") or "Unknown"
    evidence = scanner.get("evidence", {})
    frameworks = evidence.get("frameworks", [])
    kinds = evidence.get("project_kind_signals", [])
    quality = evidence.get("quality_signals", [])
    description_hints = evidence.get("description_hints", [])
    structure = evidence.get("structure_summary", {})
    sample_paths = structure.get("sample_paths", [])
    return f"""# {name}

## Overview

This repository contains a {language} project prepared as part of a personal
GitHub portfolio.

## Tech Stack

- Primary language: {language}
- Frameworks and tools: {", ".join(frameworks) if frameworks else "Pending review"}
- Project type: {", ".join(kinds) if kinds else "Pending review"}

## Repository Snapshot

- Main language: {language}
- Category: {planned.get("category")}
- Priority: {planned.get("priority")}
- Days since update: {scanner.get("days_since_update")}
- Has description: {scanner.get("has_description")}
- Has topics: {scanner.get("has_topics")}
- Has README: {scanner.get("has_readme")}
- Portfolio status: {classified.get("portfolio_status")}
- Quality signals: {", ".join(quality) if quality else "Pending review"}

## Suggested Topics

{_markdown_list(topics)}

## Project Structure

Observed repository paths:

{_markdown_list(sample_paths[:25])}

## Installation

- Review the repository source files to confirm setup requirements.
- Add exact commands after human validation.

## Usage

- Add usage examples after validating the project entrypoint.

## Project Status

- Category: {planned.get("category")}
- Priority: {planned.get("priority")}

## Repository Maintenance

This repository has been reviewed for naming, metadata and documentation
consistency.

## Suggested Actions

{_markdown_list(planned.get("actions", []))}

## Review Notes

{planned.get("reason")}

{_markdown_list(description_hints)}
"""


def _proposal_files(
    scanner: dict[str, Any],
    classified: dict[str, Any],
    planned: dict[str, Any],
    standards: dict[str, Any],
    topics: list[str],
    proposed_name: str,
    metadata: dict[str, Any],
) -> list[dict[str, str]]:
    return [
        {
            "path": "RENAME_PROPOSAL.md",
            "operation": "upsert",
            "content": _build_rename_proposal(scanner, planned, proposed_name, standards),
        },
        {
            "path": "README_PROPOSAL.md",
            "operation": "upsert",
            "content": _build_readme(scanner, classified, planned, topics, proposed_name),
        },
        {
            "path": "REPOSITORY_REVIEW.md",
            "operation": "upsert",
            "content": _build_review_doc(scanner, classified, planned, topics),
        },
        {
            "path": "repo_metadata_proposal.json",
            "operation": "upsert",
            "content": json.dumps(metadata, indent=2),
        },
    ]


def _build_review_doc(
    scanner: dict[str, Any],
    classified: dict[str, Any],
    planned: dict[str, Any],
    topics: list[str],
) -> str:
    return f"""# Repository Review

## Classification

- Category: {planned.get("category")}
- Priority: {planned.get("priority")}
- Reason: {planned.get("reason")}

## Recommendations

{_markdown_list(classified.get("recommendations", []))}

## Planned Actions

{_markdown_list(planned.get("actions", []))}

## Metadata Proposal

- Suggested topics: {", ".join(topics) if topics else "None"}
- Current description present: {scanner.get("has_description")}
- Current topics present: {scanner.get("has_topics")}

## Safety

These changes were prepared on a review branch for human review. They should not be
merged or published without manual approval.
"""


def _markdown_list(items: list[Any]) -> str:
    if not items:
        return "- None"
    return "\n".join(f"- {item}" for item in items)


def _load_standards() -> dict[str, Any]:
    return json.loads(STANDARDS_PATH.read_text(encoding="utf-8"))


def _load_portfolio_context() -> dict[str, str]:
    if not PORTFOLIO_SPECS_ROOT.exists():
        return {}
    return {
        path.stem: path.read_text(encoding="utf-8")
        for path in sorted(PORTFOLIO_SPECS_ROOT.glob("*.md"))
    }


class GitHubAdvisorExecutor(AgentExecutor):

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task = context.current_task or new_task_from_user_message(context.message)
        await event_queue.enqueue_event(task)

        await event_queue.enqueue_event(
            TaskStatusUpdateEvent(
                task_id=context.task_id,
                context_id=context.context_id,
                status=TaskStatus(
                    state=TaskState.TASK_STATE_WORKING,
                    message=new_text_message("Generating repository updates..."),
                ),
            )
        )

        raw = context.message.parts[0].text
        payload = await build_model_advisor_payload(json.loads(raw))
        output = json.dumps(payload, indent=2)

        await event_queue.enqueue_event(
            TaskArtifactUpdateEvent(
                task_id=context.task_id,
                context_id=context.context_id,
                artifact=new_text_artifact(name="advisor_updates", text=output),
            )
        )
        await event_queue.enqueue_event(
            TaskStatusUpdateEvent(
                task_id=context.task_id,
                context_id=context.context_id,
                status=TaskStatus(state=TaskState.TASK_STATE_COMPLETED),
            )
        )

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise NotImplementedError("cancel not supported")
