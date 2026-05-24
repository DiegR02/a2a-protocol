import json

from a2a.types.a2a_pb2 import AgentCard, AgentSkill

from a2a_project_template.core.config import SPECS_ROOT


AGENT_CARDS_PATH = SPECS_ROOT / "agent_cards.json"


def _load_cards() -> dict:
    return json.loads(AGENT_CARDS_PATH.read_text(encoding="utf-8"))


def get_agent_port(agent_id: str) -> int:
    cards = _load_cards()
    return int(cards[agent_id]["port"])


def build_agent_card(agent_id: str) -> AgentCard:
    cards = _load_cards()
    data = cards[agent_id]
    port = int(data["port"])
    skills = [
        AgentSkill(
            id=skill["id"],
            name=skill["name"],
            description=skill["description"],
        )
        for skill in data.get("skills", [])
    ]

    return AgentCard(
        name=data["name"],
        description=data["description"],
        url=f"http://127.0.0.1:{port}",
        version=data.get("version", "0.1.0"),
        skills=skills,
    )
