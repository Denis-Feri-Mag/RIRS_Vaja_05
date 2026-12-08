# Tehnični načrt: 002 Prestavi naročilo

## Izhodišče

Zgodba US-15 iz `docs/specs/002-prestavi-narocilo/spec.md` doda natakarju prenos odprtega naročila na drugo prosto mizo. `Narocilo.miza_id` že obstaja in se po `POST /api/narocila` ne menja. Zaključek nastavi naročilo na `zakljuceno` in mizo na `prosta`. `GET /api/kuhinja` številko mize bere z joinom prek `narocilo.miza_id`. `hod` in `status` sta na postavki. `GET /api/narocila/mize` pripne `narocilo_id` samo naročilom s statusom `odprto`. Indeks `uq_narocilo_odprto_miza` drži eno odprto naročilo na mizo.

Na strani natakarja je pri izbrani mizi z naročilom gumb Zaključi račun. Gumba za prestavitev ni. Žični model `docs/wireframes/WF-02-natakar.png` ima gumb »Prestavi na prosto mizo« med dodajanjem jedi in zaključkom računa.

Status `rezervirana` se v kodi ne nastavlja. Cilj je dovoljen, ko je `prosta` in brez odprtega naročila, v istem duhu kot `POST /api/narocila/mize/{id}/zasedi`.

## Obseg

Spremenijo se samo:

- `backend/app/narocila.py`
- `backend/tests/test_narocila.py`
- `frontend/src/Natakar.jsx`
- `frontend/src/Natakar.test.jsx`

Shema, `init_db.py`, `models.py`, `kuhinja.py`, `auth.py` in registracija blueprinta ostanejo. Kuhinja novo številko pokaže sama, ker join že bere `narocilo.miza_id`. Dokumenti `docs/03`, `docs/05` in `docs/07` ostanejo. Administrator gre skozi obstoječi dekorator `samo`.

## API

Vse v blueprintu `narocila`, predloga iz `.grok/skills/nova-api-tocka`. Novo pot postavi poleg `zakljucek`.

### `POST /api/narocila/<id>/prestavitev`

- `@samo("natakar")`. Telo je `{"miza_id": N}`. Uspeh je 200 in `narocilo_json`. V njem je novi `miza_id`. `status` ostane `odprto`. `rezervacija_id`, `natakar_id` in `odprto_ob` ostanejo.
- Gost in kuhar: 403, `napaka` = »Nimate dovoljenja.« Brez žetona: 401, kot ga vrne `verify_jwt_in_request`. Administrator: 200.

Preverjanje gre po tem vrstnem redu in se pred napako nič ne zapiše:

1. `preberi_stevilo` na `miza_id`. Prazno telo, manjkajoče polje, niz, bool, nič ali negativno število: 400, `napaka` = »Vnesite mizo.«
2. Naročila ni: 404, »Naročilo ne obstaja.«
3. Status ni `odprto`: 400, »Naročilo ni odprto.«
4. Ciljne mize ni: 404, »Miza ne obstaja.«
5. Cilj je ista miza kot `narocilo.miza_id`: 400, »Naročilo je že na tej mizi.« To je pred preverjanjem statusa, ker je trenutna miza `zasedena`.
6. Status cilja ni `prosta`: 409, »Miza ni prosta.« To zajame `zasedena` in `rezervirana`.
7. Na cilju je naročilo s statusom `odprto`: 409, »Na mizi je že odprto naročilo.«

Uspeh je ena transakcija. Prejšnja miza dobi `prosta`, ciljna `zasedena`, `narocilo.miza_id` postane cilj, nato `commit`. Postavke, `jed_id`, `kolicina`, `cena`, `hod`, `status` postavk in `jed.zaloga` ostanejo. Vrstica rezervacije ostane, skupaj z njenim `miza_id` in statusom.

Če `commit` pade na `uq_narocilo_odprto_miza`, sledi `rollback` in 409 z »Na mizi je že odprto naročilo.« Delnega zapisa ni.

`GET /api/kuhinja` in `GET /api/narocila/mize` se ne spreminjata. Po prenosu mize vrnejo novo številko in `narocilo_id` na cilju, na prejšnji mizi pa `narocilo_id` izgine.

## Vmesnik

### Natakar

V bloku odprtega naročila, pred gumbom Zaključi račun, dodaj gumb »Prestavi na prosto mizo« z razredom `rezerviraj`. Viden je, ko ima izbrana miza `narocilo_id`. Pri mizi `prosta` ostane Zasedi mizo. Pri zasedeni mizi brez naročila ostane Odpri naročilo. Zaključeno naročilo na seznamu miz nima `narocilo_id`, zato gumba tam ni.

