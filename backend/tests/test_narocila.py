from app import db
from app.models import Jed, Miza, Narocilo, Rezervacija, Transakcija
from tests.conftest import glava, token

TERMIN = "2026-12-01T10:00:00"


def _zasedi_in_odpri(client, miza_id, zeton):
    zasedba = client.post(f"/api/narocila/mize/{miza_id}/zasedi", headers=glava(zeton))
    assert zasedba.status_code == 200
    odprto = client.post("/api/narocila", headers=glava(zeton), json={"miza_id": miza_id})
    assert odprto.status_code == 201, odprto.get_json()
    return odprto.get_json()


def _dodaj_mizo(app, stevilka):
    with app.app_context():
        miza = Miza(stevilka=stevilka, stevilo_sedezev=4, status="prosta")
        db.session.add(miza)
        db.session.commit()
        return miza.id


def _mize(client, zeton):
    odgovor = client.get("/api/narocila/mize", headers=glava(zeton))
    assert odgovor.status_code == 200
    return {miza["id"]: miza for miza in odgovor.get_json()}


def _postavke(client, zeton, narocilo_id):
    odgovor = client.get(f"/api/narocila/{narocilo_id}/postavke", headers=glava(zeton))
    assert odgovor.status_code == 200
    return odgovor.get_json()


def test_odpri_narocilo_in_pravilo_enega_odprtega(client, podatki):
    zeton = token(client, "natakar@test.com")
    miza_id = podatki["miza_id"]

    prosta = client.post("/api/narocila", headers=glava(zeton), json={"miza_id": miza_id})
    assert prosta.status_code == 400

    prvo = _zasedi_in_odpri(client, miza_id, zeton)
    assert prvo["status"] == "odprto"
    assert prvo["rezervacija_id"] is None

    drugo = client.post("/api/narocila", headers=glava(zeton), json={"miza_id": miza_id})
    assert drugo.status_code == 409


def test_dodaj_postavko(client, podatki):
    zeton = token(client, "natakar@test.com")
    narocilo = _zasedi_in_odpri(client, podatki["miza_id"], zeton)
    odgovor = client.post(
        f"/api/narocila/{narocilo['id']}/postavke",
        headers=glava(zeton),
        json={"jed_id": podatki["juha_id"], "kolicina": 2},
    )
    assert odgovor.status_code == 201
    telo = odgovor.get_json()
    assert telo["status"] == "caka"
    assert telo["cena"].startswith("8.5")
    assert telo["kolicina"] == 2


def test_kuhinja_vidi_samo_kuhinjske_jedi(client, podatki):
    natakar = token(client, "natakar@test.com")
    kuhar = token(client, "kuhar@test.com")
    narocilo = _zasedi_in_odpri(client, podatki["miza_id"], natakar)
    assert (
        client.post(
            f"/api/narocila/{narocilo['id']}/postavke",
            headers=glava(natakar),
            json={"jed_id": podatki["juha_id"], "kolicina": 1},
        ).status_code
        == 201
    )
    assert (
        client.post(
            f"/api/narocila/{narocilo['id']}/postavke",
            headers=glava(natakar),
            json={"jed_id": podatki["voda_id"], "kolicina": 1},
        ).status_code
        == 201
    )

    pregled = client.get("/api/kuhinja", headers=glava(kuhar))
    assert pregled.status_code == 200
    jedi = [jed["naziv"] for skupina in pregled.get_json() for jed in skupina["jedi"]]
    assert "Gobova juha" in jedi
    assert "Mineralna voda" not in jedi


