"""Tests d'intégration de l'application web : comptes, droits d'accès, parcelles."""
import uuid

import httpx

from conftest import GATEWAY, admin, attendre, connexion, get


def nouveau_compte() -> tuple[dict, str]:
    email = f"test-{uuid.uuid4().hex[:8]}@exemple.fr"
    r = httpx.post(f"{GATEWAY}/api/auth/inscription", json={"email": email, "nom": "Ferme Test", "mot_de_passe": "secret123"})
    assert r.status_code == 201
    return connexion(email, "secret123"), email


def test_inscription_connexion_et_profil():
    entetes, email = nouveau_compte()
    moi = get("/api/moi", entetes)
    assert moi["email"] == email and moi["role"] == "agriculteur"
    r = httpx.put(f"{GATEWAY}/api/moi", json={"nom": "Ferme Renommée"}, headers=entetes)
    assert r.status_code == 200 and r.json()["nom"] == "Ferme Renommée"


def test_connexion_refusee_avec_mauvais_mot_de_passe():
    r = httpx.post(f"{GATEWAY}/api/auth/connexion", json={"email": "demo@agri.local", "mot_de_passe": "faux"})
    assert r.status_code == 401


def test_api_inaccessible_sans_connexion():
    assert httpx.get(f"{GATEWAY}/api/parcelles").status_code == 401


def test_un_agriculteur_ne_voit_que_ses_parcelles():
    entetes, _ = nouveau_compte()
    assert get("/api/parcelles", entetes) == []                       # nouveau compte : aucune parcelle
    assert httpx.get(f"{GATEWAY}/api/mesures", params={"parcelle": "P1"}, headers=entetes).status_code == 403
    assert get("/api/mesures/dernieres", entetes) == []                # ne voit pas les mesures des autres
    assert httpx.get(f"{GATEWAY}/api/admin/utilisateurs", headers=entetes).status_code == 403


def test_parcelle_creee_dans_l_appli_recoit_des_mesures_du_simulateur():
    """Le simulateur relit la liste des parcelles (service comptes) toutes les 30 s."""
    entetes, _ = nouveau_compte()
    code = "T" + uuid.uuid4().hex[:6].upper()
    r = httpx.post(f"{GATEWAY}/api/parcelles", headers=entetes,
                   json={"code": code, "nom": "Parcelle test", "culture": "Orge", "surface_ha": 1.5, "capteurs": ["temperature"]})
    assert r.status_code == 201
    pid = r.json()["id"]
    try:
        mesures = attendre(lambda: get("/api/mesures", entetes, parcelle=code), delai=45)
        assert {m["capteur"] for m in mesures} == {"temperature"}       # seulement le capteur installé
    finally:
        assert httpx.delete(f"{GATEWAY}/api/parcelles/{pid}", headers=entetes).status_code == 204


def test_code_de_parcelle_unique():
    entetes, _ = nouveau_compte()
    r = httpx.post(f"{GATEWAY}/api/parcelles", headers=entetes,
                   json={"code": "P1", "nom": "Doublon", "capteurs": ["temperature"]})
    assert r.status_code == 409


def test_admin_liste_les_comptes():
    emails = [u["email"] for u in get("/api/admin/utilisateurs", admin())]
    assert "demo@agri.local" in emails and "admin@agri.local" in emails
