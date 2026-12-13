"""Tests d'intégration : capteur -> RabbitMQ -> services -> gateway (chaîne complète)."""
import uuid

import httpx

from conftest import GATEWAY, admin, attendre, get, mesure, nombre_mesures, nouvelle_parcelle, publier


def test_tous_les_services_sont_disponibles():
    etat = get("/api/etat")
    assert all(s["disponible"] for s in etat["services"]), etat
    files = {f["file"]: f for f in etat["files"]}
    assert files["stockage.mesures"]["consommateurs"] >= 1
    assert files["alertes.mesures"]["consommateurs"] >= 1


def test_une_mesure_publiee_est_stockee_et_consultable():
    parcelle = nouvelle_parcelle()
    publier(mesure(parcelle, "humidite_sol", 42.5))
    lignes = attendre(lambda: get("/api/mesures", parcelle=parcelle))
    assert lignes[0]["valeur"] == 42.5 and lignes[0]["capteur"] == "humidite_sol"


def test_valeur_hors_seuil_declenche_une_alerte():
    parcelle = nouvelle_parcelle()
    publier(mesure(parcelle, "humidite_sol", 50), mesure(parcelle, "humidite_sol", 3.0))
    alertes = attendre(lambda: get("/api/alertes", parcelle=parcelle))
    assert len(alertes) == 1
    assert alertes[0]["niveau"] == "trop_bas" and alertes[0]["valeur"] == 3.0


def test_valeur_normale_ne_declenche_pas_d_alerte():
    parcelle = nouvelle_parcelle()
    publier(mesure(parcelle, "temperature", 20))
    attendre(lambda: nombre_mesures(parcelle) == 1)
    assert get("/api/alertes", parcelle=parcelle) == []


def test_message_duplique_stocke_une_seule_fois():
    """RabbitMQ garantit « au moins une » livraison : un doublon est possible, le stockage doit l'ignorer."""
    parcelle = nouvelle_parcelle()
    id_commun = str(uuid.uuid4())
    publier(mesure(parcelle, id_=id_commun), mesure(parcelle, id_=id_commun), mesure(parcelle))
    attendre(lambda: nombre_mesures(parcelle) == 2)
    assert nombre_mesures(parcelle) == 2


def test_message_invalide_ne_bloque_pas_la_file():
    parcelle = nouvelle_parcelle()
    publier(mesure(parcelle), brut=b'{"capteur": "inconnu"}')
    attendre(lambda: nombre_mesures(parcelle) == 1)


def test_seuil_personnalise_d_une_parcelle():
    parcelle = nouvelle_parcelle()
    r = httpx.put(f"{GATEWAY}/api/seuils/{parcelle}/temperature", json={"min": 10, "max": 15}, headers=admin())
    assert r.status_code == 200
    publier(mesure(parcelle, "temperature", 20))  # 20 °C > 15 : alerte avec le seuil de CETTE parcelle
    alertes = attendre(lambda: get("/api/alertes", parcelle=parcelle))
    assert alertes[0]["niveau"] == "trop_haut" and alertes[0]["seuil_max"] == 15
    # les autres parcelles gardent le seuil par défaut (35 °C)
    autre = nouvelle_parcelle()
    publier(mesure(autre, "temperature", 20))
    attendre(lambda: nombre_mesures(autre) == 1)
    assert get("/api/alertes", parcelle=autre) == []


def test_acquittement_d_une_alerte():
    parcelle = nouvelle_parcelle()
    publier(mesure(parcelle, "humidite_air", 99))
    alerte = attendre(lambda: get("/api/alertes", parcelle=parcelle, statut="a_traiter"))[0]
    r = httpx.put(f"{GATEWAY}/api/alertes/{alerte['id']}/acquitter", headers=admin())
    assert r.status_code == 200 and r.json()["acquittee"] is True
    assert get("/api/alertes", parcelle=parcelle, statut="a_traiter") == []
    assert get("/api/alertes", parcelle=parcelle, statut="acquittees")[0]["acquittee_par"] == "Administrateur"


def test_seuil_invalide_refuse():
    r = httpx.put(f"{GATEWAY}/api/seuils/P1/temperature", json={"min": 30, "max": 10}, headers=admin())
    assert r.status_code == 422