def test_tok_statusov(client, podatki):
    natakar = token(client, "natakar@test.com")
    kuhar = token(client, "kuhar@test.com")
    narocilo = _zasedi_in_odpri(client, podatki["miza_id"], natakar)
    juha = client.post(
        f"/api/narocila/{narocilo['id']}/postavke",
        headers=glava(natakar),
        json={"jed_id": podatki["juha_id"], "kolicina": 1},
    ).get_json()
    voda = client.post(
        f"/api/narocila/{narocilo['id']}/postavke",
        headers=glava(natakar),
        json={"jed_id": podatki["voda_id"], "kolicina": 1},
    ).get_json()

    def patch(zeton, postavka_id, status):
        return client.patch(
            f"/api/narocila/{narocilo['id']}/postavke/{postavka_id}",
            headers=glava(zeton),
            json={"status": status},
        )

    # kitchen item still waiting: waiter cannot mark it served, cook cannot mark it served
    assert patch(natakar, juha["id"], "postrezena").status_code == 400
    assert patch(kuhar, juha["id"], "postrezena").status_code == 403
    assert patch(natakar, juha["id"], "pripravljena").status_code == 403

    priprava = patch(kuhar, juha["id"], "pripravljena")
    assert priprava.status_code == 200
    assert priprava.get_json()["status"] == "pripravljena"
    assert patch(kuhar, juha["id"], "postrezena").status_code == 403

    postrezena = patch(natakar, juha["id"], "postrezena")
    assert postrezena.status_code == 200
    assert postrezena.get_json()["status"] == "postrezena"

    # a drink can be served by the waiter without the kitchen
    pijaca = patch(natakar, voda["id"], "postrezena")
    assert pijaca.status_code == 200
    assert pijaca.get_json()["status"] == "postrezena"


def test_zakljucek_narocila(client, app, podatki):
    natakar = token(client, "natakar@test.com")
    narocilo = _zasedi_in_odpri(client, podatki["miza_id"], natakar)
    assert (
        client.post(
            f"/api/narocila/{narocilo['id']}/postavke",
            headers=glava(natakar),
            json={"jed_id": podatki["juha_id"], "kolicina": 2},
        ).status_code
        == 201
    )
    assert (
        client.post(
            f"/api/narocila/{narocilo['id']}/postavke",
            headers=glava(natakar),
            json={"jed_id": podatki["voda_id"], "kolicina": 1},
        ).status_code
        == 201
    )

    zakljucek = client.post(
        f"/api/narocila/{narocilo['id']}/zakljucek",
        headers=glava(natakar),
    )
    assert zakljucek.status_code == 200
    telo = zakljucek.get_json()
    assert telo["status"] == "zakljuceno"
    assert telo["miza_status"] == "prosta"
    assert telo["skupni_znesek"].startswith("19.5")

    with app.app_context():
        transakcije = db.session.scalars(
            db.select(Transakcija).filter_by(vrsta="prodaja", narocilo_id=narocilo["id"])
        ).all()
        assert len(transakcije) == 1
        assert str(transakcije[0].znesek).startswith("19.5")
        juha = db.session.get(Jed, podatki["juha_id"])
        voda = db.session.get(Jed, podatki["voda_id"])
        assert juha.zaloga == podatki["juha_zaloga"] - 2
        assert voda.zaloga == podatki["voda_zaloga"] - 1


