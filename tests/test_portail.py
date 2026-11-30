from unittest.mock import patch

import pytest

from portail.app import app


@pytest.fixture
def client():
    return app.test_client()


@pytest.mark.parametrize("chemin", ["/", "/normalisation", "/indexation"])
def test_pages_accessibles(client, chemin):
    assert client.get(chemin).status_code == 200


def test_accueil_propose_les_deux_ateliers(client):
    page = client.get("/").get_data(as_text=True)

    assert 'href="/normalisation"' in page
    assert 'href="/indexation"' in page
    assert "Commencer la normalisation" in page
    assert "Commencer l’indexation" in page


@pytest.mark.parametrize("identifiant, nom, port", [
    ("normalisation", "Normalisation", 5001),
    ("indexation", "Indexation", 5002),
])
def test_coque_pointe_vers_le_bon_atelier(client, identifiant, nom, port):
    page = client.get(f"/{identifiant}").get_data(as_text=True)
    adresse = f"http://127.0.0.1:{port}/"

    assert f'<iframe src="{adresse}" title="Atelier de {nom}"' in page
    assert f'href="{adresse}" target="_blank"' in page
    assert f'data-disponibilite="/disponibilite/{identifiant}"' in page


@pytest.mark.parametrize("identifiant, port", [("normalisation", 5001), ("indexation", 5002)])
@pytest.mark.parametrize("repond, statut", [(True, 204), (False, 503)])
def test_disponibilite_de_l_atelier(client, identifiant, port, repond, statut):
    with patch("portail.app.repond", return_value=repond) as verification:
        reponse = client.get(f"/disponibilite/{identifiant}")

    verification.assert_called_once_with(port)
    assert reponse.status_code == statut
    assert reponse.headers["Cache-Control"] == "no-store"


def test_disponibilite_inconnue(client):
    assert client.get("/disponibilite/inconnue").status_code == 404


def test_police_locale(client):
    with client.get("/polices/InterVariable.woff2") as reponse:
        assert reponse.status_code == 200
        assert reponse.data.startswith(b"wOF2")
