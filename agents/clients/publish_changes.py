import asyncio
import json
import os
from pathlib import Path

import httpx
from a2a.helpers import new_text_message
from a2a.types.a2a_pb2 import Role, SendMessageRequest
from google.protobuf.json_format import MessageToDict


PUBLISHER_URL = os.getenv("PUBLISHER_URL", "http://127.0.0.1:9007")
PIPELINE_OUTPUT = Path(
    os.getenv(
        "PIPELINE_OUTPUT",
        "agents/workspace/reports/last_cleanup_pipeline_output.json",
    )
)
PIPELINE_TIMEOUT_SECONDS = float(os.getenv("PIPELINE_TIMEOUT_SECONDS", "900"))


def extract_text(response: dict) -> str:
    task = response["result"]["task"]
    for artifact in task.get("artifacts", []):
        for part in artifact.get("parts", []):
            if "text" in part:
                return part["text"]
    raise ValueError("No text artifact found")


async def main() -> None:
    payload_text = PIPELINE_OUTPUT.read_text(encoding="utf-8-sig")
    request = SendMessageRequest(
        message=new_text_message(payload_text, role=Role.ROLE_USER)
    )
    payload = {
        "jsonrpc": "2.0",
        "id": "publish-changes",
        "method": "SendMessage",
        "params": MessageToDict(request),
    }
    async with httpx.AsyncClient(timeout=PIPELINE_TIMEOUT_SECONDS) as client:
        response = await client.post(
            f"{PUBLISHER_URL}/",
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
