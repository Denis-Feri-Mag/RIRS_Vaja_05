# MCP strežnik za Glass

Strežnik agentu omogoča, da aplikacijo Glass tudi uporablja, ne samo da piše kodo zanjo. Napisan je z uradnim Python SDK, paket `mcp`, razred `FastMCP`. Orodja ne segajo v bazo. Kličejo obstoječi API backenda, tako kot frontend.

## Kako deluje

MCP teče v istem procesu in isti Fly aplikaciji kot Flask backend. Vstopna točka je `mcp_server/asgi.py`:

- Aplikacija je ASGI in jo poganja uvicorn. Pot `/mcp` je MCP strežnik s streamable HTTP.
- Flask backend je z `a2wsgi` priklopljen na `/`. Zato `/health` in `/api/...` delujejo kot prej.
- Pred potjo `/mcp` je preverjanje žetona `Authorization: Bearer`. Brez ali z napačnim žetonom je odgovor 401. Če `MCP_TOKEN` ni nastavljen, je odgovor 503, MCP torej nikoli ni odprt.
- Orodja se v backend prijavijo prek `POST /api/login` z računom agenta. Žeton si zapomnijo, ko poteče ali vrne 401, se prijavijo znova. Do backenda pridejo prek `BACKEND_URL`, na Fly je to `http://127.0.0.1:8080` v istem procesu.

Pred spremembo je bil v Dockerfile gunicorn z dvema delavcema. Zdaj je en proces uvicorn. Flask zahteve tečejo v nitih.

Strežnik je mogoče pognati tudi samostojno, brez Flaska: `python -m mcp_server` je stdio, `python -m mcp_server http` je HTTP na vratih 8000. Takrat `BACKEND_URL` kaže na backend, ki teče drugje.

## Okoljske spremenljivke

| Spremenljivka | Pomen |
| --- | --- |
| `MCP_TOKEN` | Žeton, ki ga mora poslati agent. Dolg naključen niz. |
| `AGENT_EMAIL` | Email računa agenta, vloga natakar. |
| `AGENT_GESLO` | Geslo računa agenta. |
| `BACKEND_URL` | Naslov API. Privzeto `http://127.0.0.1:5000`, v Dockerfile `http://127.0.0.1:8080`. |

Vrednosti niso v repozitoriju. Lokalno so v `backend/.env`, ki je v `.gitignore`, ali v okolju terminala. Primer je v `backend/.env.example`.

## Račun agenta

Agent ima svoj račun z vlogo natakar, da je jasno, kdo je kaj naredil. Ustvari ga administrator v vmesniku pri dodajanju osebja ali s klicem:

```
POST /api/uporabniki
{"ime": "Agent", "priimek": "MCP", "email": "agent@glass.local", "geslo": "...", "vloga": "natakar"}
```

Email in geslo nato nastaviš kot `AGENT_EMAIL` in `AGENT_GESLO`.

## Zagon lokalno

V PowerShell, backend mora imeti `DATABASE_URL` in `JWT_SECRET` v `backend/.env`:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt -r ..\mcp-server\requirements.txt
python init_db.py --seed
$env:PYTHONPATH = "..\mcp-server"
$env:MCP_TOKEN = "lokalni-zeton"
$env:AGENT_EMAIL = "agent@glass.local"
$env:AGENT_GESLO = "geslo-agenta"
uvicorn mcp_server.asgi:build --factory --port 5000
```

Backend je na `http://localhost:5000`, MCP na `http://localhost:5000/mcp`. Račun agenta mora obstajati, ustvari ga administrator. V Grok Build je za to strežnik `glass-lokalno`. Žeton `MCP_TOKEN` nastavi v istem terminalu, kjer zaženeš `grok`.

## Zagon na Fly

Pred prvo namestitvijo nastavi skrivnosti. Žeton si ustvariš na primer z `python -c "import secrets; print(secrets.token_urlsafe(32))"`:

```
fly secrets set MCP_TOKEN=... AGENT_EMAIL=... AGENT_GESLO=... -a rirs-vaja-05
```

Račun agenta mora obstajati v produkcijski bazi. Namestitev gre kot prej prek pipeline ob pushu na main. Preveri:

```
curl https://rirs-vaja-05.fly.dev/health
curl -i -X POST https://rirs-vaja-05.fly.dev/mcp
```

Prvi klic vrne `{"status":"ok"}`, drugi 401, ker ni žetona.

## Orodja

| Orodje | Vrsta | Argumenti | Kaj naredi |
| --- | --- | --- | --- |
| `rezervacije_dneva` | branje | `datum` v obliki LLLL-MM-DD | Rezervacije dneva, ki so potrjene ali je gost že prispel. Pokliče `GET /api/rezervacije/dan`. |
| `proste_mize` | branje | `zacetek` v ISO obliki, `stevilo_oseb` od 1 do 50 | Mize, ki so ob terminu proste in imajo dovolj sedežev. Pokliče `GET /api/rezervacije/mize`, sedeže filtrira orodje. |
| `oznaci_prihod` | pisanje | `rezervacija_id`, celo število od 1 | Rezervaciji nastavi status `gost_prisel`. Pokliče `POST /api/rezervacije/{id}/prihod`. |

Vhod preverita pydantic shema in kratke preverbe v `mcp_server/server.py`. Slab datum, neveljaven čas ali število oseb izven območja vrne napako z razlago, še preden pride do backenda. Napake backenda, npr. 404 ali 400, agent dobi z njihovim besedilom.

## Viri

| Vir | Vsebina |
| --- | --- |
| `glass://podatkovni-model` | Besedilo `docs/03-podatkovni-model.md`, torej tabele, polja in statusi. |

Agent vir prebere, preden ugiba imena polj ali statusov.

## Primer z agentom

Strežnik je v `.mcp.json` in `.grok/config.toml` kot `glass` za Fly in `glass-lokalno` za lokalni zagon. V Grok Build ukaz `/mcps` pokaže, ali je povezan. Primer navodila, ki potrebuje več klicev orodij:

```
Poglej, katere rezervacije so danes. Za gosta pri mizi 3 označi, da je prispel,
potem še enkrat preberi rezervacije dneva in preveri, da ima status gost_prisel.
```

Agent najprej pokliče `rezervacije_dneva` z današnjim datumom in poišče rezervacijo za mizo 3. Nato pokliče `oznaci_prihod` z njenim id, na koncu še enkrat `rezervacije_dneva`.

Drug primer: "Za štiri osebe jutri ob 19:00 poišči prosto mizo." Agent pokliče `proste_mize`.

## Testi

```
cd mcp-server
pip install -r requirements-dev.txt
ruff check .
pytest
```

Testi preverjajo validacijo argumentov, seznam orodij, vir, ponovno prijavo in preverjanje žetona z lažnim backendom. Za pravi backend velja `pytest` v mapi `backend`.
