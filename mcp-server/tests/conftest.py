import httpx
import pytest
from a2wsgi import WSGIMiddleware
from flask import Flask, jsonify, request

from mcp_server.asgi import create_asgi
from mcp_server.client import BackendClient


def fake_flask():
    """Majhen Flask, ki posnema del pravega backenda: prijava, dan, mize in prihod."""
    app = Flask(__name__)
    app.config["klici"] = []

    def preveri():
        app.config["klici"].append((request.method, request.full_path.rstrip("?")))
        if request.headers.get("Authorization") != "Bearer jwt-agent":
            return jsonify(napaka="Manjka žeton."), 401
        return None

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.post("/api/login")
    def login():
        podatki = request.get_json()
        if podatki == {"email": "agent@test.si", "geslo": "tajno"}:
            return jsonify(token="jwt-agent", vloga="natakar")
        return jsonify(napaka="Napačen email ali geslo."), 401

    @app.get("/api/rezervacije/dan")
    def dan():
        napaka = preveri()
        if napaka:
            return napaka
        return jsonify([{"id": 7, "ura": "18:00", "stevilka_mize": 3, "status": "potrjena"}])

    @app.get("/api/rezervacije/mize")
    def mize():
        napaka = preveri()
        if napaka:
            return napaka
        return jsonify(
            [
                {"id": 1, "stevilka": 1, "stevilo_sedezev": 2, "prosta": True},
                {"id": 2, "stevilka": 2, "stevilo_sedezev": 4, "prosta": False},
                {"id": 3, "stevilka": 3, "stevilo_sedezev": 4, "prosta": True},
            ]
        )

    @app.post("/api/rezervacije/<int:rezervacija_id>/prihod")
    def prihod(rezervacija_id):
        napaka = preveri()
        if napaka:
            return napaka
        if rezervacija_id != 7:
            return jsonify(napaka="Rezervacija ne obstaja."), 404
        return jsonify(id=7, status="gost_prisel")

    return app


@pytest.fixture
def flask_app():
    return fake_flask()


@pytest.fixture
def client(flask_app):
    # odjemalec kliče fake backend neposredno, brez omrežja
    transport = httpx.ASGITransport(app=WSGIMiddleware(flask_app))
    return BackendClient(base_url="http://backend", email="agent@test.si", geslo="tajno", transport=transport)


@pytest.fixture
def asgi_app(flask_app, client):
    return create_asgi(flask_app, token="skrivnost", client=client)
