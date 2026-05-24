import json

from a2a.helpers import new_task_from_user_message, new_text_artifact, new_text_message
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.types.a2a_pb2 import TaskArtifactUpdateEvent, TaskState, TaskStatus, TaskStatusUpdateEvent


def plan_repo(repo: dict) -> dict:
    category = repo.get("category", "experiment")
    recommendations = repo.get("recommendations", [])
    days = repo.get("days_since_update", 0)

    if category == "abandoned":
        priority = "high"
    elif category in ("real_project", "portfolio_project", "template") and recommendations:
        priority = "medium"
    elif category in {"learning_project", "practice_project"}:
        priority = "low"
    else:
        priority = "low" if days <= 180 else "medium"

    actions = []

    if "add_readme" in recommendations:
        actions.append("add_readme")
    if "add_description" in recommendations:
        actions.append("add_description")
    if "add_topics" in recommendations:
        actions.append("add_topics")
    if "normalize_name" in recommendations:
        actions.append("normalize_name")
    if "review_license" in recommendations:
        actions.append("review_license")
    if "review_tests" in recommendations:
        actions.append("review_tests")

    if not actions and category in {"real_project", "portfolio_project"}:
        actions.append("keep_as_is")

    reason = []
    if category == "abandoned":
        reason.append("Repository is old, inactive or already archived.")
    if category in {"real_project", "portfolio_project"}:
        reason.append("It shows signals of a maintained project.")
    if category == "template":
        reason.append("It looks like a reusable template or starter.")
    if category in {"learning_project", "practice_project"}:
        reason.append("It looks like a practice or learning repository.")
    if recommendations:
        reason.append("Metadata or naming needs cleanup.")
    if not reason:
        reason.append("No immediate action required.")

    return {
        "name": repo.get("name"),
        "category": category,
        "priority": priority,
        "actions": actions,
        "reason": " ".join(reason),
    }


class GitHubPlannerExecutor(AgentExecutor):

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task = context.current_task or new_task_from_user_message(context.message)
        await event_queue.enqueue_event(task)

        await event_queue.enqueue_event(
            TaskStatusUpdateEvent(
                task_id=context.task_id,
                context_id=context.context_id,
                status=TaskStatus(
                    state=TaskState.TASK_STATE_WORKING,
                    message=new_text_message("Generating repository action plan..."),
                ),
            )
        )

        raw = context.message.parts[0].text
        repos = json.loads(raw)
        planned = [plan_repo(repo) for repo in repos]
        output = json.dumps(planned, indent=2)

        await event_queue.enqueue_event(
            TaskArtifactUpdateEvent(
                task_id=context.task_id,
                context_id=context.context_id,
                artifact=new_text_artifact(name="planned_repos", text=output),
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
