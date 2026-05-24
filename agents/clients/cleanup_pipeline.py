import asyncio
import json
import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv
from a2a.helpers import new_text_message
from a2a.types.a2a_pb2 import Role, SendMessageRequest
from google.protobuf.json_format import MessageToDict


AGENTS_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = AGENTS_ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agents.core.workspace_config import REPORTS_ROOT

load_dotenv(AGENTS_ROOT / ".env")

ORCHESTRATOR_URL = os.getenv("ORCHESTRATOR_URL", "http://127.0.0.1:9004")
ADVISOR_URL = os.getenv("ADVISOR_URL", "http://127.0.0.1:9005")
WORKSPACE_WORKER_URL = os.getenv("WORKSPACE_WORKER_URL", "http://127.0.0.1:9006")
PUBLISHER_URL = os.getenv("PUBLISHER_URL", "http://127.0.0.1:9007")
PIPELINE_TIMEOUT_SECONDS = float(os.getenv("PIPELINE_TIMEOUT_SECONDS", "900"))
AUTO_PUBLISH = os.getenv("AUTO_PUBLISH", "false").lower() == "true"


def extract_text(response: dict) -> str:
    task = response["result"]["task"]
    for artifact in task.get("artifacts", []):
        for part in artifact.get("parts", []):
            if "text" in part:
                return part["text"]
    raise ValueError("No text artifact found")


async def call_agent(client: httpx.AsyncClient, url: str, message: str) -> str:
    request = SendMessageRequest(
        message=new_text_message(message, role=Role.ROLE_USER)
    )
    payload = {
        "jsonrpc": "2.0",
        "id": "cleanup-pipeline",
        "method": "SendMessage",
        "params": MessageToDict(request),
    }
    response = await client.post(
        f"{url}/",
        json=payload,
        headers={"A2A-Version": "1.0"},
    )
    response.raise_for_status()
    data = response.json()
    if "error" in data:
        raise RuntimeError(data["error"])
    return extract_text(data)


async def main() -> None:
    async with httpx.AsyncClient(timeout=PIPELINE_TIMEOUT_SECONDS) as client:
        orchestrated = await call_agent(
            client,
            ORCHESTRATOR_URL,
            "Analyze my GitHub repositories and build a cleanup plan.",
        )
        updates = await call_agent(client, ADVISOR_URL, orchestrated)
        workspace_result = await call_agent(client, WORKSPACE_WORKER_URL, updates)
        output = {
            "orchestrated": json.loads(orchestrated),
            "advisor": json.loads(updates),
            "workspace_worker": json.loads(workspace_result),
        }
        if AUTO_PUBLISH:
            publish_result = await call_agent(
                client,
                PUBLISHER_URL,
                json.dumps(output),
            )
            output["publisher"] = json.loads(publish_result)

    REPORTS_ROOT.mkdir(parents=True, exist_ok=True)
    (REPORTS_ROOT / "last_cleanup_pipeline_output.json").write_text(
        json.dumps(output, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
