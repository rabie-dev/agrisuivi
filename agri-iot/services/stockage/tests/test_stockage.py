"""Tests fonctionnels du service de stockage.
La base de données est remplacée par une fausse base en mémoire (monkeypatch),
on teste donc la logique du service sans PostgreSQL ni RabbitMQ."""
import json
import uuid

import psycopg2
import pytest
from fastapi.testclient import TestClient

import app as application
import base
import consommateur


class FauxCanal:
    """Imite un canal RabbitMQ et enregistre les acquittements."""
    def __init__(self):
        self.acks, self.nacks, self.rejets = [], [], []

    def basic_ack(self, tag): self.acks.append(tag)
    def basic_nack(self, tag, requeue): self.nacks.append((tag, requeue))
    def basic_reject(self, tag, requeue): self.rejets.append((tag, requeue))


class Methode:
    delivery_tag = 7


def message(**modifs):
    m = {"id": str(uuid.uuid4()), "parcelle": "P1", "capteur": "temperature",
         "valeur": 21.5, "unite": "°C", "horodatage": "2026-12-01T10:00:00+00:00"}
    m.update(modifs)
    return json.dumps(m).encode()


@pytest.fixture
def fausse_base(monkeypatch):
    stockees = []
    monkeypatch.setattr(base, "inserer_mesures", lambda ms: stockees.extend(ms) or len(ms))
    monkeypatch.setattr(consommateur.time, "sleep", lambda s: None)
    return stockees


def test_message_valide_est_stocke_puis_acquitte(fausse_base):
    canal = FauxCanal()
    consommateur.traiter_message(canal, Methode, None, message())
    assert len(fausse_base) == 1 and fausse_base[0]["parcelle"] == "P1"
    assert canal.acks == [7]


@pytest.mark.parametrize("corps", [b"pas du json", message(capteur="pression"), message(valeur="abc")])
def test_message_invalide_est_rejete_sans_remise_en_file(fausse_base, corps):
    canal = FauxCanal()
    consommateur.traiter_message(canal, Methode, None, corps)
    assert fausse_base == []
    assert canal.rejets == [(7, False)]


def test_base_en_panne_le_message_est_remis_en_file(monkeypatch):
    def panne(_):
        raise psycopg2.OperationalError("base arrêtée")
    monkeypatch.setattr(base, "inserer_mesures", panne)
    monkeypatch.setattr(consommateur.time, "sleep", lambda s: None)
    canal = FauxCanal()
    consommateur.traiter_message(canal, Methode, None, message())
    assert canal.acks == []
    assert canal.nacks == [(7, True)]  # requeue=True : aucune perte


def test_api_mesures_transmet_les_filtres(monkeypatch):
    appels = {}
    def faux_lister(parcelle, capteur, limite, debut=None, fin=None):
        appels.update(parcelle=parcelle, capteur=capteur, limite=limite)
        return [{"parcelle": "P2", "capteur": "humidite_sol", "valeur": 40}]
    monkeypatch.setattr(base, "lister_mesures", faux_lister)
    r = TestClient(application.app).get("/mesures?parcelle=P2&capteur=humidite_sol&limite=5")
    assert r.status_code == 200 and r.json()[0]["valeur"] == 40
    assert appels == {"parcelle": "P2", "capteur": "humidite_sol", "limite": 5}


def test_api_limite_validee():
    r = TestClient(application.app).get("/mesures?limite=0")
    assert r.status_code == 422


def test_api_renvoie_503_si_base_indisponible(monkeypatch):
    def panne(*_):
        raise psycopg2.OperationalError("base arrêtée")
    monkeypatch.setattr(base, "dernieres_valeurs", panne)
    r = TestClient(application.app, raise_server_exceptions=False).get("/mesures/dernieres")
    assert r.status_code == 503 and "indisponible" in r.json()["erreur"]