def test_prestavitev_odprtega_narocila(client, app, podatki):
    natakar = token(client, "natakar@test.com")
    kuhar = token(client, "kuhar@test.com")
    admin = token(client, "admin@test.com")
    izvor = podatki["miza_id"]
    cilj = _dodaj_mizo(app, 2)

    narocilo = _zasedi_in_odpri(client, izvor, natakar)
    juha = client.post(
        f"/api/narocila/{narocilo['id']}/postavke",
        headers=glava(natakar),
        json={"jed_id": podatki["juha_id"], "kolicina": 1},
    )
    assert juha.status_code == 201
    voda = client.post(
        f"/api/narocila/{narocilo['id']}/postavke",
        headers=glava(natakar),
        json={"jed_id": podatki["voda_id"], "kolicina": 1},
    )
    assert voda.status_code == 201
    priprava = client.patch(
        f"/api/narocila/{narocilo['id']}/postavke/{juha.get_json()['id']}",
        headers=glava(kuhar),
        json={"status": "pripravljena"},
    )
    assert priprava.status_code == 200

    prej = _postavke(client, natakar, narocilo["id"])
    prenos = client.post(
        f"/api/narocila/{narocilo['id']}/prestavitev",
        headers=glava(natakar),
        json={"miza_id": cilj},
    )
    assert prenos.status_code == 200
    telo = prenos.get_json()
    assert telo["id"] == narocilo["id"]
    assert telo["miza_id"] == cilj
    assert telo["status"] == "odprto"
    assert telo["rezervacija_id"] is None

    mize = _mize(client, natakar)
    assert mize[cilj]["status"] == "zasedena"
    assert mize[cilj]["narocilo_id"] == narocilo["id"]
    assert mize[izvor]["status"] == "prosta"
    assert mize[izvor]["narocilo_id"] is None

    potem = _postavke(client, natakar, narocilo["id"])
    assert [postavka["id"] for postavka in potem] == [postavka["id"] for postavka in prej]
    po_id = {postavka["id"]: postavka for postavka in prej}
    for postavka in potem:
        for polje in ("jed_id", "kolicina", "cena", "hod", "status"):
            assert postavka[polje] == po_id[postavka["id"]][polje]
    juha_po = next(postavka for postavka in potem if postavka["jed_id"] == podatki["juha_id"])
    voda_po = next(postavka for postavka in potem if postavka["jed_id"] == podatki["voda_id"])
    assert juha_po["hod"] == 1
    assert juha_po["status"] == "pripravljena"
    assert voda_po["hod"] is None
    assert voda_po["status"] == "caka"

    with app.app_context():
        assert db.session.get(Jed, podatki["juha_id"]).zaloga == podatki["juha_zaloga"]
        assert db.session.get(Jed, podatki["voda_id"]).zaloga == podatki["voda_zaloga"]

    pregled = client.get("/api/kuhinja", headers=glava(kuhar))
    assert pregled.status_code == 200
    skupine = pregled.get_json()
    assert [skupina["stevilka_mize"] for skupina in skupine] == [2]
    assert skupine[0]["narocilo_id"] == narocilo["id"]
    assert skupine[0]["hod"] == 1
    assert skupine[0]["jedi"] == [
        {
            "id": juha.get_json()["id"],
            "naziv": "Gobova juha",
            "kolicina": 1,
            "status": "pripravljena",
        }
    ]

    nazaj = client.post(
        f"/api/narocila/{narocilo['id']}/prestavitev",
        headers=glava(admin),
        json={"miza_id": izvor},
    )
    assert nazaj.status_code == 200
    assert nazaj.get_json()["miza_id"] == izvor


