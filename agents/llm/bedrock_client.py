import json
import os
import asyncio
from typing import Any

import boto3
from dotenv import load_dotenv

from agents.core.workspace_config import AGENTS_ROOT


load_dotenv(AGENTS_ROOT / ".env")


class BedrockClient:
    """Small Bedrock Converse API client using Bedrock API-key auth."""

    def __init__(self) -> None:
        self.api_key = _env("AWS_BEARER_TOKEN_BEDROCK")
        self.region = _env("AWS_REGION", "us-east-1")
        self.model_id = _env("BEDROCK_MODEL_ID")
        self.timeout = float(_env("BEDROCK_TIMEOUT_SECONDS", "120"))
        if self.api_key:
            os.environ["AWS_BEARER_TOKEN_BEDROCK"] = self.api_key
        if self.region:
            os.environ["AWS_REGION"] = self.region

    @property
    def configured(self) -> bool:
        return bool(self.api_key and self.region and self.model_id)

    async def generate_text(self, system_prompt: str, user_payload: dict[str, Any]) -> str:
        if not self.configured:
            raise RuntimeError(
                "Bedrock is not configured. Set AWS_BEARER_TOKEN_BEDROCK, "
                "AWS_REGION and BEDROCK_MODEL_ID."
            )

        client = boto3.client("bedrock-runtime", region_name=self.region)
        response = await asyncio.wait_for(
            asyncio.to_thread(
                client.converse,
                modelId=self.model_id,
                inferenceConfig={
                    "maxTokens": int(_env("BEDROCK_MAX_TOKENS", "20000")),
                    "temperature": float(_env("BEDROCK_TEMPERATURE", "0.2")),
                },
                system=[{"text": system_prompt}],
                messages=[
                    {
                        "role": "user",
                        "content": [{"text": json.dumps(user_payload, indent=2)}],
                    }
                ],
            ),
            timeout=self.timeout,
        )

        return _extract_converse_text(response)

    async def generate_json(
        self,
        system_prompt: str,
        user_payload: dict[str, Any],
    ) -> dict[str, Any]:
        text = await self.generate_text(system_prompt, user_payload)
        return _parse_json_object(text)


def _extract_converse_text(data: dict[str, Any]) -> str:
    parts = data.get("output", {}).get("message", {}).get("content", [])
    text_parts = [part["text"] for part in parts if "text" in part]
    if not text_parts:
        raise ValueError("Bedrock response did not contain text output")
    return "\n".join(text_parts)


def _parse_json_object(text: str) -> dict[str, Any]:
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = stripped.strip("`")
        if stripped.startswith("json"):
            stripped = stripped[4:].strip()
    start = stripped.find("{")
    end = stripped.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ValueError("Model response did not contain a JSON object")
    return json.loads(stripped[start : end + 1])


def _env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name, default)
    if value is None:
        return None
    return value.strip()
