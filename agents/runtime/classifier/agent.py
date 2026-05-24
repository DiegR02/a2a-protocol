import json

from a2a.helpers import new_task_from_user_message, new_text_artifact, new_text_message
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.types.a2a_pb2 import TaskArtifactUpdateEvent, TaskState, TaskStatus, TaskStatusUpdateEvent


def classify_repo(repo: dict) -> dict:
    name = repo.get("name", "").lower()
    days = repo.get("days_since_update", 0)
    is_archived = repo.get("is_archived", False)
    has_description = repo.get("has_description", False)
    has_topics = repo.get("has_topics", False)
    has_readme = repo.get("has_readme", False)
    language = repo.get("language")
    evidence = repo.get("evidence", {})
    frameworks = set(evidence.get("frameworks", []))
    project_kinds = set(evidence.get("project_kind_signals", []))
    learning_signals = set(evidence.get("learning_signals", []))
    quality_signals = set(evidence.get("quality_signals", []))
    missing_signals = set(evidence.get("missing_signals", []))

    if is_archived:
        category = "abandoned"
    elif "template" in project_kinds:
        category = "template"
    elif learning_signals:
        category = "learning_project"
    elif days > 730:
        category = "abandoned"
    elif any(kind in project_kinds for kind in {"networking-example", "calculator", "crud-application"}):
        category = "practice_project"
    elif len(quality_signals) >= 2 and has_description and has_topics and has_readme:
        category = "real_project"
    elif frameworks and has_description and has_topics and has_readme and days <= 365:
        category = "portfolio_project"
    elif "learn" in name or "practice" in name or "sandbox" in name:
        category = "learning_project"
    elif days > 180 or not has_description or not has_topics:
        category = "experiment"
    elif language is None and "template" in name:
        category = "template"
    elif has_description and has_topics and has_readme:
        category = "real_project"
    else:
        category = "experiment"

    recommendations = []

    if not has_readme:
        recommendations.append("add_readme")
    if not has_description:
        recommendations.append("add_description")
    if not has_topics:
        recommendations.append("add_topics")
    if any(c in name for c in [" ", "_"]) or not name.islower():
        recommendations.append("normalize_name")
    if "missing-license" in missing_signals:
        recommendations.append("review_license")
    if "no-obvious-tests" in missing_signals and category in {"real_project", "portfolio_project"}:
        recommendations.append("review_tests")

    return {
        **repo,
        "category": category,
        "project_kind": sorted(project_kinds),
        "portfolio_status": _portfolio_status(category, days, quality_signals),
        "recommendations": recommendations,
    }


def _portfolio_status(category: str, days: int, quality_signals: set[str]) -> str:
    if category == "abandoned" or days > 730:
        return "legacy"
    if category in {"learning_project", "practice_project"}:
        return "learning"
    if category == "template":
        return "reusable"
    if category in {"real_project", "portfolio_project"} and len(quality_signals) >= 2:
        return "showcase"
    if category in {"real_project", "portfolio_project"}:
        return "presentable"
    return "needs-context"


class GitHubClassifierExecutor(AgentExecutor):

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task = context.current_task or new_task_from_user_message(context.message)
        await event_queue.enqueue_event(task)

        await event_queue.enqueue_event(
            TaskStatusUpdateEvent(
                task_id=context.task_id,
                context_id=context.context_id,
                status=TaskStatus(
                    state=TaskState.TASK_STATE_WORKING,
                    message=new_text_message("Clasificando repositorios..."),
                ),
            )
        )

        raw = context.message.parts[0].text
        repos = json.loads(raw)
        classified = [classify_repo(repo) for repo in repos]
        output = json.dumps(classified, indent=2)

        await event_queue.enqueue_event(
            TaskArtifactUpdateEvent(
                task_id=context.task_id,
                context_id=context.context_id,
                artifact=new_text_artifact(name="classified_repos", text=output),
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
