# Glass

[![CI/CD](https://github.com/Denis-Feri-Mag/RIRS_Vaja_05/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/Denis-Feri-Mag/RIRS_Vaja_05/actions/workflows/ci-cd.yml)

Spletna aplikacija za vodenje enega lokala: restavracije, kavarne ali hotelske restavracije. Pokrije pot od rezervacije mize do postrežene jedi, zaloge in zaključenega računa.

Aplikacija je na [https://rirs-vaja-05.vercel.app](https://rirs-vaja-05.vercel.app). Backend teče na [Fly.io](https://rirs-vaja-05.fly.dev), baza pa na Neon.

Lastnik lokala jo uporablja kot administrator. Gost rezervira mizo, natakar vodi naročilo, kuhar pripravlja jedi.

## MVP

Prva delujoča različica pokriva funkcionalnosti 1–7 iz dokumentacije.

1. **Rezervacija mize z opombo.** Gost izbere datum, uro, število oseb, prosto mizo in lahko doda opombo.
2. **Pregled rezervacij.** Natakar vidi rezervacije izbranega dne: uro, mizo, gosta in opombo.
3. **Naročilo na mizi.** Natakar zasede mizo, odpre naročilo in doda jedi ter pijačo. Doda lahko samo tisto, kar je še na zalogi. Naročilo lahko odpre tudi brez rezervacije.
4. **Kuhinjski pregled.** Kuhar vidi jedi odprtih naročil po mizah. Zaslon se sam osveži.
5. **Status jedi.** Kuhar označi jed kot pripravljeno. Natakar jo označi kot postreženo. Pijačo postreže sam.
6. **Zaključek naročila.** Natakar zaključi račun. Aplikacija izračuna znesek, zapiše transakcijo, zmanjša zalogo in sprosti mizo.
7. **Skladišče.** Zaloga kuhinje in bara. Kuhar vidi kuhinjo. Natakar vidi, kaj je še na voljo. Razprodane postavke ni mogoče dodati.

### Potek

Gost rezervira → natakar vidi dan → zasede mizo in odpre naročilo → doda postavke → kuhar pripravi → natakar postreže → zaključi račun.

### Vloge

| Vloga | Kaj sme |
| --- | --- |
| Gost | Registracija, prijava, rezervacija, moje rezervacije, odpoved |
| Natakar | Rezervacije dneva, mize, naročilo, postrežba, zaključek računa |
| Kuhar | Odprte jedi, oznaka pripravljena, zaloga kuhinje |
| Administrator | Osebje, računi, pregled natakarja in kuhinje |

Administrator doda račune natakarja in kuharja. Gost se registrira sam.

## Tehnologije

- Frontend: React, Vite
- Backend: Python, Flask, Flask-SQLAlchemy, Flask-CORS
- Podatkovna baza: PostgreSQL, gonilnik psycopg
- Avtentikacija: JWT (Flask-JWT-Extended), gesla zgoščena z Werkzeug

## CI/CD

Pipeline se sproži ob pull requestu na main in ob potisnitvi na main. Ima štiri faze.

Lint preveri frontend z ESLint in backend z Ruff. Ob napaki se faza ustavi.

Build zgradi frontend in backend, uporabi predpomnilnik odvisnosti in shrani artefakta frontend-dist in backend-build.

Test požene pytest z bazo PostgreSQL in Vitest. Poročilo o pokritosti shrani kot artefakt coverage-report. Če kakšen test pade, pade tudi pipeline.

Deploy teče samo ob potisnitvi na main, ko lint, build in test uspejo. Vzame shranjene artefakte in jih ne gradi znova. Frontend gre na Vercel, backend na Fly. Skrivnosti so v okolju production.

Ob pull requestu na main tečejo še dodatna preverjanja.

E2E požene 5 testov s Playwright v mapi `e2e/`. V CI se postavi PostgreSQL, `e2e/seed.py` pripravi bazo z natakarjem in kuharjem, Playwright pa zažene backend in zgrajen frontend. Če test pade, pade tudi job, posnetek padlega testa se naloži kot artefakt e2e-posnetki in na PR pride komentar s povezavo. Lokalno: pripravi bazo s `python e2e/seed.py`, potem v `e2e` poženi `npm ci`, `npx playwright install chromium` in `npx playwright test`. `DATABASE_URL` in `JWT_SECRET` morata biti nastavljena.

MegaLinter pregleda samo spremenjene datoteke. Nastavitve so v `.mega-linter.yml`. Za backend tečeta Ruff in Pylint s pravili v `.github/linters`, za frontend ESLint z `frontend/eslint.config.js`. Podvojeno kodo išče jscpd, prag je v `.jscpd.json`. Semgrep ima varnostna pravila za Python, Flask, JavaScript in React ter naša pravila v `.semgrep/bliznjice.yml`, ki najdejo prazen catch, `except: pass`, `NotImplementedError` in izločene teste. Trivy išče znane ranljivosti v odvisnostih frontenda in backenda. Rezultat MegaLinter doda kot komentar na PR.

Pregled konfiguracije agenta je v `.github/workflows/agent-scan.yml`. Teče samo, če se spremeni kakšen `SKILL.md`, `.grok/`, `.mcp.json` ali `AGENTS.md`. Snyk Agent Scan pregleda `.mcp.json` in `.grok/skills`, strežnikov MCP pa ne zažene. Rezultat pride kot komentar na PR. Za to mora biti v repozitoriju GitHub Secret `SNYK_TOKEN`.

Skladnost s specifikacijami in ADR-ji preverja skill `.grok/skills/pregled-skladnosti`. V Grok Build napišeš npr. "preglej skladnost PR #7".

## Struktura

```
RIRS/
├── README.md
├── docs/                 dokumentacija in ADR
├── e2e/                  E2E testi s Playwright
├── backend/              Flask REST API
│   ├── app/
│   ├── init_db.py
│   └── requirements.txt
└── frontend/             React (Vite)
    └── src/
```

## Dokumentacija

- [Zasnova rešitve](docs/01-zasnova-resitve.md)
- [Funkcionalnosti in obseg](docs/02-funkcionalnosti-in-obseg.md)
- [Podatkovni model](docs/03-podatkovni-model.md)
- [Arhitektura in tehnološki sklad](docs/04-arhitektura-in-tehnoloski-sklad.md)
- [Uporabniške zgodbe](docs/05-uporabniske-zgodbe.md)
- [Wireframi](docs/06-wireframes.md)

### Arhitekturne odločitve

- [0001 — React ločen od Flask API-ja](docs/adr/0001-react-loceno-od-flask-api.md)
- [0002 — PostgreSQL za povezane podatke](docs/adr/0002-postgresql-za-povezane-podatke.md)
- [0003 — JWT za štiri vloge](docs/adr/0003-jwt-za-stiri-vloge.md)
- [0004 — Flask in SQLAlchemy za API](docs/adr/0004-flask-in-sqlalchemy-za-api.md)
- [0005 — Vite za React vmesnik](docs/adr/0005-vite-za-react-vmesnik.md)
- [0006 — Flask-JWT-Extended](docs/adr/0006-flask-jwt-extended.md)
- [0007 — Werkzeug za gesla](docs/adr/0007-werkzeug-za-gesla.md)
- [0008 — Flask-CORS](docs/adr/0008-flask-cors.md)
- [0009 — psycopg za PostgreSQL](docs/adr/0009-psycopg-za-postgresql.md)
- [0010 — python-dotenv](docs/adr/0010-python-dotenv.md)

## Lokalni zagon

Backend in frontend tečeta ločeno. Potrebna sta lokalni PostgreSQL (baza `glass`) in Node.js.

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
flask run
```

API je na `http://localhost:5000`. V `.env` sta `DATABASE_URL` in `JWT_SECRET`.

Začetni podatki, vključno z administratorjem:

```powershell
python init_db.py
```

Administrator: `admin@gmail.com` / `admin`. Gost se registrira sam. Natakarja in kuharja doda administrator.

### Frontend

```powershell
cd frontend
npm install
npm start
```

Vmesnik je na `http://localhost:5173`.

## Agentno programiranje

Za delo z agentom uporabljamo Grok Build, ukaz `grok`.

Namestitev na macOS in Linux:

```
curl -fsSL https://x.ai/cli/install.sh | bash
```

Na Windows v PowerShell:

```
irm https://x.ai/cli/install.ps1 | iex
```

Zagon v korenu tega repozitorija:

```
cd mapa-projekta
grok
```

Ob prvem zagonu se prijaviš v brskalniku. Projektni hooki in MCP strežniki se izvedejo šele, ko jim zaupaš. V seji vpiši `/hooks-trust` ali poženi `grok --trust`.

Za GitHub MCP nastavi žeton v okolju, ne v datoteko. Na Linux in macOS:

```
export GITHUB_TOKEN=tvoj-zeton
```

Na Windows v PowerShell: `$env:GITHUB_TOKEN="tvoj-zeton"`. Žeton mora imeti dostop do tega repozitorija. V TUI stanje preveriš z `/mcps`. Če žetona nočeš nastavljati, lahko v `.grok/config.toml` pri strežniku github odstraniš vrstico `headers` in se prijaviš z OAuth v `/mcps`.

Pregled datotek za agenta:

- `AGENTS.md` navodila, ukazi, konvencije in omejitve
- `.grok/skills/` ponovljivi postopki, trenutno nova API točka in testi
- `.grok/hooks/` varnostni hook pred orodjem in formatiranje po urejanju
- `.grok/config.toml` dovoljenja in MCP
- `.mcp.json` ista MCP nastavitev v splošni obliki
- `docs/specs/` specifikacije novih zgodb
