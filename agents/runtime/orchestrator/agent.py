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

from agents.runtime.orchestrator.intent import build_execution_plan, parse_instruction

AGENTS_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(AGENTS_ROOT / '.env')

SCANNER_URL = os.getenv('SCANNER_URL', 'http://127.0.0.1:9001')
EVIDENCE_URL = os.getenv('EVIDENCE_URL', 'http://127.0.0.1:9008')
CLASSIFIER_URL = os.getenv('CLASSIFIER_URL', 'http://127.0.0.1:9002')
PLANNER_URL = os.getenv('PLANNER_URL', 'http://127.0.0.1:9003')
ADVISOR_URL = os.getenv('ADVISOR_URL', 'http://127.0.0.1:9005')
WORKSPACE_WORKER_URL = os.getenv('WORKSPACE_WORKER_URL', 'http://127.0.0.1:9006')
PUBLISHER_URL = os.getenv('PUBLISHER_URL', 'http://127.0.0.1:9007')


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

        user_instruction = context.message.parts[0].text
        intent = await parse_instruction(user_instruction)
        execution_plan = build_execution_plan(intent)
        plan_agents = [step["agent"] for step in execution_plan]

        await event_queue.enqueue_event(
            TaskStatusUpdateEvent(
                task_id=context.task_id,
                context_id=context.context_id,
                status=TaskStatus(
                    state=TaskState.TASK_STATE_WORKING,
                    message=new_text_message(
                        f"Orchestrating goal '{intent['goal']}' with {', '.join(plan_agents)}..."
                    ),
                ),
            )
        )

        async with httpx.AsyncClient(timeout=120) as client:
            artifacts: dict[str, object] = {}
            last_payload = user_instruction

            if 'scanner' in plan_agents:
                last_payload = await _call_agent(client, f'{SCANNER_URL}/', user_instruction)
                artifacts['scanner'] = json.loads(last_payload)

            if 'evidence' in plan_agents:
                last_payload = await _call_agent(client, f'{EVIDENCE_URL}/', last_payload)
                artifacts['evidence'] = json.loads(last_payload)

            if 'classifier' in plan_agents:
                last_payload = await _call_agent(client, f'{CLASSIFIER_URL}/', last_payload)
                artifacts['classifier'] = json.loads(last_payload)

            if 'planner' in plan_agents:
                last_payload = await _call_agent(client, f'{PLANNER_URL}/', last_payload)
                artifacts['planner'] = json.loads(last_payload)

            if 'advisor' in plan_agents:
                advisor_input = _advisor_input(artifacts)
                last_payload = await _call_agent(client, f'{ADVISOR_URL}/', json.dumps(advisor_input))
                artifacts['advisor'] = json.loads(last_payload)

            if 'workspace_worker' in plan_agents:
                last_payload = await _call_agent(client, f'{WORKSPACE_WORKER_URL}/', last_payload)
                artifacts['workspace_worker'] = json.loads(last_payload)

            if 'publisher' in plan_agents:
                publisher_input = {
                    'advisor': artifacts.get('advisor', {}),
                    'workspace_worker': artifacts.get('workspace_worker', {}),
                }
                last_payload = await _call_agent(client, f'{PUBLISHER_URL}/', json.dumps(publisher_input))
                artifacts['publisher'] = json.loads(last_payload)

        final_output = json.dumps(
            {
                'schema_version': '1.0',
                'generated_by': 'orchestrator',
                'intent': intent,
                'execution_plan': execution_plan,
                **artifacts,
            },
            indent=2,
        )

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


def _advisor_input(artifacts: dict[str, object]) -> dict[str, object]:
    return {
        'scanner': artifacts.get('scanner', []),
        'evidence': artifacts.get('evidence', []),
        'classifier': artifacts.get('classifier', []),
        'planner': artifacts.get('planner', []),
    }
