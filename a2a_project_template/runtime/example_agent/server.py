import uvicorn
from a2a.server.apps.jsonrpc import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from starlette.applications import Starlette

from a2a_project_template.core.agent_card_loader import build_agent_card, get_agent_port
from a2a_project_template.runtime.example_agent.agent import ExampleAgentExecutor


AGENT_ID = "example_agent"

agent_card = build_agent_card(AGENT_ID)
request_handler = DefaultRequestHandler(
    agent_executor=ExampleAgentExecutor(),
    task_store=InMemoryTaskStore(),
    agent_card=agent_card,
)

routes = []
routes.extend(create_agent_card_routes(agent_card))
routes.extend(create_jsonrpc_routes(request_handler, "/"))

app = Starlette(routes=routes)


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=get_agent_port(AGENT_ID))