Klik odpre pogovor z obstoječima razredoma `zavesa` in `pogovor`, `role="dialog"` in naslovom »Prestavi naročilo«. V njem so mize s statusom `prosta` in brez `narocilo_id`. Natakar eno izbere in potrdi z Da. Da je onemogočen, dokler miza ni izbrana, in med klicem. Ne zapre pogovor brez klica. Ko proste mize ni, je besedilo »Ni proste mize.« in gumba Da ni.

Potrditev kliče `POST /api/narocila/{id}/prestavitev` s telesom `{"miza_id": izbrana}` prek `api`. Ob napaki se pogovor zapre, besedilo gre v obstoječe polje `narociloNapaka`, izbrana miza pa ostane ista.

Ob uspehu se pogovor zapre. Seznam miz pride znova iz `GET /api/narocila/mize`, izbrana postane ciljna miza. `postavke` se ne brišejo. `narocilo_id` ostane isti, zato učinek, ki nalaga postavke, ne ponastavi seznama in iste vrstice ostanejo na zaslonu.

## Testi

Po `.grok/skills/pisanje-testov`. Imena brez šumnikov.

Backend, v `test_narocila.py`. Fikstura `podatki` da samo mizo 1, zato druga miza pride iz pomožne funkcije v `app` kontekstu, po vzoru `_dodaj_mizo` v `test_rezervacije.py`. Uporabi `client`, `podatki`, `token`, `glava` in `_zasedi_in_odpri`.

- `test_prestavitev_odprtega_narocila`: natakar prestavi odprto naročilo na prosto mizo in dobi 200 z novim `miza_id`. `GET /api/narocila/mize` pokaže cilj kot `zasedena` z istim `narocilo_id`, prejšnjo mizo kot `prosta` brez `narocilo_id`. Juha in voda obdržita `id`, `jed_id`, `kolicina`, `cena`, `hod` in `status`. Hod juhe ostane 1, hod vode prazen. Juha, ki je pred prenosom `pripravljena`, tako tudi ostane. Zaloga obeh jedi ostane. `GET /api/kuhinja` z žetonom kuharja vrne isto naročilo in isto jed z novo `stevilka_mize`. Stare številke v pregledu ni. Administrator na isti poti dobi 200.
- `test_prestavitev_zavrne`: brez `miza_id` in z neveljavno vrednostjo 400. Neobstoječe naročilo in neobstoječa miza 404. Ista miza 400, statusa miz ostaneta. Samo zasedena ciljna miza 409. Cilj z lastnim odprtim naročilom 409. Cilj, ki je v bazi `prosta` in ima odprto naročilo, 409. Zaključeno naročilo 400. Gost in kuhar 403. Brez žetona 401. Po vsaki zavrnitvi ostaneta `miza_id` naročila in statusa miz enaka.
- `test_prestavitev_ohrani_rezervacijo`: gost ustvari potrjeno rezervacijo na izvorni mizi, natakar odpre naročilo z njenim `rezervacija_id` in ga prestavi. Naročilo obdrži `rezervacija_id`. Rezervacija obdrži `miza_id` in status. Čas začetka naj bo v delovnem času, kot `TERMIN` v `test_rezervacije.py`.

Frontend, v obstoječi `Natakar.test.jsx`. Vitest in Testing Library, `fetch` z `vi.stubGlobal`, v `afterEach` `vi.unstubAllGlobals`. Obstoječa testa za prihod ostaneta. Mock naj po URL razloči mize, postavke in pot prestavitve.

- Pri mizi z `narocilo_id` je gumb Prestavi na prosto mizo. Klik, izbira proste mize v pogovoru in Da pošljejo `POST /api/narocila/{id}/prestavitev` s `miza_id`. Po odgovoru naslov kaže novo mizo, ista postavka pa je še na zaslonu.
- Pri mizi `prosta` in pri zasedeni mizi brez `narocilo_id` gumba ni.
- Odgovor z napako izpiše besedilo v `.napaka`. Izbrana ostane stara miza.

## Preverjanje ob implementaciji

V `backend`: `ruff check .` in `pytest` (baza `glass_test`, `TEST_DATABASE_URL`).

V `frontend`: `npm run lint` in `npm test`.

V brskalniku, ko tečeta API in Vite: natakar odpre naročilo, doda jed, prestavi na prosto mizo in vidi iste postavke na novi mizi, stara miza pa je prosta. Kuhinja pokaže novo številko. Prestava na zasedeno mizo izpiše napako, naročilo ostane na stari mizi. Pri mizi brez naročila gumba ni.
