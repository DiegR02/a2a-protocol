import json
import subprocess
from pathlib import Path
from typing import Any

from a2a.helpers import new_task_from_user_message, new_text_artifact, new_text_message
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.types.a2a_pb2 import TaskArtifactUpdateEvent, TaskState, TaskStatus, TaskStatusUpdateEvent

from agents.core.workspace_config import (
    CLEANUP_BRANCH_PREFIX,
    ALLOW_LOCAL_COMMITS,
    ALLOW_PUSH,
    PROTECTED_BRANCHES,
    REPOS_ROOT,
    REPORTS_ROOT,
    assert_inside_workspace,
    ensure_workspace,
    is_profile_repository,
)


def apply_workspace_proposals(advisor_payload: dict[str, Any]) -> dict[str, Any]:
    ensure_workspace()
    results = []
    for proposal in advisor_payload.get("updates", advisor_payload.get("proposals", [])):
        results.append(_apply_repo_proposal(proposal))

    report = {
        "schema_version": "1.0",
        "generated_by": "workspace_worker",
        "allow_local_commits": ALLOW_LOCAL_COMMITS,
        "allow_push": ALLOW_PUSH,
        "results": results,
    }
    _write_report(report)
    _write_markdown_review(advisor_payload, report)
    return report


def _apply_repo_proposal(proposal: dict[str, Any]) -> dict[str, Any]:
    repo_name = proposal.get("repo")
    clone_url = proposal.get("clone_url")
    branch = proposal.get("branch")
    default_branch = proposal.get("default_branch") or "main"
    full_name = proposal.get("full_name")
    proposed_name = proposal.get("proposed_name")

    if not repo_name or not clone_url:
        return _failed(repo_name, "Proposal is missing repo or clone_url")
    if (
        is_profile_repository(repo_name, full_name)
        or is_profile_repository(proposed_name)
    ):
        return {
            "repo": repo_name,
            "status": "skipped",
            "reason": "Profile repository is excluded from workspace changes",
            "pushed": False,
            "has_changes": False,
        }
    if not branch or not branch.startswith(f"{CLEANUP_BRANCH_PREFIX}-"):
        return _failed(repo_name, f"Unsafe branch name: {branch}")
    if branch in PROTECTED_BRANCHES:
        return _failed(repo_name, f"Refusing to use protected branch: {branch}")

    repo_path = REPOS_ROOT / _safe_dir_name(repo_name)
    assert_inside_workspace(repo_path)

    try:
        if repo_path.exists():
            _ensure_git_repo(repo_path)
        else:
            _run(["git", "clone", clone_url, str(repo_path)], REPOS_ROOT)

        _ensure_clean_worktree(repo_path)
        _checkout_branch(repo_path, branch, default_branch)
        _ensure_git_identity(repo_path)

        changed_files = []
        for file_plan in proposal.get("files", []):
            changed_files.append(_write_file_plan(repo_path, file_plan))

        changed_files = [path for path in changed_files if path]
        has_changes = _has_changes(repo_path)
        commit = None
        pushed = False

        if has_changes and ALLOW_LOCAL_COMMITS:
            _run(["git", "add", "."], repo_path)
            message = f"Update repository presentation for {repo_name}"
            _run(["git", "commit", "-m", message], repo_path)
            commit = _run(["git", "rev-parse", "--short", "HEAD"], repo_path).strip()

        if ALLOW_PUSH:
            _run(["git", "push", "-u", "origin", branch], repo_path)
            pushed = True

        return {
            "repo": repo_name,
            "status": "ok",
            "local_path": str(repo_path),
            "branch": branch,
            "commit": commit,
            "changed_files": changed_files,
            "pushed": pushed,
            "has_changes": has_changes,
        }
    except Exception as exc:
        return _failed(repo_name, str(exc), repo_path)


def _checkout_branch(repo_path: Path, branch: str, default_branch: str) -> None:
    _remove_stale_git_lock(repo_path)
    branches = _run(["git", "branch", "--list", branch], repo_path)
    if branches.strip():
        _run(["git", "checkout", branch], repo_path)
        return

    _run(["git", "fetch", "origin"], repo_path)
    base = f"origin/{default_branch}"
    _run(["git", "checkout", "-b", branch, base], repo_path)


