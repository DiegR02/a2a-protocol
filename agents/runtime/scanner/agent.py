import os
import json
from datetime import datetime, timezone
from pathlib import Path

from github import Github, GithubException
from dotenv import load_dotenv

from a2a.helpers import new_task_from_user_message, new_text_artifact, new_text_message
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.types.a2a_pb2 import TaskArtifactUpdateEvent, TaskState, TaskStatus, TaskStatusUpdateEvent
from agents.core.workspace_config import is_profile_repository, is_target_repository

AGENTS_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(AGENTS_ROOT / '.env')


class GitHubScannerExecutor(AgentExecutor):

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task = context.current_task or new_task_from_user_message(context.message)
        await event_queue.enqueue_event(task)

        await event_queue.enqueue_event(
            TaskStatusUpdateEvent(
                task_id=context.task_id,
                context_id=context.context_id,
                status=TaskStatus(
                    state=TaskState.TASK_STATE_WORKING,
                    message=new_text_message('Escaneando repositorios de GitHub...'),
                ),
            )
        )

        token = os.getenv('GITHUB_TOKEN')
        username = os.getenv('GITHUB_USERNAME')
        if not token or not username:
            raise ValueError('GITHUB_TOKEN and GITHUB_USERNAME must be set')

        g = Github(token)
        user = g.get_user(username)
        repos = user.get_repos(type='owner')

        result = []
        for repo in repos:
            if is_profile_repository(repo.name, repo.full_name):
                continue
            if not is_target_repository(repo.name, repo.full_name):
                continue

            last_updated = repo.updated_at.replace(tzinfo=timezone.utc)
            days_since_update = (datetime.now(timezone.utc) - last_updated).days

            has_readme = False
            try:
                has_readme = repo.get_readme() is not None
            except GithubException:
                has_readme = False

            result.append({
                'name': repo.name,
                'full_name': repo.full_name,
                'html_url': repo.html_url,
                'clone_url': repo.clone_url,
                'default_branch': repo.default_branch,
                'language': repo.language,
                'days_since_update': days_since_update,
                'has_description': bool(repo.description),
                'has_topics': len(repo.get_topics()) > 0,
                'has_readme': has_readme,
                'is_archived': repo.archived,
            })

        output = json.dumps(result, indent=2)

        await event_queue.enqueue_event(
            TaskArtifactUpdateEvent(
                task_id=context.task_id,
                context_id=context.context_id,
                artifact=new_text_artifact(name='repos', text=output),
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
        raise Exception('cancel not supported')
