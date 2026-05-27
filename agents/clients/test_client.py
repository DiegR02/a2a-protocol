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
load_dotenv(AGENTS_ROOT / ".env")

ORCHESTRATOR_URL = os.getenv("ORCHESTRATOR_URL", "http://127.0.0.1:9004").rstrip("/") + "/"
DEFAULT_INSTRUCTION = "Analiza mis repositorios de GitHub"


def extract_text(response: dict) -> str:
    task = response["result"]["task"]
    for artifact in task.get("artifacts", []):
        for part in artifact.get("parts", []):
            if "text" in part:
                return part["text"]
    raise ValueError("No text artifact found")


async def main() -> None:
    instruction = " ".join(sys.argv[1:]).strip() or DEFAULT_INSTRUCTION
    request = SendMessageRequest(
        message=new_text_message(
            instruction,
            role=Role.ROLE_USER,
        )
    )
    payload = {
        "jsonrpc": "2.0",
        "id": "test-client",
        "method": "SendMessage",
        "params": MessageToDict(request),
    }

    async with httpx.AsyncClient(timeout=180) as client:
        response = await client.post(
            ORCHESTRATOR_URL,
            json=payload,
            headers={"A2A-Version": "1.0"},
        )
        response.raise_for_status()
        data = response.json()

    if "error" in data:
        raise RuntimeError(data["error"])

    print(json.dumps(json.loads(extract_text(data)), indent=2))


if __name__ == "__main__":
    asyncio.run(main())
