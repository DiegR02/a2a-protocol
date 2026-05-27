import json
import os
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv


AGENTS_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(AGENTS_ROOT / ".env")

SAFE_DEFAULT_MODE = "cleanup_plan"
INTENT_BACKEND = os.getenv("ORCHESTRATOR_INTENT_BACKEND", "rules").strip().lower()
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL") or os.getenv("LOCAL_LLM_MODEL")
OLLAMA_TIMEOUT_SECONDS = float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "120"))

CAPABILITY_STEPS = {
    "repository_status_report": ["scanner", "evidence", "classifier"],
    "cleanup_plan": ["scanner", "evidence", "classifier", "planner"],
    "prepare_proposals": ["scanner", "evidence", "classifier", "planner", "advisor"],
    "prepare_workspace": [
        "scanner",
        "evidence",
        "classifier",
        "planner",
        "advisor",
        "workspace_worker",
    ],
    "publish_approved": [
        "scanner",
        "evidence",
        "classifier",
        "planner",
        "advisor",
        "workspace_worker",
        "publisher",
    ],
}

ALLOWED_OPERATIONS_BY_MODE = {
    "report_only": ["scan", "inspect", "classify"],
    "review_only": ["scan", "inspect", "classify", "plan", "generate_proposals"],
    "prepare_workspace": [
        "scan",
        "inspect",
        "classify",
        "plan",
        "generate_proposals",
        "apply_local_workspace",
    ],
    "publish_approved": [
        "scan",
        "inspect",
        "classify",
        "plan",
        "generate_proposals",
        "apply_local_workspace",
        "publish",
    ],
}

FORBIDDEN_BY_DEFAULT = ["publish", "rename", "archive", "delete"]


async def parse_instruction(raw_instruction: str) -> dict[str, Any]:
    structured = _parse_json_instruction(raw_instruction)
    if structured is not None:
        return normalize_intent(structured, source="structured")

    if INTENT_BACKEND == "ollama" and OLLAMA_MODEL:
        try:
            llm_intent = await _parse_with_ollama(raw_instruction)
            return normalize_intent(llm_intent, source="ollama")
        except Exception:
            return normalize_intent(_rules_intent(raw_instruction), source="rules_fallback")

    return normalize_intent(_rules_intent(raw_instruction), source="rules")


def normalize_intent(intent: dict[str, Any], source: str = "rules") -> dict[str, Any]:
    goal = str(intent.get("goal") or SAFE_DEFAULT_MODE).strip()
    if goal not in CAPABILITY_STEPS:
        goal = SAFE_DEFAULT_MODE

    mode = str(intent.get("mode") or _mode_for_goal(goal)).strip()
    if mode not in ALLOWED_OPERATIONS_BY_MODE:
        mode = _mode_for_goal(goal)
    if goal in {"repository_status_report", "cleanup_plan", "prepare_proposals"}:
        mode = _mode_for_goal(goal)

    if goal == "publish_approved" and mode != "publish_approved":
        goal = "prepare_workspace"

    allowed = ALLOWED_OPERATIONS_BY_MODE[mode].copy()
    default_forbidden = (
        [item for item in FORBIDDEN_BY_DEFAULT if item != "publish"]
        if mode == "publish_approved"
        else FORBIDDEN_BY_DEFAULT
    )
    forbidden = _clean_string_list(intent.get("forbidden_operations"), default_forbidden)
    for operation in default_forbidden:
        if operation not in forbidden:
            forbidden.append(operation)
    if mode != "publish_approved" and "publish" not in forbidden:
        forbidden.append("publish")

    scope = intent.get("scope") if isinstance(intent.get("scope"), dict) else {}
    requested_outputs = _clean_string_list(
        intent.get("requested_outputs"),
        _default_outputs_for_goal(goal),
    )

    return {
        "schema_version": "1.0",
        "source": source,
        "goal": goal,
        "mode": mode,
        "scope": scope,
        "requested_outputs": requested_outputs,
        "allowed_operations": allowed,
        "forbidden_operations": forbidden,
        "requires_approval_before": _approval_gates(goal, mode),
    }


def build_execution_plan(intent: dict[str, Any]) -> list[dict[str, str]]:
    goal = intent.get("goal", SAFE_DEFAULT_MODE)
    steps = CAPABILITY_STEPS.get(goal, CAPABILITY_STEPS[SAFE_DEFAULT_MODE])
    return [
        {
            "order": str(index),
            "agent": agent,
            "reason": _step_reason(agent),
        }
        for index, agent in enumerate(steps, start=1)
    ]


def _parse_json_instruction(raw_instruction: str) -> dict[str, Any] | None:
    stripped = raw_instruction.strip()
    if not stripped.startswith("{"):
        return None
    try:
        value = json.loads(stripped)
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


