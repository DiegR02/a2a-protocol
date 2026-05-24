import json
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from a2a.helpers import new_task_from_user_message, new_text_artifact, new_text_message
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.types.a2a_pb2 import TaskArtifactUpdateEvent, TaskState, TaskStatus, TaskStatusUpdateEvent
from github import Github, GithubException


AGENTS_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(AGENTS_ROOT / ".env")

README_LIMIT = 12000
MANIFEST_LIMIT = 20000
MAX_TREE_PATHS = 120
MAX_TREE_DEPTH = 4
EXCLUDED_TREE_PARTS = {
    ".git",
    ".idea",
    ".vscode",
    "node_modules",
    "vendor",
    "storage",
    "dist",
    "build",
    "target",
    ".gradle",
    "__pycache__",
}


def enrich_repositories(repos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    token = os.getenv("GITHUB_TOKEN")
    github = Github(token) if token else None
    enriched = []
    for repo in repos:
        enriched.append(enrich_repository(repo, github))
    return enriched


def enrich_repository(repo: dict[str, Any], github: Github | None = None) -> dict[str, Any]:
    root_files = repo.get("root_files")
    tree_paths = repo.get("tree_paths")
    readme_text = repo.get("readme_text")
    manifest_contents = repo.get("manifest_contents", {})

    if github and repo.get("full_name") and root_files is None:
        root_files, tree_paths, readme_text, manifest_contents = _fetch_repository_evidence(
            github,
            repo["full_name"],
        )

    evidence = build_repository_evidence(
        repo,
        root_files=root_files or [],
        tree_paths=tree_paths or root_files or [],
        readme_text=readme_text or "",
        manifest_contents=manifest_contents or {},
    )
    return {**repo, "evidence": evidence}


def build_repository_evidence(
    repo: dict[str, Any],
    root_files: list[str],
    readme_text: str,
    manifest_contents: dict[str, str],
    tree_paths: list[str] | None = None,
) -> dict[str, Any]:
    name = repo.get("name", "")
    language = repo.get("language")
    corpus = " ".join(
        [
            name,
            language or "",
            readme_text[:README_LIMIT],
            " ".join(root_files),
            " ".join(tree_paths or []),
            " ".join(manifest_contents.values())[:MANIFEST_LIMIT],
        ]
    ).lower()
    root_lower = {path.lower() for path in root_files}
    filtered_tree = _filter_tree_paths(tree_paths or root_files)

    frameworks = _detect_frameworks(corpus, root_lower)
    project_kinds = _detect_project_kinds(corpus, frameworks)
    learning_signals = _detect_learning_signals(corpus)
    quality_signals = _detect_quality_signals(root_lower, corpus)
    missing_signals = _detect_missing_signals(root_lower, repo)
    suggested_topics = _suggest_topics(repo, frameworks, project_kinds, learning_signals)

    return {
        "root_files": sorted(root_files),
        "tree_paths": filtered_tree,
        "structure_summary": _structure_summary(root_files, filtered_tree),
        "manifests": sorted(manifest_contents.keys()),
        "frameworks": frameworks,
        "project_kind_signals": project_kinds,
        "learning_signals": learning_signals,
        "quality_signals": quality_signals,
        "missing_signals": missing_signals,
        "suggested_topics": suggested_topics,
        "description_hints": _description_hints(repo, frameworks, project_kinds, learning_signals),
        "confidence": _confidence(root_files, readme_text, manifest_contents),
    }


def _fetch_repository_evidence(
    github: Github,
    full_name: str,
) -> tuple[list[str], list[str], str, dict[str, str]]:
    repo = github.get_repo(full_name)
    root_files = []
    tree_paths = []
    manifest_contents = {}
    try:
        contents = repo.get_contents("")
        root_files = [item.path for item in contents]
    except GithubException:
        root_files = []

    try:
        tree = repo.get_git_tree(repo.default_branch, recursive=True)
        tree_paths = [item.path for item in tree.tree if item.type in {"blob", "tree"}]
    except GithubException:
        tree_paths = root_files

    readme_text = ""
    try:
        readme_text = repo.get_readme().decoded_content.decode("utf-8", errors="replace")
    except GithubException:
        readme_text = ""

    for path in _candidate_manifest_paths(root_files):
        try:
            item = repo.get_contents(path)
            manifest_contents[path] = item.decoded_content.decode("utf-8", errors="replace")
        except GithubException:
            continue

    return root_files, tree_paths, readme_text, manifest_contents


def _filter_tree_paths(paths: list[str]) -> list[str]:
    filtered = []
    for path in paths:
        normalized = path.replace("\\", "/").strip("/")
        if not normalized:
            continue
        parts = normalized.split("/")
        if len(parts) > MAX_TREE_DEPTH:
            continue
        if any(part in EXCLUDED_TREE_PARTS for part in parts):
            continue
        filtered.append(normalized)
    return sorted(dict.fromkeys(filtered))[:MAX_TREE_PATHS]


def _structure_summary(root_files: list[str], tree_paths: list[str]) -> dict[str, Any]:
    top_level_dirs = sorted(
        {
            path.split("/", 1)[0]
            for path in tree_paths
            if "/" in path
        }
    )
    top_level_files = sorted(path for path in root_files if "/" not in path)
    return {
        "top_level_files": top_level_files[:40],
        "top_level_directories": top_level_dirs[:40],
        "sample_paths": tree_paths[:60],
    }


def _candidate_manifest_paths(root_files: list[str]) -> list[str]:
    candidates = {
        "package.json",
        "composer.json",
        "pom.xml",
        "build.gradle",
        "settings.gradle",
        "requirements.txt",
        "pyproject.toml",
        "fxmanifest.lua",
        "__resource.lua",
    }
    return [path for path in root_files if path.lower() in candidates]


def _detect_frameworks(corpus: str, root_files: set[str]) -> list[str]:
    checks = {
        "laravel": ["laravel", "artisan", "composer.json"],
        "spring": ["spring-boot", "springframework", "javaspring"],
        "android": ["androidmanifest", "android studio", "com.android.application"],
        "fivem": ["fivem", "fxmanifest.lua", "__resource.lua", "citizenfx"],
        "k6": ["k6", "loadtest", "load test", "performance testing"],
        "docx": ["docx", "office open xml"],
        "nodejs": ["package.json", "node", "npm"],
        "selenium": ["selenium"],
    }
    frameworks = []
    for framework, needles in checks.items():
        if any(needle in corpus or needle in root_files for needle in needles):
            frameworks.append(framework)
    return sorted(dict.fromkeys(frameworks))


def _detect_project_kinds(corpus: str, frameworks: list[str]) -> list[str]:
    kinds = []
    if "laravel" in frameworks or "spring" in frameworks:
        kinds.append("web-application")
    if "android" in frameworks:
        kinds.append("mobile-application")
    if "fivem" in frameworks:
        kinds.append("game-server-resource")
    if "k6" in frameworks:
        kinds.append("load-testing")
    if "docx" in frameworks:
        kinds.append("document-automation")
    if "crud" in corpus:
        kinds.append("crud-application")
    if "tcp" in corpus or "socket" in corpus:
        kinds.append("networking-example")
    if "template" in corpus:
        kinds.append("template")
    if "calculator" in corpus:
        kinds.append("calculator")
    return sorted(dict.fromkeys(kinds or ["general-project"]))


def _detect_learning_signals(corpus: str) -> list[str]:
    checks = {
        "exercise": ["exercise", "ejercicio", "ejercicios"],
        "practice": ["practice", "practical", "learning", "learn"],
        "demo": ["demo", "sample", "example"],
        "tutorial": ["tutorial", "course", "workshop"],
        "template": ["template", "starter"],
    }
    signals = []
    for signal, needles in checks.items():
        if any(needle in corpus for needle in needles):
            signals.append(signal)
    return signals


def _detect_quality_signals(root_files: set[str], corpus: str) -> list[str]:
    signals = []
    if any(path.startswith(".github/workflows") for path in root_files) or ".github" in root_files:
        signals.append("has-ci")
    if any(path in root_files for path in {"tests", "test", "__tests__"}) or "phpunit" in corpus or "junit" in corpus:
        signals.append("has-tests")
    if any(path.lower().startswith("license") for path in root_files):
        signals.append("has-license")
    if "dockerfile" in root_files or "docker-compose.yml" in root_files:
        signals.append("has-container-config")
    return signals


def _detect_missing_signals(root_files: set[str], repo: dict[str, Any]) -> list[str]:
    missing = []
    if not repo.get("has_description"):
        missing.append("missing-description")
    if not repo.get("has_topics"):
        missing.append("missing-topics")
    if not repo.get("has_readme"):
        missing.append("missing-readme")
    if not any(path.lower().startswith("license") for path in root_files):
        missing.append("missing-license")
    if not any(path in root_files for path in {"tests", "test", "__tests__"}):
        missing.append("no-obvious-tests")
    return missing


def _suggest_topics(
    repo: dict[str, Any],
    frameworks: list[str],
    project_kinds: list[str],
    learning_signals: list[str],
) -> list[str]:
    topics = []
    language = repo.get("language")
    if language:
        topics.append(language.lower().replace(" ", "-"))
    topics.extend(frameworks)
    topics.extend(project_kinds)
    if learning_signals:
        topics.append("learning-project")
    return sorted(dict.fromkeys(topic for topic in topics if topic))[:10]


def _description_hints(
    repo: dict[str, Any],
    frameworks: list[str],
    project_kinds: list[str],
    learning_signals: list[str],
) -> list[str]:
    hints = []
    if frameworks:
        hints.append(f"Stack: {', '.join(frameworks)}")
    if project_kinds:
        hints.append(f"Project type: {', '.join(project_kinds)}")
    if learning_signals:
        hints.append("Position as learning or practice work, not production software.")
    if repo.get("days_since_update", 0) > 365:
        hints.append("Mention legacy or inactive status if relevant.")
    return hints


def _confidence(
    root_files: list[str],
    readme_text: str,
    manifest_contents: dict[str, str],
) -> float:
    score = 0.2
    if root_files:
        score += 0.25
    if readme_text:
        score += 0.25
    if manifest_contents:
        score += 0.25
    return min(score, 0.95)


class GitHubEvidenceExecutor(AgentExecutor):

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task = context.current_task or new_task_from_user_message(context.message)
        await event_queue.enqueue_event(task)

        await event_queue.enqueue_event(
            TaskStatusUpdateEvent(
                task_id=context.task_id,
                context_id=context.context_id,
                status=TaskStatus(
                    state=TaskState.TASK_STATE_WORKING,
                    message=new_text_message("Collecting repository evidence..."),
                ),
            )
        )

        repos = json.loads(context.message.parts[0].text)
        output = json.dumps(enrich_repositories(repos), indent=2)

        await event_queue.enqueue_event(
            TaskArtifactUpdateEvent(
                task_id=context.task_id,
                context_id=context.context_id,
                artifact=new_text_artifact(name="repository_evidence", text=output),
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
