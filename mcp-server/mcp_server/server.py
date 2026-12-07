from datetime import date, datetime
from pathlib import Path
from typing import Annotated

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import Field

from mcp_server.client import BackendClient

MODEL_FILE = "03-podatkovni-model.md"

INSTRUCTIONS = (
    "Orodja za aplikacijo Glass, restavracijo z rezervacijami in naročili. "
    "Datumi so v obliki LLLL-MM-DD, časi v ISO obliki, npr. 2026-12-08T18:00:00. "
    "Podatkovni model je v viru glass://podatkovni-model."
)


def validate_date(value):
    try:
        return date.fromisoformat(value.strip()).isoformat()
    except (ValueError, AttributeError):
        raise ValueError(f"Datum '{value}' ni veljaven. Uporabi obliko LLLL-MM-DD, npr. 2026-12-08.") from None


def validate_start(value):
    try:
        datetime.fromisoformat(value.strip())
    except (ValueError, AttributeError):
        raise ValueError(
            f"Začetek '{value}' ni veljaven. Uporabi ISO obliko z uro, npr. 2026-12-08T18:00:00."
        ) from None
    return value.strip()


def model_path():
    here = Path(__file__).resolve()
    # v kontejnerju je docs poleg mcp_server, v repozitoriju je dva nivoja više
    for base in (here.parents[1], here.parents[2]):
        candidate = base / "docs" / MODEL_FILE
        if candidate.is_file():
            return candidate
    return None


def create_mcp(client=None):
    client = client or BackendClient()
    mcp = FastMCP(
        "glass",
        instructions=INSTRUCTIONS,
        stateless_http=True,
        json_response=True,
        # Preverjanje Host glave je za strežnike samo na localhostu. Tu je dostop zaščiten z žetonom.
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    )

    @mcp.tool()
    async def rezervacije_dneva(
        datum: Annotated[str, Field(description="Dan v obliki LLLL-MM-DD, npr. 2026-12-08", examples=["2026-12-08"])],
    ) -> list[dict]:
        """Vrne rezervacije za izbran dan, ki so potrjene ali pri katerih je gost že prispel.

        Vsaka rezervacija ima id, uro (UTC), številko mize, ime in priimek gosta, opombo in status.
        Status je potrjena ali gost_prisel. Samo bere, nič ne spremeni.
        """
        return await client.request("GET", "/api/rezervacije/dan", params={"datum": validate_date(datum)})

    @mcp.tool()
    async def proste_mize(
        zacetek: Annotated[
            str,
            Field(description="Začetek v ISO obliki, npr. 2026-12-08T18:00:00. Odprto je od 8. do 23. ure."),
        ],
        stevilo_oseb: Annotated[int, Field(ge=1, le=50, description="Število oseb, 1 do 50")],
    ) -> list[dict]:
        """Vrne mize, ki so ob izbranem terminu proste in imajo dovolj sedežev za podano število oseb.

        Miza je prosta, če na izbrani dan nima potrjene rezervacije ali gosta, ki je že prispel.
        Vsaka miza ima id, stevilka, stevilo_sedezev in prosta. Samo bere, nič ne spremeni.
        """
        mize = await client.request("GET", "/api/rezervacije/mize", params={"zacetek": validate_start(zacetek)})
        return [m for m in mize if m["prosta"] and m["stevilo_sedezev"] >= stevilo_oseb]

    @mcp.tool()
    async def oznaci_prihod(
        rezervacija_id: Annotated[int, Field(ge=1, description="Id rezervacije iz orodja rezervacije_dneva")],
    ) -> dict:
        """Označi, da je gost potrjene rezervacije prispel. Status postane gost_prisel.

        To spremeni podatke. Gost take rezervacije je ne more več odpovedati, miza ostane zasedena do zaključka.
        Če rezervacija ne obstaja ali ni potrjena, vrne napako z razlago.
        """
        return await client.request("POST", f"/api/rezervacije/{rezervacija_id}/prihod")

    @mcp.resource(
        "glass://podatkovni-model",
        name="podatkovni-model",
        description="Opis tabel, polj in statusov v bazi Glass, iz docs/03-podatkovni-model.md",
        mime_type="text/markdown",
    )
    def podatkovni_model() -> str:
        path = model_path()
        if path is None:
            raise FileNotFoundError(f"Datoteka docs/{MODEL_FILE} ni na voljo.")
        return path.read_text(encoding="utf-8")

    return mcp
