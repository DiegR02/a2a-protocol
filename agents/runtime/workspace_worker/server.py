import uvicorn
from starlette.applications import Starlette

from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore
from agents.core.agent_card_loader import build_agent_card, get_agent_port
from agents.runtime.workspace_worker.agent import GitHubWorkspaceWorkerExecutor


AGENT_ID = "workspace_worker"
agent_card = build_agent_card(AGENT_ID)

request_handler = DefaultRequestHandler(
    agent_executor=GitHubWorkspaceWorkerExecutor(),
    task_store=InMemoryTaskStore(),
    agent_card=agent_card,
)

routes = []
routes.extend(create_agent_card_routes(agent_card))
routes.extend(create_jsonrpc_routes(request_handler, "/"))

app = Starlette(routes=routes)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=get_agent_port(AGENT_ID))
