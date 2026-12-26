---
name: pregled-skladnosti
description: Preglej spremembe enega združenega pull requesta in jih primerjaj s specifikacijami, uporabniškimi zgodbami in ADR-ji. Uporabi, ko uporabnik prosi za pregled skladnosti PR, npr. "preglej skladnost PR #7".
---

# Pregled skladnosti PR

Pregled je samo branje. Kode ne popravljaj, ne commitaj in ne odpiraj issue, razen če uporabnik to izrecno zahteva. Pred začetkom preberi `AGENTS.md`.

## Spremembe iz PR

Uporabnik poda številko PR. Če je ne, ga vprašaj.

Z `gh`:

```
gh pr view 7 --json number,title,body,mergeCommit,baseRefName,files
gh pr diff 7
```

Brez `gh` najdi merge commit v `main` in vzemi razliko do prvega starša:

```
git log --merges --oneline main | grep "#7"
git diff <merge>^1 <merge> --stat
git diff <merge>^1 <merge>
```

Iz naslova, opisa in imena veje ugotovi, katero zgodbo PR pokriva, npr. US-15.

## Kaj primerjaš

- `docs/specs/<številka>-<ime>/spec.md`, `plan.md` in `tasks.md`, če za zgodbo obstajajo. Zahteve in sprejemni kriteriji so osnova pregleda.
- ustrezno zgodbo v `docs/05-uporabniske-zgodbe.md` in obseg v `docs/02-funkcionalnosti-in-obseg.md`
- `docs/03-podatkovni-model.md`, če se spremenijo modeli ali `init_db.py`
- ADR-je v `docs/adr/`, ki se tičejo spremenjenih datotek. Npr. 0003 in 0006 za JWT in vloge, 0004 za Flask in SQLAlchemy, 0007 za gesla, 0008 za CORS, 0001 in 0005 za frontend.
- konvencije iz `AGENTS.md`, npr. napaka v polju `napaka`, dekorator `samo` in testi ob vsaki spremembi

Za vsako zahtevo in sprejemni kriterij poišči mesto v diffu, ki jo izpolni. Preveri tudi obratno, ali je v diffu kaj, česar specifikacija ne omenja. Npr. nova knjižnica brez ADR ali sprememba sheme brez posodobljenega podatkovnega modela.

Če je zahteva nejasna, si nasprotuje z drugo ali dokumentacije za spremembo ni, ne ugibaj. Tak primer označi z "ni mogoče presoditi" in napiši, kaj manjka.

## Povzetek

Odgovori v slovenščini, kratko, po predlogi `predloga-povzetek.txt`. Za vsako odstopanje napiši:

- mesto v kodi, datoteko in vrstico, npr. `backend/app/narocila.py:312`
- zahtevo ali ADR, npr. "spec 002, zahteva 9" ali "ADR 0003"
- predlagani popravek v enem ali dveh stavkih

Na koncu naštej izpolnjene zahteve, samo s številkami. Če odstopanj ni, to jasno napiši.
