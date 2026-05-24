import json
import os
import subprocess
from pathlib import Path
from typing import Any

from a2a.helpers import new_task_from_user_message, new_text_artifact, new_text_message
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.types.a2a_pb2 import TaskArtifactUpdateEvent, TaskState, TaskStatus, TaskStatusUpdateEvent
from github import Github

from agents.core.workspace_config import (
    CLEANUP_BRANCH_PREFIX,
    PROTECTED_BRANCHES,
    PUBLISH_APPLY_README,
    PUBLISH_PUSH_BRANCH,
    PUBLISH_RENAME_REPOSITORIES,
    PUBLISH_UPDATE_METADATA,
    REPOS_ROOT,
    REPORTS_ROOT,
    assert_inside_workspace,
    is_profile_repository,
)


def publish_cleanup_changes(payload: dict[str, Any]) -> dict[str, Any]:
    proposals = _extract_proposals(payload)
    token = os.getenv("GITHUB_TOKEN")
    if not token:
        raise ValueError("GITHUB_TOKEN must be set")

    github = Github(token)
    results = []
    for proposal in proposals:
        results.append(_publish_repo(github, proposal))

    report = {
        "schema_version": "1.0",
        "generated_by": "publisher",
        "publish_apply_readme": PUBLISH_APPLY_README,
        "publish_push_branch": PUBLISH_PUSH_BRANCH,
        "publish_update_metadata": PUBLISH_UPDATE_METADATA,
        "publish_rename_repositories": PUBLISH_RENAME_REPOSITORIES,
        "publish_archive_repositories": False,
        "results": results,
    }
    REPORTS_ROOT.mkdir(parents=True, exist_ok=True)
    (REPORTS_ROOT / "last_publish_run.json").write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )
    return report


def _extract_proposals(payload: dict[str, Any]) -> list[dict[str, Any]]:
    if "advisor" in payload:
        advisor = payload.get("advisor", {})
        return advisor.get("updates", advisor.get("proposals", []))
    return payload.get("updates", payload.get("proposals", []))


def _publish_repo(github: Github, proposal: dict[str, Any]) -> dict[str, Any]:
    repo_name = proposal.get("repo")
    full_name = proposal.get("full_name")
    branch = proposal.get("branch")
    proposed_name = proposal.get("proposed_name") or repo_name
    repo_path = REPOS_ROOT / _safe_dir_name(repo_name or "")
    assert_inside_workspace(repo_path)

    result = {
        "repo": repo_name,
        "full_name": full_name,
        "proposed_name": proposed_name,
        "branch": branch,
        "readme_applied": False,
        "branch_pushed": False,
        "metadata_updated": False,
        "renamed": False,
        "archived": False,
        "status": "ok",
    }

    try:
        if not repo_name or not full_name or not branch:
            raise ValueError("Proposal is missing repo, full_name or branch")
        if is_profile_repository(repo_name, full_name) or is_profile_repository(proposed_name):
            result["status"] = "skipped"
            result["reason"] = "Profile repository is excluded from publishing"
            return result
        if not branch.startswith(f"{CLEANUP_BRANCH_PREFIX}-"):
            raise ValueError(f"Unsafe branch name: {branch}")
        if branch in PROTECTED_BRANCHES:
            raise ValueError(f"Refusing to publish protected branch: {branch}")
        if not (repo_path / ".git").exists():
            raise ValueError(f"Local repository not found: {repo_path}")

        _checkout_branch(repo_path, branch)
        if PUBLISH_APPLY_README:
            result["readme_applied"] = _apply_readme(repo_path)
        if PUBLISH_PUSH_BRANCH:
            _run(["git", "push", "-u", "origin", branch], repo_path)
            result["branch_pushed"] = True

        repo = github.get_repo(full_name)
        metadata = _load_metadata(repo_path, proposal)
        if PUBLISH_UPDATE_METADATA:
            _update_metadata(repo, metadata)
            result["metadata_updated"] = True
        if PUBLISH_RENAME_REPOSITORIES and proposed_name and proposed_name != repo_name:
            repo.edit(name=proposed_name)
            result["renamed"] = True
            _update_origin_url(repo_path, full_name, proposed_name)

        return result
    except Exception as exc:
        result["status"] = "failed"
        result["error"] = str(exc)
        return result


def _apply_readme(repo_path: Path) -> bool:
    proposal = repo_path / "README_PROPOSAL.md"
    if not proposal.exists():
        return False

    readme = repo_path / "README.md"
    content = proposal.read_text(encoding="utf-8")
    old_content = readme.read_text(encoding="utf-8") if readme.exists() else None
    if old_content == content:
        return False

    readme.write_text(content, encoding="utf-8")
    _run(["git", "add", "README.md"], repo_path)
    _run(["git", "commit", "-m", "Apply repository README cleanup"], repo_path)
    return True


def _load_metadata(repo_path: Path, proposal: dict[str, Any]) -> dict[str, Any]:
    metadata = proposal.get("metadata")
    if isinstance(metadata, dict):
        return metadata

    path = repo_path / "repo_metadata_proposal.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    for file_plan in proposal.get("files", []):
        if file_plan.get("path") == "repo_metadata_proposal.json":
            return json.loads(file_plan.get("content", "{}"))
    return {}


def _update_metadata(repo: Any, metadata: dict[str, Any]) -> None:
    description = metadata.get("description")
    topics = metadata.get("topics")
    if description:
        repo.edit(description=description[:160])
    if isinstance(topics, list):
        clean_topics = [
            str(topic).strip().lower()
            for topic in topics
            if str(topic).strip()
        ][:10]
        repo.replace_topics(clean_topics)


def _checkout_branch(repo_path: Path, branch: str) -> None:
    _run(["git", "checkout", branch], repo_path)


def _update_origin_url(repo_path: Path, full_name: str, proposed_name: str) -> None:
    owner = full_name.split("/", 1)[0]
    new_url = f"https://github.com/{owner}/{proposed_name}.git"
    _run(["git", "remote", "set-url", "origin", new_url], repo_path)


def _safe_dir_name(name: str) -> str:
    return "".join(c if c.isalnum() or c in "-_." else "_" for c in name)


def _run(args: list[str], cwd: Path) -> str:
    result = subprocess.run(
        args,
        cwd=str(cwd),
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"Command failed: {' '.join(args)}\n"
            f"stdout: {result.stdout}\n"
            f"stderr: {result.stderr}"
        )
    return result.stdout


class GitHubPublisherExecutor(AgentExecutor):

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task = context.current_task or new_task_from_user_message(context.message)
        await event_queue.enqueue_event(task)

        await event_queue.enqueue_event(
            TaskStatusUpdateEvent(
                task_id=context.task_id,
                context_id=context.context_id,
                status=TaskStatus(
                    state=TaskState.TASK_STATE_WORKING,
                    message=new_text_message("Publishing repository cleanup changes..."),
                ),
            )
        )

        raw = context.message.parts[0].text
        output = json.dumps(publish_cleanup_changes(json.loads(raw)), indent=2)

        await event_queue.enqueue_event(
            TaskArtifactUpdateEvent(
                task_id=context.task_id,
                context_id=context.context_id,
                artifact=new_text_artifact(name="publish_result", text=output),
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
