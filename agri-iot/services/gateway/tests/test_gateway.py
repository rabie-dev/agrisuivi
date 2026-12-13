"""Tests fonctionnels de la gateway : authentification, droits d'accès, relais REST
et comportement en cas de panne. Les services internes sont simulés avec httpx.MockTransport."""
import httpx
import jwt
import pytest
from fastapi.testclient import TestClient

import app as application

PARCELLES_DEMO = [{"id": 1, "code": "P1"}, {"id": 2, "code": "P2"}]


def jeton(uid=2, role="agriculteur", nom="Ferme Été"):
    contenu = {"sub": str(uid), "nom": nom, "role": role}
    return {"Authorization": "Bearer " + jwt.encode(contenu, application.JWT_SECRET, algorithm="HS256")}


def installer_faux_services(monkeypatch, gestionnaire):
    monkeypatch.setattr(application, "client", httpx.AsyncClient(transport=httpx.MockTransport(gestionnaire)))
    application.cache.clear()


def services_normaux(req: httpx.Request):
    """Faux services : comptes renvoie P1 et P2, les autres renvoient une liste vide."""
    if req.url.path == "/parcelles":
        return httpx.Response(200, json=PARCELLES_DEMO)
    return httpx.Response(200, json=[{"parcelle": "P1", "valeur": 42, "url": str(req.url)}])


@pytest.fixture
def client():
    return TestClient(application.app)


# ---------------- Authentification ----------------
def test_api_refuse_sans_jeton(client):
    assert client.get("/api/parcelles").status_code == 401


def test_api_refuse_un_jeton_falsifie(client):
    faux = jwt.encode({"sub": "1", "nom": "x", "role": "admin"}, "mauvaise-cle", algorithm="HS256")
    assert client.get("/api/parcelles", headers={"Authorization": f"Bearer {faux}"}).status_code == 401


def test_identite_transmise_aux_services(monkeypatch, client):
    recu = {}
    def comptes(req):
        recu.update(req.headers)
        return httpx.Response(200, json=[])
    installer_faux_services(monkeypatch, comptes)
    assert client.get("/api/parcelles", headers=jeton(uid=7, nom="Ferme Été")).status_code == 200
    assert recu["x-utilisateur-id"] == "7"
    assert recu["x-utilisateur-nom"] == "Ferme%20%C3%89t%C3%A9"  # nom accentué encodé


# ---------------- Autorisations ----------------
def test_agriculteur_ne_voit_pas_la_parcelle_d_un_autre(monkeypatch, client):
    installer_faux_services(monkeypatch, services_normaux)
    assert client.get("/api/mesures?parcelle=P9", headers=jeton()).status_code == 403
    assert client.get("/api/mesures?parcelle=P1", headers=jeton()).status_code == 200


def test_admin_voit_toutes_les_parcelles(monkeypatch, client):
    installer_faux_services(monkeypatch, services_normaux)
    assert client.get("/api/mesures?parcelle=P9", headers=jeton(role="admin")).status_code == 200


def test_alertes_limitees_aux_parcelles_de_l_agriculteur(monkeypatch, client):
    installer_faux_services(monkeypatch, services_normaux)
    r = client.get("/api/alertes", headers=jeton())
    assert "parcelles=P1%2CP2" in r.json()[0]["url"]


def test_pages_admin_interdites_aux_agriculteurs(monkeypatch, client):
    installer_faux_services(monkeypatch, services_normaux)
    assert client.get("/api/admin/utilisateurs", headers=jeton()).status_code == 403
    assert client.put("/api/seuils/defaut/temperature", json={"min": 1, "max": 2}, headers=jeton()).status_code == 403


# ---------------- Pannes ----------------
def test_service_en_panne_sans_cache_renvoie_503(monkeypatch, client):
    def panne(req):
        raise httpx.ConnectError("connexion refusée")
    installer_faux_services(monkeypatch, panne)
    r = client.get("/api/parcelles", headers=jeton())
    assert r.status_code == 503
    assert r.json() == {"erreur": "service comptes indisponible"}


def test_service_en_panne_avec_cache_mode_degrade(monkeypatch, client):
    etat = {"stockage_en_panne": False}
    def services(req):
        if req.url.path.startswith("/mesures") and etat["stockage_en_panne"]:
            raise httpx.ConnectTimeout("délai dépassé")
        return services_normaux(req)
    installer_faux_services(monkeypatch, services)
    assert client.get("/api/mesures/dernieres", headers=jeton()).status_code == 200   # remplit le cache
    etat["stockage_en_panne"] = True
    r = client.get("/api/mesures/dernieres", headers=jeton())
    assert r.status_code == 200
    assert r.headers["X-Mode-Degrade"] == "oui"


def test_erreur_500_du_service_traitee_comme_une_panne(monkeypatch, client):
    def services(req):
        if req.url.path == "/alertes":
            return httpx.Response(503, json={"erreur": "base"})
        return services_normaux(req)
    installer_faux_services(monkeypatch, services)
    assert client.get("/api/alertes", headers=jeton()).status_code == 503


def test_etat_signale_les_services_indisponibles(monkeypatch, client):
    def gestionnaire(req):
        if ":8001" in str(req.url):  # stockage
            raise httpx.ConnectError("arrêté")
        if "/api/queues" in str(req.url):
            return httpx.Response(200, json=[{"name": "stockage.mesures", "messages": 120, "consumers": 0}])
        return httpx.Response(200, json={"service": "ok"})
    installer_faux_services(monkeypatch, gestionnaire)
    e = client.get("/api/etat", headers=jeton()).json()
    dispo = {s["nom"]: s["disponible"] for s in e["services"]}
    assert dispo == {"gateway": True, "comptes": True, "stockage": False, "alertes": True, "rabbitmq": True}
    assert e["files"][0]["en_attente"] == 120


def test_contact_public_sans_connexion(monkeypatch, client):
    installer_faux_services(monkeypatch, lambda req: httpx.Response(201, json={"statut": "message reçu"}))
    r = client.post("/api/contact", json={"nom": "Ali", "email": "a@b.fr", "sujet": "Info", "message": "Bonjour, je voudrais..."})
    assert r.status_code == 201


def test_messages_reserves_aux_admins(monkeypatch, client):
    installer_faux_services(monkeypatch, services_normaux)
    assert client.get("/api/admin/messages", headers=jeton()).status_code == 403
