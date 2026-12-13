"""Tests fonctionnels du service comptes (base de données remplacée par une fausse base en mémoire)."""
import jwt
import pytest
from fastapi.testclient import TestClient

import app as application
import base
import securite


# ---------------- Sécurité ----------------
def test_mot_de_passe_hache_et_verifie():
    h = securite.hacher("secret123")
    assert "secret123" not in h
    assert securite.verifier("secret123", h)
    assert not securite.verifier("mauvais", h)


def test_deux_hachages_differents_pour_le_meme_mot_de_passe():
    assert securite.hacher("abc123") != securite.hacher("abc123")  # sel aléatoire


def test_jeton_contient_identite_et_role():
    j = securite.creer_jeton({"id": 4, "nom": "Ali", "role": "admin"})
    contenu = jwt.decode(j, securite.JWT_SECRET, algorithms=["HS256"])
    assert contenu["sub"] == "4" and contenu["role"] == "admin" and "exp" in contenu


# ---------------- Fausse base ----------------
class FausseBase:
    def __init__(self):
        self.utilisateurs = {}
        self.parcelles = {}

    def creer_utilisateur(self, email, nom, hachage, role="agriculteur"):
        uid = len(self.utilisateurs) + 1
        self.utilisateurs[uid] = {"id": uid, "email": email, "nom": nom, "mot_de_passe": hachage, "role": role}
        return {k: v for k, v in self.utilisateurs[uid].items() if k != "mot_de_passe"}

    def utilisateur_par_email(self, email):
        return next((u for u in self.utilisateurs.values() if u["email"] == email), None)

    def utilisateur_par_id(self, uid):
        return self.utilisateurs.get(uid)

    def creer_parcelle(self, donnees, proprietaire_id):
        pid = len(self.parcelles) + 1
        self.parcelles[pid] = {**donnees, "id": pid, "proprietaire_id": proprietaire_id}
        return self.parcelles[pid]

    def parcelle_par_id(self, pid):
        return self.parcelles.get(pid)

    def lister_parcelles(self, proprietaire_id=None):
        return [p for p in self.parcelles.values() if proprietaire_id in (None, p["proprietaire_id"])]

    def supprimer_parcelle(self, pid):
        return self.parcelles.pop(pid, None) is not None


@pytest.fixture
def fb(monkeypatch):
    fausse = FausseBase()
    for nom in ["creer_utilisateur", "utilisateur_par_email", "utilisateur_par_id", "creer_parcelle",
                "parcelle_par_id", "lister_parcelles", "supprimer_parcelle"]:
        monkeypatch.setattr(base, nom, getattr(fausse, nom))
    return fausse


@pytest.fixture
def client():
    return TestClient(application.app)  # sans « with » : la base réelle n'est pas initialisée


def entetes(uid, role="agriculteur"):
    return {"X-Utilisateur-Id": str(uid), "X-Utilisateur-Role": role}


# ---------------- Inscription / connexion ----------------
def test_inscription_puis_connexion(fb, client):
    r = client.post("/inscription", json={"email": "Ali@Ferme.fr", "nom": "Ali", "mot_de_passe": "secret1"})
    assert r.status_code == 201 and "mot_de_passe" not in r.json()
    r = client.post("/connexion", json={"email": "ali@ferme.fr", "mot_de_passe": "secret1"})
    assert r.status_code == 200 and r.json()["jeton"]
    assert r.json()["utilisateur"]["role"] == "agriculteur"


def test_email_deja_utilise(fb, client):
    corps = {"email": "a@b.fr", "nom": "Ali", "mot_de_passe": "secret1"}
    client.post("/inscription", json=corps)
    assert client.post("/inscription", json=corps).status_code == 409


def test_mauvais_mot_de_passe(fb, client):
    client.post("/inscription", json={"email": "a@b.fr", "nom": "Ali", "mot_de_passe": "secret1"})
    assert client.post("/connexion", json={"email": "a@b.fr", "mot_de_passe": "faux"}).status_code == 401


@pytest.mark.parametrize("corps", [
    {"email": "pas-un-email", "nom": "Ali", "mot_de_passe": "secret1"},
    {"email": "a@b.fr", "nom": "Ali", "mot_de_passe": "123"},  # trop court
])
def test_inscription_invalide(fb, client, corps):
    assert client.post("/inscription", json=corps).status_code == 422


# ---------------- Parcelles ----------------
PARCELLE = {"code": "p7", "nom": "Verger", "culture": "Pommes", "surface_ha": 2, "capteurs": ["temperature"]}


def test_creer_parcelle_code_en_majuscules(fb, client):
    r = client.post("/parcelles", json=PARCELLE, headers=entetes(1))
    assert r.status_code == 201 and r.json()["code"] == "P7"


def test_capteur_inconnu_refuse(fb, client):
    r = client.post("/parcelles", json={**PARCELLE, "capteurs": ["pression"]}, headers=entetes(1))
    assert r.status_code == 422


def test_sans_identite_refuse(fb, client):
    assert client.get("/parcelles").status_code == 401


def test_parcelle_d_un_autre_interdite(fb, client):
    pid = client.post("/parcelles", json=PARCELLE, headers=entetes(1)).json()["id"]
    assert client.get(f"/parcelles/{pid}", headers=entetes(2)).status_code == 403
    assert client.delete(f"/parcelles/{pid}", headers=entetes(2)).status_code == 403
    assert client.get(f"/parcelles/{pid}", headers=entetes(2, "admin")).status_code == 200  # admin : autorisé


def test_chacun_ne_liste_que_ses_parcelles(fb, client):
    client.post("/parcelles", json=PARCELLE, headers=entetes(1))
    client.post("/parcelles", json={**PARCELLE, "code": "P8"}, headers=entetes(2))
    assert [p["code"] for p in client.get("/parcelles", headers=entetes(1)).json()] == ["P7"]
    assert len(client.get("/parcelles", headers=entetes(9, "admin")).json()) == 2


def test_administration_reservee_aux_admins(fb, client):
    assert client.get("/utilisateurs", headers=entetes(1)).status_code == 403
