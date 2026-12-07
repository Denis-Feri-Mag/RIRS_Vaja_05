import hmac
import json


class BearerMiddleware:
    """Pred poti pod prefix postavi preverjanje zetona Authorization: Bearer.

    Druge poti, npr. /health in /api, gredo mimo. Ce zeton ni nastavljen,
    pot MCP ostane zaprta in vrne 503, nikoli ne ostane odprta.
    """

    def __init__(self, app, token, prefix="/mcp"):
        self.app = app
        self.token = token
        self.prefix = prefix

    def _is_protected(self, path):
        return path == self.prefix or path.startswith(self.prefix + "/")

    async def _odgovor(self, send, status, napaka, glave=()):
        telo = json.dumps({"napaka": napaka}).encode()
        await send(
            {
                "type": "http.response.start",
                "status": status,
                "headers": [(b"content-type", b"application/json"), *glave],
            }
        )
        await send({"type": "http.response.body", "body": telo})

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not self._is_protected(scope["path"]):
            await self.app(scope, receive, send)
            return
        if not self.token:
            await self._odgovor(send, 503, "MCP ni nastavljen.")
            return
        glava = dict(scope["headers"]).get(b"authorization", b"").decode("latin-1")
        pricakovano = f"Bearer {self.token}"
        if not hmac.compare_digest(glava.encode(), pricakovano.encode()):
            await self._odgovor(send, 401, "Manjka ali je napačen žeton.", [(b"www-authenticate", b"Bearer")])
            return
        await self.app(scope, receive, send)