async def _parse_with_ollama(raw_instruction: str) -> dict[str, Any]:
    prompt = (
        "You convert a user request into a repository cleanup orchestration intent.\n"
        "Return only JSON with keys: goal, mode, scope, requested_outputs, "
        "allowed_operations, forbidden_operations.\n"
        "Valid goals: repository_status_report, cleanup_plan, prepare_proposals, "
        "prepare_workspace, publish_approved.\n"
        "Valid modes: report_only, review_only, prepare_workspace, publish_approved.\n"
        "Never choose publish_approved unless the user explicitly says approved changes "
        "should be published.\n"
        f"User request: {raw_instruction}"
    )
    async with httpx.AsyncClient(timeout=OLLAMA_TIMEOUT_SECONDS) as client:
        response = await client.post(
            f"{OLLAMA_HOST}/api/generate",
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "format": "json",
                "think": False,
                "options": {
                    "temperature": 0,
                    "num_predict": 256,
                },
            },
        )
        response.raise_for_status()
        payload = response.json()
    parsed = json.loads(payload.get("response", "{}"))
    if not isinstance(parsed, dict):
        raise ValueError("Ollama intent response was not a JSON object")
    return parsed


def _rules_intent(raw_instruction: str) -> dict[str, Any]:
    text = raw_instruction.lower()
    goal = SAFE_DEFAULT_MODE
    mode = "review_only"

    if any(word in text for word in ["solo dime", "solo lista", "status", "estado", "abandonado"]):
        goal = "repository_status_report"
        mode = "report_only"
    if any(word in text for word in ["plan", "prioriza", "priorizado", "acciones"]):
        goal = "cleanup_plan"
        mode = "review_only"
    if any(word in text for word in ["propuesta", "propuestas", "readme", "metadata"]):
        goal = "prepare_proposals"
        mode = "review_only"
    if any(word in text for word in ["prepara cambios", "workspace", "rama", "branch", "aplica en local"]):
        goal = "prepare_workspace"
        mode = "prepare_workspace"
    if _explicit_publish_request(text):
        goal = "publish_approved"
        mode = "publish_approved"

    forbidden = FORBIDDEN_BY_DEFAULT.copy()
    if any(word in text for word in ["no publiques", "sin publicar", "no publish", "review only"]):
        forbidden = ["publish", "rename", "archive", "delete"]
        if goal == "publish_approved":
            goal = "prepare_workspace"
            mode = "prepare_workspace"

    return {
        "goal": goal,
        "mode": mode,
        "scope": _scope_from_text(text),
        "forbidden_operations": forbidden,
    }


def _explicit_publish_request(text: str) -> bool:
    has_publish = any(word in text for word in ["publica", "publish", "sube", "push"])
    has_approval = any(word in text for word in ["aprobado", "approved", "confirmado"])
    return has_publish and has_approval


def _scope_from_text(text: str) -> dict[str, Any]:
    scope: dict[str, Any] = {"repositories": "all", "include_archived": False}
    filters = []
    if "abandonado" in text or "legacy" in text:
        filters.append("abandoned")
    if "sin readme" in text or "missing readme" in text:
        filters.append("missing_readme")
    if "sin metadata" in text or "sin metadatos" in text:
        filters.append("missing_metadata")
    if filters:
        scope["filters"] = filters
    return scope


def _mode_for_goal(goal: str) -> str:
    if goal == "repository_status_report":
        return "report_only"
    if goal == "prepare_workspace":
        return "prepare_workspace"
    if goal == "publish_approved":
        return "publish_approved"
    return "review_only"


def _default_outputs_for_goal(goal: str) -> list[str]:
    outputs = {
        "repository_status_report": ["inventory", "classification"],
        "cleanup_plan": ["inventory", "evidence", "classification", "plan"],
        "prepare_proposals": ["inventory", "evidence", "classification", "plan", "proposals"],
        "prepare_workspace": [
            "inventory",
            "evidence",
            "classification",
            "plan",
            "proposals",
            "workspace_changes",
        ],
        "publish_approved": [
            "inventory",
            "evidence",
            "classification",
            "plan",
            "proposals",
            "workspace_changes",
            "publish_result",
        ],
    }
    return outputs.get(goal, outputs[SAFE_DEFAULT_MODE])


def _approval_gates(goal: str, mode: str) -> list[str]:
    gates = ["publisher", "rename_repository", "archive_repository", "delete_repository"]
    if goal == "publish_approved" and mode == "publish_approved":
        return ["rename_repository", "archive_repository", "delete_repository"]
    return gates


def _clean_string_list(value: Any, default: list[str]) -> list[str]:
    if not isinstance(value, list):
        return default.copy()
    cleaned = [str(item).strip() for item in value if str(item).strip()]
    return cleaned or default.copy()


def _step_reason(agent: str) -> str:
    return {
        "scanner": "Collect factual GitHub repository inventory.",
        "evidence": "Inspect repository files and manifests for factual signals.",
        "classifier": "Classify repositories from inventory and evidence.",
        "planner": "Turn classifications into prioritized cleanup actions.",
        "advisor": "Prepare concrete README and metadata proposals.",
        "workspace_worker": "Materialize proposals in local review branches.",
        "publisher": "Publish already approved changes.",
    }[agent]
