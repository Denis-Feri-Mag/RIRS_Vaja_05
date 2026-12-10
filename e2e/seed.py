"""Pripravi bazo za E2E teste.

Najprej pozene init_db.py, potem doda natakarja in kuharja za teste.
Uporabi samo na testni bazi, nikoli na produkciji.
"""

import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND))

import init_db  # noqa: E402
from werkzeug.security import generate_password_hash  # noqa: E402

OSEBJE = (
    ("Nina", "Natakar", "natakar@e2e.si", "natakar"),
    ("Kris", "Kuhar", "kuhar@e2e.si", "kuhar"),
)
GESLO = "e2e-geslo"


def main():
    init_db.main(ustvari_bazo=True)

    from app import create_app, db
    from app.models import Uporabnik

    app = create_app()
    with app.app_context():
        for ime, priimek, email, vloga in OSEBJE:
            if db.session.query(Uporabnik).filter_by(email=email).first() is None:
                db.session.add(
                    Uporabnik(
                        ime=ime,
                        priimek=priimek,
                        email=email,
                        geslo_hash=generate_password_hash(GESLO),
                        vloga=vloga,
                    )
                )
        db.session.commit()
    print("E2E podatki so pripravljeni.")


if __name__ == "__main__":
    main()
