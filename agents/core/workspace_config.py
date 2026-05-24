import os
from pathlib import Path

from dotenv import load_dotenv


AGENTS_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(AGENTS_ROOT / ".env")

WORKSPACE_ROOT = Path(
    os.getenv("WORKSPACE_ROOT", str(AGENTS_ROOT / "workspace"))
)
if not WORKSPACE_ROOT.is_absolute():
    WORKSPACE_ROOT = (AGENTS_ROOT.parent / WORKSPACE_ROOT).resolve()
else:
    WORKSPACE_ROOT = WORKSPACE_ROOT.resolve()
REPOS_ROOT = WORKSPACE_ROOT / "repos"
REPORTS_ROOT = WORKSPACE_ROOT / "reports"
PROPOSALS_ROOT = WORKSPACE_ROOT / "proposals"
GITHUB_USERNAME = os.getenv("GITHUB_USERNAME", "")
EXCLUDE_PROFILE_REPOSITORY = (
    os.getenv("EXCLUDE_PROFILE_REPOSITORY", "true").lower() == "true"
)
TARGET_REPOSITORIES = {
    repo.strip().lower().removesuffix(".git")
    for repo in os.getenv("TARGET_REPOSITORIES", "").split(",")
    if repo.strip()
}

REPOSITORY_OUTPUT_MODE = os.getenv("REPOSITORY_OUTPUT_MODE", "final").lower()
AUTO_PUBLISH = os.getenv("AUTO_PUBLISH", "false").lower() == "true"
CLEANUP_BRANCH_PREFIX = os.getenv(
    "CLEANUP_BRANCH_PREFIX",
    os.getenv("AI_BRANCH_PREFIX", "feature/repository-refresh"),
)
PROTECTED_BRANCHES = {
    branch.strip()
    for branch in os.getenv("PROTECTED_BRANCHES", "main,master").split(",")
    if branch.strip()
}

ALLOW_LOCAL_COMMITS = os.getenv("ALLOW_LOCAL_COMMITS", "true").lower() == "true"
ALLOW_PUSH = os.getenv("ALLOW_PUSH", "false").lower() == "true"
ALLOW_DRAFT_PR = os.getenv("ALLOW_DRAFT_PR", "false").lower() == "true"

PUBLISH_APPLY_README = os.getenv("PUBLISH_APPLY_README", "false").lower() == "true"
PUBLISH_PUSH_BRANCH = os.getenv("PUBLISH_PUSH_BRANCH", "false").lower() == "true"
PUBLISH_UPDATE_METADATA = os.getenv("PUBLISH_UPDATE_METADATA", "false").lower() == "true"
PUBLISH_RENAME_REPOSITORIES = (
    os.getenv("PUBLISH_RENAME_REPOSITORIES", "false").lower() == "true"
)
PUBLISH_ARCHIVE_REPOSITORIES = False


def normalize_repo_identity(value: str | None) -> str:
    if not value:
        return ""
    return "".join(char.lower() for char in value if char.isalnum())


def is_profile_repository(repo_name: str | None, full_name: str | None = None) -> bool:
    if not EXCLUDE_PROFILE_REPOSITORY:
        return False

    username = normalize_repo_identity(GITHUB_USERNAME)
    if not username:
        return False

    names = [repo_name]
    if full_name and "/" in full_name:
        names.append(full_name.rsplit("/", 1)[-1])

    return any(normalize_repo_identity(name) == username for name in names)


def is_target_repository(repo_name: str | None, full_name: str | None = None) -> bool:
    if not TARGET_REPOSITORIES:
        return True

    candidates = {str(repo_name or "").lower().removesuffix(".git")}
    if full_name:
        normalized_full_name = str(full_name).lower().removesuffix(".git")
        candidates.add(normalized_full_name)
        if "/" in full_name:
            candidates.add(normalized_full_name.rsplit("/", 1)[-1])

    return bool(candidates & TARGET_REPOSITORIES)


def ensure_workspace() -> None:
    for path in (WORKSPACE_ROOT, REPOS_ROOT, REPORTS_ROOT, PROPOSALS_ROOT):
        path.mkdir(parents=True, exist_ok=True)


def assert_inside_workspace(path: Path) -> None:
    resolved = path.resolve()
    if resolved != WORKSPACE_ROOT and WORKSPACE_ROOT not in resolved.parents:
        raise ValueError(f"Path is outside workspace: {resolved}")
