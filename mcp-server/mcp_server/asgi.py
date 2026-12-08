import os

from a2wsgi import WSGIMiddleware
from starlette.routing import Mount

from mcp_server.auth import BearerMiddleware
from mcp_server.client import BackendClient
from mcp_server.server import create_mcp


def create_asgi(flask_app, token=None, client=None):
    """Ena ASGI aplikacija: /mcp je MCP strežnik za žetonom, vse ostalo je Flask backend."""
    app = create_mcp(client or BackendClient()).streamable_http_app()
    app.router.routes.append(Mount("/", app=WSGIMiddleware(flask_app)))
    app.add_middleware(BearerMiddleware, token=token, prefix="/mcp")
    return app


def build():
    from app import create_app

    return create_asgi(create_app(), token=os.environ.get("MCP_TOKEN"))
