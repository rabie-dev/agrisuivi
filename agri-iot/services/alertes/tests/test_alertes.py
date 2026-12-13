"""Tests fonctionnels du service d'alertes (règles + API), sans base ni RabbitMQ."""
import json
import uuid

import pytest
from fastapi.testclient import TestClient

import app as application
import base
import consommateur
from regles import Detecteur, evaluer

SEUIL = {"min": 20, "max": 80}


@pytest.mark.parametrize("valeur,attendu", [(10, "trop_bas"), (20, "normal"), (50, "normal"), (80, "normal"), (80.1, "trop_haut")])
def test_evaluer(valeur, attendu):
    assert evaluer(valeur, SEUIL) == attendu


def test_une_seule_alerte_par_depassement():
    d = Detecteur()
    resultats = [d.analyser("P1", "humidite_sol", v, SEUIL) for v in [50, 15, 14, 13, 50, 10]]
    # alerte au 1er passage sous le seuil, pas pendant qu'il y reste, puis de nouveau après retour à la normale
    assert resultats == [None, "trop_bas", None, None, None, "trop_bas"]


def test_hysteresis_pas_d_alertes_en_rafale_autour_du_seuil():
    d = Detecteur()
    resultats = [d.analyser("P3", "humidite_sol", v, SEUIL) for v in [21, 19.9, 20.1, 19.8, 20.3, 19.9, 22, 19]]
    # 20.1 et 20.3 ne suffisent pas à revenir à la normale (marge de 1) ; 22 oui
    assert resultats == [None, "trop_bas", None, None, None, None, None, "trop_bas"]


def test_passage_direct_de_trop_bas_a_trop_haut():
    d = Detecteur()
    assert d.analyser("P1", "temperature", 0, SEUIL) == "trop_bas"
    assert d.analyser("P1", "temperature", 99, SEUIL) == "trop_haut"
    assert d.alertes_actives() == [{"parcelle": "P1", "capteur": "temperature", "etat": "trop_haut"}]


def test_parcelles_independantes():
    d = Detecteur()
    assert d.analyser("P1", "humidite_sol", 5, SEUIL) == "trop_bas"
    assert d.analyser("P2", "humidite_sol", 5, SEUIL) == "trop_bas"


class FauxCanal:
    def __init__(self): self.acks, self.nacks = [], []
    def basic_ack(self, tag): self.acks.append(tag)
    def basic_nack(self, tag, requeue): self.nacks.append(tag)
    def basic_reject(self, tag, requeue): pass


class Methode:
    delivery_tag = 1


def test_consommateur_enregistre_l_alerte(monkeypatch):
    enregistrees = []
    monkeypatch.setattr(base, "enregistrer_alerte", enregistrees.append)
    monkeypatch.setattr(consommateur, "detecteur", Detecteur())
    corps = json.dumps({"id": str(uuid.uuid4()), "parcelle": "PX", "capteur": "humidite_sol",
                        "valeur": 3.0, "unite": "%", "horodatage": "2026-12-01T10:00:00Z"}).encode()
    canal = FauxCanal()
    consommateur.traiter_message(canal, Methode, None, corps)
    assert canal.acks == [1]
    assert enregistrees[0]["niveau"] == "trop_bas" and enregistrees[0]["parcelle"] == "PX"


def test_api_refuse_un_seuil_incoherent():
    r = TestClient(application.app).put("/seuils/P1/temperature", json={"min": 40, "max": 10})
    assert r.status_code == 422


def test_api_refuse_un_capteur_inconnu():
    r = TestClient(application.app).put("/seuils/P1/pression", json={"min": 1, "max": 2})
    assert r.status_code == 422


def test_seuil_personnalise_d_une_parcelle(monkeypatch):
    monkeypatch.setattr(base, "modifier_seuil", lambda *a: None)
    monkeypatch.setattr(base, "supprimer_seuil", lambda *a: None)
    client = TestClient(application.app)
    r = client.put("/seuils/P1/humidite_air", json={"min": 25, "max": 95})
    assert r.status_code == 200
    assert client.get("/seuils?parcelle=P1").json()["humidite_air"] == {"min": 25, "max": 95, "personnalise": True}
    # une autre parcelle garde le seuil par défaut
    assert client.get("/seuils?parcelle=P2").json()["humidite_air"]["personnalise"] is False
    assert consommateur.seuil_pour("P1", "humidite_air")["min"] == 25
    assert consommateur.seuil_pour("P2", "humidite_air")["min"] == 30
    # retour au défaut
    assert client.delete("/seuils/P1/humidite_air").status_code == 204
    assert consommateur.seuil_pour("P1", "humidite_air")["min"] == 30


def test_acquitter_une_alerte(monkeypatch):
    appels = {}
    def faux_acquitter(aid, par):
        appels.update(aid=aid, par=par)
        return {"id": aid, "acquittee": True, "acquittee_par": par}
    monkeypatch.setattr(base, "acquitter", faux_acquitter)
    r = TestClient(application.app).put("/alertes/5/acquitter", headers={"X-Utilisateur-Nom": "Ferme%20%C3%89t%C3%A9"})
    assert r.status_code == 200 and appels == {"aid": 5, "par": "Ferme Été"}


def test_filtres_des_alertes(monkeypatch):
    recu = {}
    monkeypatch.setattr(base, "lister_alertes", lambda *a: recu.setdefault("args", a) and [])
    r = TestClient(application.app).get("/alertes?parcelles=P1,P2&niveau=trop_bas&statut=a_traiter&limite=10")
    assert r.status_code == 200
    assert recu["args"][:4] == (["P1", "P2"], None, "trop_bas", "a_traiter")
