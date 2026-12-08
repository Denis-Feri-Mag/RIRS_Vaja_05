import json

import httpx
import pytest
from a2wsgi import WSGIMiddleware

from mcp_server.client import BackendClient, BackendError
from mcp_server.server import create_mcp, validate_date, validate_start


def test_validate_date_ok():
    assert validate_date(" 2026-12-08 ") == "2026-12-08"


@pytest.mark.parametrize("vrednost", ["", "8.12.2026", "2026-02-31", "jutri", "2026-12-08T10:00:00"])
def test_validate_date_napaka(vrednost):
    with pytest.raises(ValueError, match="LLLL-MM-DD"):
        validate_date(vrednost)


def test_validate_start():
    assert validate_start("2026-12-08T18:00:00") == "2026-12-08T18:00:00"
    with pytest.raises(ValueError, match="ISO"):
        validate_start("ob osmih")


async def call(mcp, name, args):
    rezultat = await mcp.call_tool(name, args)
    # seznam pride kot par vsebina in strukturiran odgovor, slovar samo kot besedilo JSON
    if isinstance(rezultat, tuple):
        return rezultat[1]
    return json.loads(rezultat[0].text)


async def test_tool_list_and_schema(client):
    mcp = create_mcp(client)
    tools = {t.name: t for t in await mcp.list_tools()}
    assert set(tools) == {"rezervacije_dneva", "proste_mize", "oznaci_prihod"}
    assert tools["proste_mize"].inputSchema["required"] == ["zacetek", "stevilo_oseb"]
    assert all(t.description for t in tools.values())


async def test_rezervacije_dneva(client, flask_app):
    mcp = create_mcp(client)
    rezultat = await call(mcp, "rezervacije_dneva", {"datum": "2026-12-08"})
    assert rezultat["result"][0]["id"] == 7
    assert ("GET", "/api/rezervacije/dan?datum=2026-12-08") in flask_app.config["klici"]


async def test_rezervacije_dneva_slab_datum(client, flask_app):
    mcp = create_mcp(client)
    with pytest.raises(Exception, match="LLLL-MM-DD"):
        await call(mcp, "rezervacije_dneva", {"datum": "2026-13-45"})
    assert flask_app.config["klici"] == []


async def test_proste_mize_filtrira_sedeze_in_zasedenost(client):
    mcp = create_mcp(client)
    rezultat = await call(mcp, "proste_mize", {"zacetek": "2026-12-08T18:00:00", "stevilo_oseb": 3})
    assert [m["stevilka"] for m in rezultat["result"]] == [3]


@pytest.mark.parametrize("oseb", [0, -1, 51])
async def test_proste_mize_slabo_stevilo_oseb(client, oseb):
    mcp = create_mcp(client)
    with pytest.raises(Exception, match="stevilo_oseb"):
        await call(mcp, "proste_mize", {"zacetek": "2026-12-08T18:00:00", "stevilo_oseb": oseb})


async def test_oznaci_prihod(client):
    mcp = create_mcp(client)
    rezultat = await call(mcp, "oznaci_prihod", {"rezervacija_id": 7})
    assert rezultat["status"] == "gost_prisel"


async def test_oznaci_prihod_napaka_backenda(client):
    mcp = create_mcp(client)
    with pytest.raises(Exception, match="404: Rezervacija ne obstaja"):
        await call(mcp, "oznaci_prihod", {"rezervacija_id": 99})


async def test_oznaci_prihod_slab_id(client):
    mcp = create_mcp(client)
    with pytest.raises(Exception, match="rezervacija_id"):
        await call(mcp, "oznaci_prihod", {"rezervacija_id": 0})


async def test_vir_podatkovni_model(client):
    mcp = create_mcp(client)
    vsebina = list(await mcp.read_resource("glass://podatkovni-model"))
    assert "Podatkovni model" in vsebina[0].content


async def test_prijava_brez_poverilnic(monkeypatch):
    monkeypatch.delenv("AGENT_EMAIL", raising=False)
    monkeypatch.delenv("AGENT_GESLO", raising=False)
    with pytest.raises(BackendError, match="AGENT_EMAIL"):
        await BackendClient(base_url="http://backend").request("GET", "/api/rezervacije/dan")


async def test_napacno_geslo(flask_app):
    odjemalec = BackendClient(
        base_url="http://backend",
        email="agent@test.si",
        geslo="napacno",
        transport=httpx.ASGITransport(app=WSGIMiddleware(flask_app)),
    )
    with pytest.raises(BackendError, match="Prijava računa agenta"):
        await odjemalec.request("GET", "/api/rezervacije/dan")


async def test_ponovna_prijava_ko_zeton_poteka(client, flask_app):
    client._token = "star-zeton"
    rezultat = await client.request("GET", "/api/rezervacije/dan", params={"datum": "2026-12-08"})
    assert rezultat[0]["id"] == 7
    assert client._token == "jwt-agent"
