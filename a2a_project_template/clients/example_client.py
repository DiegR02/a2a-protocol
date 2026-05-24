import asyncio
import json
import sys
from pathlib import Path

import httpx
from a2a.helpers import new_text_message
from a2a.types.a2a_pb2 import Role, SendMessageRequest
from google.protobuf.json_format import MessageToDict


PROJECT_PARENT = Path(__file__).resolve().parents[2]
if str(PROJECT_PARENT) not in sys.path:
    sys.path.insert(0, str(PROJECT_PARENT))


EXAMPLE_AGENT_URL = "http://127.0.0.1:9010"


def extract_text(response: dict) -> str:
    task = response["result"]["task"]
    for artifact in task.get("artifacts", []):
        for part in artifact.get("parts", []):
            if "text" in part:
                return part["text"]
    raise ValueError("No text artifact found")


async def main() -> None:
    request = SendMessageRequest(
        message=new_text_message("Hello from the example client", role=Role.ROLE_USER)
    )
    payload = {
        "jsonrpc": "2.0",
        "id": "example-client",
        "method": "SendMessage",
        "params": MessageToDict(request),
    }

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            f"{EXAMPLE_AGENT_URL}/",
            json=payload,
            headers={"A2A-Version": "1.0"},
        )
        response.raise_for_status()
        print(json.dumps(json.loads(extract_text(response.json())), indent=2))


if __name__ == "__main__":
    asyncio.run(main())
