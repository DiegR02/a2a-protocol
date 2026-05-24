import json
import os
from pathlib import Path

import httpx
from a2a.helpers import new_task_from_user_message, new_text_artifact, new_text_message
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.types.a2a_pb2 import (
    Role,
    SendMessageRequest,
    TaskArtifactUpdateEvent,
    TaskState,
    TaskStatus,
    TaskStatusUpdateEvent,
)
from dotenv import load_dotenv
from google.protobuf.json_format import MessageToDict

AGENTS_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(AGENTS_ROOT / '.env')

SCANNER_URL = os.getenv('SCANNER_URL', 'http://127.0.0.1:9001')
EVIDENCE_URL = os.getenv('EVIDENCE_URL', 'http://127.0.0.1:9008')
CLASSIFIER_URL = os.getenv('CLASSIFIER_URL', 'http://127.0.0.1:9002')
PLANNER_URL = os.getenv('PLANNER_URL', 'http://127.0.0.1:9003')


def _extract_text(response: dict) -> str:
    result = response.get('result', {})
    task = result.get('task', {})
    artifacts = task.get('artifacts', [])
    for artifact in artifacts:
        parts = artifact.get('parts', [])
        for part in parts:
            if 'text' in part:
                return part['text']
    raise ValueError('No text artifact found')


async def _call_agent(client: httpx.AsyncClient, url: str, message: str) -> str:
    request = SendMessageRequest(
        message=new_text_message(message, role=Role.ROLE_USER)
    )
    payload = {
        'jsonrpc': '2.0',
        'id': 1,
        'method': 'SendMessage',
        'params': MessageToDict(request),
    }
    response = await client.post(url, json=payload, headers={'A2A-Version': '1.0'})
    response.raise_for_status()
    data = response.json()
    if 'error' in data:
        raise ValueError(data['error'])
    return _extract_text(data)


class GitHubOrchestratorExecutor(AgentExecutor):

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        task = context.current_task or new_task_from_user_message(context.message)
        await event_queue.enqueue_event(task)

        await event_queue.enqueue_event(
            TaskStatusUpdateEvent(
                task_id=context.task_id,
                context_id=context.context_id,
                status=TaskStatus(
                    state=TaskState.TASK_STATE_WORKING,
                    message=new_text_message('Orchestrating scanner, evidence, classifier and planner...'),
                ),
            )
        )

        async with httpx.AsyncClient(timeout=120) as client:
            repos_json = await _call_agent(client, f'{SCANNER_URL}/', context.message.parts[0].text)
            evidence_json = await _call_agent(client, f'{EVIDENCE_URL}/', repos_json)
            classified_json = await _call_agent(client, f'{CLASSIFIER_URL}/', evidence_json)
            planned_json = await _call_agent(client, f'{PLANNER_URL}/', classified_json)

        final_output = json.dumps({
            'scanner': json.loads(repos_json),
            'evidence': json.loads(evidence_json),
            'classifier': json.loads(classified_json),
            'planner': json.loads(planned_json),
        }, indent=2)

        await event_queue.enqueue_event(
            TaskArtifactUpdateEvent(
                task_id=context.task_id,
                context_id=context.context_id,
                artifact=new_text_artifact(name='orchestrated_result', text=final_output),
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