def _write_file_plan(repo_path: Path, file_plan: dict[str, Any]) -> str | None:
    if file_plan.get("operation") != "upsert":
        raise ValueError(f"Unsupported operation: {file_plan.get('operation')}")

    relative = str(file_plan.get("path", "")).replace("\\", "/").strip("/")
    if not relative or relative.startswith("../") or "/../" in relative:
        raise ValueError(f"Unsafe file path: {relative}")

    target = repo_path / relative
    resolved = target.resolve()
    if resolved != repo_path.resolve() and repo_path.resolve() not in resolved.parents:
        raise ValueError(f"File path escapes repo: {relative}")

    target.parent.mkdir(parents=True, exist_ok=True)
    content = str(file_plan.get("content", ""))
    target.write_text(content, encoding="utf-8")
    return relative


def _write_report(report: dict[str, Any]) -> None:
    REPORTS_ROOT.mkdir(parents=True, exist_ok=True)
    path = REPORTS_ROOT / "last_workspace_run.json"
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")


def _write_markdown_review(advisor_payload: dict[str, Any], report: dict[str, Any]) -> None:
    proposals = {
        proposal.get("repo"): proposal
        for proposal in advisor_payload.get("updates", advisor_payload.get("proposals", []))
    }
    lines = [
        "# Workspace Review Summary",
        "",
        "This file summarizes final repository presentation updates prepared on",
        "review branches. Default branches are not modified by this workflow.",
        "",
        "| Repo | Proposed Name | Branch | Commit | Pushed | Status |",
        "|---|---|---|---|---|---|",
    ]
    for result in report.get("results", []):
        repo = result.get("repo")
        proposal = proposals.get(repo, {})
        lines.append(
            "| {repo} | {proposed} | {branch} | {commit} | {pushed} | {status} |".format(
                repo=repo,
                proposed=proposal.get("proposed_name"),
                branch=result.get("branch"),
                commit=result.get("commit"),
                pushed=result.get("pushed"),
                status=result.get("status"),
            )
        )
    lines.extend(
        [
            "",
            "## Next Human Review Steps",
            "",
            "1. Inspect each local repository branch.",
            "2. Open or review the pushed branch on GitHub.",
            "3. Merge only after manual review.",
        ]
    )
    path = REPORTS_ROOT / "workspace_review_summary.md"
    path.write_text("\n".join(lines), encoding="utf-8")


def _ensure_git_repo(path: Path) -> None:
    if not (path / ".git").exists():
        raise ValueError(f"Path exists but is not a git repository: {path}")


def _remove_stale_git_lock(repo_path: Path) -> None:
    lock = repo_path / ".git" / "config.lock"
    if lock.exists():
        lock.unlink()


def _ensure_clean_worktree(repo_path: Path) -> None:
    status = _run(["git", "status", "--porcelain"], repo_path)
    if status.strip():
        raise ValueError("Repository has uncommitted changes")


def _ensure_git_identity(repo_path: Path) -> None:
    name = _run_optional(["git", "config", "--get", "user.name"], repo_path).strip()
    email = _run_optional(["git", "config", "--get", "user.email"], repo_path).strip()
    if not name:
        _run(["git", "config", "user.name", "A2A Workspace Worker"], repo_path)
    if not email:
        _run(["git", "config", "user.email", "a2a-workspace-worker@example.local"], repo_path)


def _has_changes(repo_path: Path) -> bool:
    return bool(_run(["git", "status", "--porcelain"], repo_path).strip())


def _safe_dir_name(name: str) -> str:
    return "".join(c if c.isalnum() or c in "-_." else "_" for c in name)


def _failed(repo_name: str | None, error: str, repo_path: Path | None = None) -> dict[str, Any]:
    result = {
        "repo": repo_name,
        "status": "failed",
        "error": error,
    }
    if repo_path:
        result["local_path"] = str(repo_path)
    return result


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


def _run_optional(args: list[str], cwd: Path) -> str:
    result = subprocess.run(
        args,
        cwd=str(cwd),
        text=True,
        capture_output=True,
        check=False,
    )
    return result.stdout


class GitHubWorkspaceWorkerExecutor(AgentExecutor):

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task = context.current_task or new_task_from_user_message(context.message)
        await event_queue.enqueue_event(task)

        await event_queue.enqueue_event(
            TaskStatusUpdateEvent(
                task_id=context.task_id,
                context_id=context.context_id,
                status=TaskStatus(
                    state=TaskState.TASK_STATE_WORKING,
                    message=new_text_message("Applying workspace updates locally..."),
                ),
            )
        )

        raw = context.message.parts[0].text
        output = json.dumps(apply_workspace_proposals(json.loads(raw)), indent=2)

        await event_queue.enqueue_event(
            TaskArtifactUpdateEvent(
                task_id=context.task_id,
                context_id=context.context_id,
                artifact=new_text_artifact(name="workspace_result", text=output),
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
