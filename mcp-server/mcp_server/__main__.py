import os
import sys

from mcp_server.server import create_mcp


def main():
    """Samostojni zagon, ki kliče backend prek BACKEND_URL.

    Brez argumenta teče prek stdio. Z argumentom http teče na vratih 8000 za žetonom MCP_TOKEN.
    """
    mode = sys.argv[1] if len(sys.argv) > 1 else "stdio"
    mcp = create_mcp()
    if mode == "stdio":
        mcp.run(transport="stdio")
    elif mode == "http":
        import uvicorn

        from mcp_server.auth import BearerMiddleware

        app = mcp.streamable_http_app()
        app.add_middleware(BearerMiddleware, token=os.environ.get("MCP_TOKEN"), prefix="/mcp")
        uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("MCP_PORT", "8000")))
    else:
        raise SystemExit("Uporaba: python -m mcp_server [stdio|http]")


if __name__ == "__main__":
    main()
