import httpx
import pytest

from mcp_server.asgi import create_asgi

INIT = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}},
}
HEADERS = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}


def asgi_client(app):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver")


async def test_mcp_brez_zetona_401(asgi_app):
    async with asgi_client(asgi_app) as http:
        odgovor = await http.post("/mcp", json=INIT, headers=HEADERS)
    assert odgovor.status_code == 401
    assert odgovor.headers["www-authenticate"] == "Bearer"


async def test_mcp_napacen_zeton_401(asgi_app):
    async with asgi_client(asgi_app) as http:
        odgovor = await http.post("/mcp", json=INIT, headers={**HEADERS, "Authorization": "Bearer napacen"})
    assert odgovor.status_code == 401


async def test_mcp_pravilen_zeton(asgi_app):
    async with asgi_client(asgi_app) as http:
        async with asgi_app.router.lifespan_context(asgi_app):
            odgovor = await http.post("/mcp", json=INIT, headers={**HEADERS, "Authorization": "Bearer skrivnost"})
    assert odgovor.status_code == 200
    assert odgovor.json()["result"]["serverInfo"]["name"] == "glass"


async def test_health_in_api_brez_zetona(asgi_app):
    async with asgi_client(asgi_app) as http:
        health = await http.get("/health")
        assert health.status_code == 200
        assert health.json() == {"status": "ok"}
        prijava = await http.post("/api/login", json={"email": "agent@test.si", "geslo": "tajno"})
        assert prijava.status_code == 200


@pytest.mark.parametrize("zeton", [None, ""])
async def test_brez_nastavljenega_zetona_je_mcp_zaprt(flask_app, client, zeton):
    app = create_asgi(flask_app, token=zeton, client=client)
    async with asgi_client(app) as http:
        odgovor = await http.post("/mcp", json=INIT, headers={**HEADERS, "Authorization": "Bearer "})
        health = await http.get("/health")
    assert odgovor.status_code == 503
    assert health.status_code == 200
