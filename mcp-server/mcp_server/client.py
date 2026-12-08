import os

import httpx

DEFAULT_BACKEND_URL = "http://127.0.0.1:5000"


class BackendError(Exception):
    """Napaka backenda, sporocilo je ze berljivo za agenta."""


class BackendClient:
    """Majhen odjemalec za obstojeci API. Prijavi se z racunom agenta in si zapomni zeton."""

    def __init__(self, base_url=None, email=None, geslo=None, transport=None):
        self.base_url = (base_url or os.environ.get("BACKEND_URL") or DEFAULT_BACKEND_URL).rstrip("/")
        self.email = email
        self.geslo = geslo
        self._transport = transport
        self._token = None

    def _credentials(self):
        email = self.email or os.environ.get("AGENT_EMAIL")
        geslo = self.geslo or os.environ.get("AGENT_GESLO")
        if not email or not geslo:
            raise BackendError("Strežnik nima nastavljenih AGENT_EMAIL in AGENT_GESLO.")
        return email, geslo

    def _http(self):
        return httpx.AsyncClient(base_url=self.base_url, timeout=15, transport=self._transport)

    async def _login(self, http):
        email, geslo = self._credentials()
        try:
            odgovor = await http.post("/api/login", json={"email": email, "geslo": geslo})
        except httpx.HTTPError as napaka:
            raise BackendError(f"Backend na {self.base_url} ni dosegljiv: {napaka.__class__.__name__}.") from napaka
        if odgovor.status_code != 200:
            raise BackendError("Prijava računa agenta ni uspela. Preveri AGENT_EMAIL in AGENT_GESLO.")
        self._token = odgovor.json()["token"]

    async def request(self, method, pot, **kwargs):
        async with self._http() as http:
            if self._token is None:
                await self._login(http)
            for poskus in range(2):
                try:
                    odgovor = await http.request(
                        method, pot, headers={"Authorization": f"Bearer {self._token}"}, **kwargs
                    )
                except httpx.HTTPError as napaka:
                    raise BackendError(
                        f"Backend na {self.base_url} ni dosegljiv: {napaka.__class__.__name__}."
                    ) from napaka
                if odgovor.status_code == 401 and poskus == 0:
                    await self._login(http)
                    continue
                break
        try:
            telo = odgovor.json()
        except ValueError:
            telo = None
        if odgovor.status_code >= 400:
            sporocilo = telo.get("napaka") if isinstance(telo, dict) else None
            raise BackendError(f"Backend je vrnil {odgovor.status_code}: {sporocilo or 'brez opisa napake'}")
        return telo
