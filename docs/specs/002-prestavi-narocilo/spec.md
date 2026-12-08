# 002 Prestavi naročilo

## Zgodba

Kot natakar želim odprto naročilo prestaviti na drugo prosto mizo, da gostje lahko sedejo drugam, kuhinja pa še vedno pripravlja iste jedi.

To je zgodba US-15 iz `docs/05-uporabniske-zgodbe.md`, funkcionalnost 15 v `docs/02-funkcionalnosti-in-obseg.md`. V kodi je še ni. Naročilo ima polje `miza_id`, ki se po odprtju nikoli ne spremeni. Natakar naročilo zdaj lahko samo zaključi, kar sprosti mizo. Kuhinjski pregled `GET /api/kuhinja` številko mize bere prek `narocilo.miza_id`, zato po spremembi tega polja kuhinja sama pokaže novo mizo. Postavke imajo `hod` in `status` na svoji vrstici, zato se pri prestavitvi ne dotaknejo.

Pri rezervaciji se status mize `rezervirana` v kodi ne nastavlja, miza je ali `prosta` ali `zasedena`. Natakar mizo zasede z `POST /api/narocila/mize/{id}/zasedi`, ki preveri samo status mize. Prestavitev naredimo enako.

## Zahteve

1. Natakar lahko odprto naročilo prestavi na drugo mizo.
2. Ciljna miza mora obstajati, biti različna od trenutne mize naročila, imeti status `prosta` in ne sme imeti odprtega naročila.
3. Prestavi se lahko samo naročilo s statusom `odprto`. Zaključeno naročilo se ne prestavi.
4. Pot je dovoljena natakarju in administratorju, ker dekorator `samo` iz `app.auth` administratorju dovoli tudi poti natakarja. Gost, kuhar in neregistriran uporabnik je ne morejo uporabiti.
5. Postavke naročila ostanejo iste. Ne spremenijo se `jed_id`, `kolicina`, `cena`, `hod` in `status`. Tekoči hod se ne začne znova. Zaloga jedi se ne spremeni.
6. Po prestavitvi je `narocilo.miza_id` nova miza. Nova miza ima status `zasedena`, prejšnja miza ima status `prosta`.
7. Kuhinjski pregled pokaže isto naročilo in iste jedi pri novi številki mize. Pri stari številki naročila ni.
8. Povezava z rezervacijo ostane, kot je. Polje `narocilo.rezervacija_id` se ne spremeni in rezervacija ostane z istim `miza_id` in statusom. Odločitev je taka, ker je naročilo še vedno obisk istega gosta, povezava pa je enolična in bi se z brisanjem izgubil podatek. Natakar rezervacijo zaključi posebej z obstoječim `zakljucek`, kot do zdaj.
9. Pri napaki se nič ne shrani. Naročilo, postavke in statusa miz ostanejo, kot so bili.
10. Natakar na svoji strani pri izbrani mizi z odprtim naročilom vidi gumb za prestavitev. Ko izbere prosto mizo in potrdi, se seznam miz osveži, izbrana je nova miza z istimi postavkami, stara miza pa je prosta.

Nova shema ali sprememba `init_db.py` ni potrebna, saj `miza_id` v naročilu že obstaja.

## Sprejemni kriteriji

1. `POST /api/narocila/{id}/prestavitev` s telesom `{"miza_id": N}` in žetonom natakarja vrne 200 in JSON naročila z novim `miza_id`, če je naročilo `odprto`, miza N `prosta` in brez odprtega naročila.
2. Po klicu je miza N `zasedena` in prejšnja miza `prosta`. To se vidi v `GET /api/narocila/mize`.
3. Klic brez `miza_id` ali z neveljavno vrednostjo vrne 400. Neobstoječa ciljna miza vrne 404. Neobstoječe naročilo vrne 404.
4. Klic z mizo, na kateri naročilo že je, vrne 400. Stanje se ne spremeni.
5. Klic z mizo, ki ni `prosta`, ali ima odprto naročilo, vrne 409. Naročilo ostane na stari mizi.
6. Klic pri naročilu, ki ni `odprto`, vrne 400.
7. Klic z žetonom gosta ali kuharja vrne 403. Brez žetona vrne 401. Z žetonom administratorja vrne 200.
8. Postavke naročila imajo po prestavitvi iste `jed_id`, `kolicina`, `cena`, `hod` in `status`. Zaloga jedi je enaka.
9. `GET /api/kuhinja` po prestavitvi vrne isto naročilo in iste jedi z novim `stevilka_mize`.
10. `narocilo.rezervacija_id` in rezervacija sta po prestavitvi nespremenjena.
11. Na strani natakarja je pri mizi z odprtim naročilom gumb za prestavitev. Pri mizi brez naročila in pri zaključenem naročilu gumba ni. Po uspešni prestavitvi je izbrana nova miza in njene postavke so iste. Napaka s strežnika se izpiše.
12. Za novo pot in vmesnik obstajajo testi v `backend/tests` in na frontendu, po konvencijah v `AGENTS.md`.