def test_prestavitev_zavrne(client, app, podatki):
    natakar = token(client, "natakar@test.com")
    gost = token(client, "gost@test.com")
    kuhar = token(client, "kuhar@test.com")
    izvor = podatki["miza_id"]
    narocilo = _zasedi_in_odpri(client, izvor, natakar)
    pot = f"/api/narocila/{narocilo['id']}/prestavitev"

    def poklici(telo, zeton=natakar):
        return client.post(pot, headers=glava(zeton), json=telo)

    def nespremenjeno():
        with app.app_context():
            zapis = db.session.get(Narocilo, narocilo["id"])
            assert zapis.miza_id == izvor
            assert zapis.status == "odprto"
        mize = _mize(client, natakar)
        assert mize[izvor]["status"] == "zasedena"
        assert mize[izvor]["narocilo_id"] == narocilo["id"]

    brez = client.post(pot, headers=glava(natakar))
    assert brez.status_code == 400
    assert brez.get_json()["napaka"] == "Vnesite mizo."
    nespremenjeno()

    for telo in ({}, {"miza_id": "dva"}, {"miza_id": 0}, {"miza_id": -3}, {"miza_id": True}):
        odgovor = poklici(telo)
        assert odgovor.status_code == 400
        assert odgovor.get_json()["napaka"] == "Vnesite mizo."
        nespremenjeno()

    manjka = client.post(
        "/api/narocila/999999/prestavitev",
        headers=glava(natakar),
        json={"miza_id": izvor},
    )
    assert manjka.status_code == 404
    assert manjka.get_json()["napaka"] == "Naročilo ne obstaja."
    nespremenjeno()

    ni_mize = poklici({"miza_id": 999999})
    assert ni_mize.status_code == 404
    assert ni_mize.get_json()["napaka"] == "Miza ne obstaja."
    nespremenjeno()

    ista = poklici({"miza_id": izvor})
    assert ista.status_code == 400
    assert ista.get_json()["napaka"] == "Naročilo je že na tej mizi."
    nespremenjeno()

    zasedena = _dodaj_mizo(app, 2)
    assert client.post(f"/api/narocila/mize/{zasedena}/zasedi", headers=glava(natakar)).status_code == 200
    samo_zasedena = poklici({"miza_id": zasedena})
    assert samo_zasedena.status_code == 409
    assert samo_zasedena.get_json()["napaka"] == "Miza ni prosta."
    nespremenjeno()
    assert _mize(client, natakar)[zasedena]["status"] == "zasedena"
    assert _mize(client, natakar)[zasedena]["narocilo_id"] is None

    s_narocilom = _dodaj_mizo(app, 3)
    drugo = _zasedi_in_odpri(client, s_narocilom, natakar)
    zasedeno_narocilo = poklici({"miza_id": s_narocilom})
    assert zasedeno_narocilo.status_code == 409
    assert zasedeno_narocilo.get_json()["napaka"] == "Miza ni prosta."
    nespremenjeno()
    assert _mize(client, natakar)[s_narocilom]["narocilo_id"] == drugo["id"]

    prosta_z_narocilom = _dodaj_mizo(app, 4)
    tretje = _zasedi_in_odpri(client, prosta_z_narocilom, natakar)
    with app.app_context():
        db.session.get(Miza, prosta_z_narocilom).status = "prosta"
        db.session.commit()
    konflikt = poklici({"miza_id": prosta_z_narocilom})
    assert konflikt.status_code == 409
    assert konflikt.get_json()["napaka"] == "Na mizi je že odprto naročilo."
    nespremenjeno()
    with app.app_context():
        assert db.session.get(Miza, prosta_z_narocilom).status == "prosta"
        assert db.session.get(Narocilo, tretje["id"]).miza_id == prosta_z_narocilom
        assert db.session.get(Narocilo, tretje["id"]).status == "odprto"

    assert poklici({"miza_id": zasedena}, zeton=gost).status_code == 403
    assert poklici({"miza_id": zasedena}, zeton=gost).get_json()["napaka"] == "Nimate dovoljenja."
    assert poklici({"miza_id": zasedena}, zeton=kuhar).status_code == 403
    assert client.post(pot, json={"miza_id": zasedena}).status_code == 401
    nespremenjeno()

    prosti_cilj = _dodaj_mizo(app, 5)
    zakljucek = client.post(f"/api/narocila/{narocilo['id']}/zakljucek", headers=glava(natakar))
    assert zakljucek.status_code == 200
    zakljuceno = poklici({"miza_id": prosti_cilj})
    assert zakljuceno.status_code == 400
    assert zakljuceno.get_json()["napaka"] == "Naročilo ni odprto."
    with app.app_context():
        zapis = db.session.get(Narocilo, narocilo["id"])
        assert zapis.miza_id == izvor
        assert zapis.status == "zakljuceno"
        assert db.session.get(Miza, izvor).status == "prosta"
        assert db.session.get(Miza, prosti_cilj).status == "prosta"


def test_prestavitev_ohrani_rezervacijo(client, app, podatki):
    gost = token(client, "gost@test.com")
    natakar = token(client, "natakar@test.com")
    izvor = podatki["miza_id"]
    cilj = _dodaj_mizo(app, 2)
    ustvarjena = client.post(
        "/api/rezervacije",
        headers=glava(gost),
        json={"zacetek": TERMIN, "miza_id": izvor, "stevilo_oseb": 2},
    )
    assert ustvarjena.status_code == 201, ustvarjena.get_json()
    rezervacija_id = ustvarjena.get_json()["id"]

    assert client.post(f"/api/narocila/mize/{izvor}/zasedi", headers=glava(natakar)).status_code == 200
    odprto = client.post(
        "/api/narocila",
        headers=glava(natakar),
        json={"miza_id": izvor, "rezervacija_id": rezervacija_id},
    )
    assert odprto.status_code == 201, odprto.get_json()
    narocilo = odprto.get_json()
    assert narocilo["rezervacija_id"] == rezervacija_id

    prenos = client.post(
        f"/api/narocila/{narocilo['id']}/prestavitev",
        headers=glava(natakar),
        json={"miza_id": cilj},
    )
    assert prenos.status_code == 200
    assert prenos.get_json()["miza_id"] == cilj
    assert prenos.get_json()["rezervacija_id"] == rezervacija_id

    with app.app_context():
        rezervacija = db.session.get(Rezervacija, rezervacija_id)
        assert rezervacija.miza_id == izvor
        assert rezervacija.status == "potrjena"
        assert db.session.get(Narocilo, narocilo["id"]).rezervacija_id == rezervacija_id
