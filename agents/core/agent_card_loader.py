import json
from pathlib import Path

from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill


SPECS_ROOT = Path(__file__).resolve().parents[1] / "specs"
AGENT_CARD_SPECS = SPECS_ROOT / "agent_cards.json"


def build_agent_card(agent_id: str) -> AgentCard:
    spec = _load_specs()[agent_id]
    skill_spec = spec["skill"]
    skill = AgentSkill(
        id=skill_spec["id"],
        name=skill_spec["name"],
        description=skill_spec["description"],
        tags=skill_spec.get("tags", []),
        examples=skill_spec.get("examples", []),
    )
    port = int(spec["port"])
    return AgentCard(
        name=spec["name"],
        description=spec["description"],
        version=spec.get("version", "1.0.0"),
        default_input_modes=spec.get("default_input_modes", ["text/plain"]),
        default_output_modes=spec.get("default_output_modes", ["text/plain"]),
        capabilities=AgentCapabilities(streaming=False),
        supported_interfaces=[
            AgentInterface(
                protocol_binding="JSONRPC",
                url=f"http://127.0.0.1:{port}",
            )
        ],
        skills=[skill],
    )


def get_agent_port(agent_id: str) -> int:
    return int(_load_specs()[agent_id]["port"])


def _load_specs() -> dict:
    return json.loads(AGENT_CARD_SPECS.read_text(encoding="utf-8"))
