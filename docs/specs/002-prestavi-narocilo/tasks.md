# Naloge: 002 Prestavi naročilo

Vir sta `spec.md` in `plan.md`. Naloge so v izvedbenem vrstnem redu. Shema, `init_db.py`, `models.py`, `kuhinja.py`, `auth.py`, registracija blueprinta in dokumenti `docs/03`, `docs/05` ter `docs/07` ostanejo nespremenjeni.

N2 in N3 sledita N1, ker testa kličeta novo pot. N4 lahko teče vzporedno z N1–N3, ker `fetch` nadomestiš z `vi.stubGlobal`. N5 je zadnja.

## N1. Pot za prestavitev

**Datoteke:** `backend/app/narocila.py`, `backend/tests/test_narocila.py`

**Naredi:**

- V blueprint `narocila`, poleg `zakljucek`, dodaj `POST /<int:narocilo_id>/prestavitev` z `@samo("natakar")`.
- Telo je `{"miza_id": N}`. `miza_id` preberi s `preberi_stevilo`.
- Uspeh je ena transakcija: prejšnja miza dobi `prosta`, ciljna `zasedena`, `narocilo.miza_id` postane cilj, nato `commit`. Odgovor je 200 in `narocilo_json` z novim `miza_id`. `status` ostane `odprto`. `rezervacija_id`, `natakar_id` in `odprto_ob` ostanejo. Postavke in `jed.zaloga` se ne pišejo.
- Če `commit` pade na `uq_narocilo_odprto_miza`, naredi `rollback` in vrni 409, `napaka` = »Na mizi je že odprto naročilo.«
- Drugo mizo v testu vstavi pomožna funkcija v `app` kontekstu, po vzoru `_dodaj_mizo` v `test_rezervacije.py`.
- Dodaj `test_prestavitev_odprtega_narocila`: natakar dobi 200 in nov `miza_id`. `GET /api/narocila/mize` pokaže cilj kot `zasedena` z istim `narocilo_id`, prejšnjo mizo kot `prosta` brez `narocilo_id`. Juha in voda obdržita `id`, `jed_id`, `kolicina`, `cena`, `hod` in `status`. Hod juhe ostane 1, hod vode prazen. Juha, ki je pred prenosom `pripravljena`, tako tudi ostane. Zaloga obeh jedi ostane. `GET /api/kuhinja` z žetonom kuharja vrne isto naročilo in isto jed z novo `stevilka_mize`. Stare številke v pregledu ni. Administrator dobi 200.

**Končano, ko:** veljajo sprejemni kriteriji 1, 2, 8 in 9 ter dovoljenje administratorja iz kriterija 7.

## N2. Zavrnitve

**Datoteke:** `backend/app/narocila.py`, `backend/tests/test_narocila.py`

**Odvisnost:** N1

**Naredi:**

- Preverjanje gre pred vsakim zapisom, v tem vrstnem redu:
  - prazno telo, manjkajoč `miza_id`, niz, bool, nič ali negativno število: 400, »Vnesite mizo.«
  - naročila ni: 404, »Naročilo ne obstaja.«
  - status ni `odprto`: 400, »Naročilo ni odprto.«
  - ciljne mize ni: 404, »Miza ne obstaja.«
  - cilj je ista miza: 400, »Naročilo je že na tej mizi.« To je pred preverjanjem statusa.
  - status cilja ni `prosta`: 409, »Miza ni prosta.« To zajame `zasedena` in `rezervirana`.
  - na cilju je naročilo s statusom `odprto`: 409, »Na mizi je že odprto naročilo.«
- Gost in kuhar: 403, »Nimate dovoljenja.« Brez žetona: 401.
- Dodaj `test_prestavitev_zavrne`: pokrij vse zgornje odgovore. Za cilj, ki je v bazi `prosta` in ima odprto naročilo, pričakuj 409. Po vsaki zavrnitvi ostaneta `miza_id` naročila in statusa miz enaka.

**Končano, ko:** veljajo sprejemni kriteriji 3, 4, 5 in 6 ter zavrnitve gosta, kuharja in klica brez žetona iz kriterija 7.

## N3. Rezervacija ostane

**Datoteke:** `backend/tests/test_narocila.py`

**Odvisnost:** N1

**Naredi:**

- Poti ne spreminjaj. `rezervacija_id` in vrstica rezervacije se ob prestavitvi že ne pišeta.
- Dodaj `test_prestavitev_ohrani_rezervacijo`: gost ustvari potrjeno rezervacijo na izvorni mizi, natakar odpre naročilo z njenim `rezervacija_id` in ga prestavi. Naročilo obdrži `rezervacija_id`. Rezervacija obdrži `miza_id` in status. Čas začetka naj bo v delovnem času, kot `TERMIN` v `test_rezervacije.py`.

**Končano, ko:** velja sprejemni kriterij 10.

## N4. Gumb na strani natakarja

**Datoteke:** `frontend/src/Natakar.jsx`, `frontend/src/Natakar.test.jsx`

**Naredi:**

- V bloku odprtega naročila, pred gumbom Zaključi račun, dodaj gumb »Prestavi na prosto mizo« z razredom `rezerviraj`. Viden je, ko ima izbrana miza `narocilo_id`. Pri mizi `prosta` ostane Zasedi mizo. Pri zasedeni mizi brez naročila ostane Odpri naročilo.
- Klik odpre pogovor z razredoma `zavesa` in `pogovor`, `role="dialog"` in naslovom »Prestavi naročilo«. V njem so mize s statusom `prosta` in brez `narocilo_id`. Natakar eno izbere in potrdi z Da. Da je onemogočen, dokler miza ni izbrana, in med klicem. Ne zapre pogovor brez klica. Ko proste mize ni, je besedilo »Ni proste mize.« in gumba Da ni.
- Potrditev kliče `POST /api/narocila/{id}/prestavitev` s telesom `{"miza_id": izbrana}` prek `api`. Ob napaki se pogovor zapre, besedilo gre v `narociloNapaka`, izbrana miza ostane ista.
- Ob uspehu se pogovor zapre, seznam pride znova iz `GET /api/narocila/mize`, izbrana postane ciljna miza. `postavke` se ne brišejo, zato iste vrstice ostanejo na zaslonu.
- V `Natakar.test.jsx` pokrij gumb pri mizi z naročilom, klik z izbiro proste mize in Da, skrit gumb pri mizi `prosta` in pri zasedeni mizi brez naročila ter izpis napake. Obstoječa testa za prihod ostaneta. `fetch` po URL razloči mize, postavke in pot prestavitve. V `afterEach` pokliči `vi.unstubAllGlobals`.

**Končano, ko:** velja sprejemni kriterij 11 in test v kriteriju 12 za ta vmesnik.

## N5. Preverjanje

**Odvisnost:** N1–N4

**Naredi:**

- V `backend` poženi `ruff check .` in `pytest` z `TEST_DATABASE_URL` na bazo `glass_test`.
- V `frontend` poženi `npm run lint` in `npm test`.
- V brskalniku, ko tečeta API in Vite: natakar odpre naročilo, doda jed, prestavi na prosto mizo in vidi iste postavke na novi mizi, stara miza pa je prosta. Kuhinja pokaže novo številko. Prestava na zasedeno mizo izpiše napako, naročilo ostane na stari mizi. Pri mizi brez naročila gumba ni.

**Končano, ko:** ukazi in brskalnik pokrijejo sprejemne kriterije 1–12.
