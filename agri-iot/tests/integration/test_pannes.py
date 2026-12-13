"""
Scénarios de PANNE (exigence n°5 du module).

1. Le service de stockage est arrêté :
   - les mesures continuent d'arriver et s'accumulent dans la file RabbitMQ ;
   - le service d'alertes, indépendant, continue de fonctionner ;
   - la gateway répond en mode dégradé (cache) ou par une erreur 503 claire ;
   - au redémarrage, toutes les mesures en attente sont stockées : AUCUNE PERTE.
2. La base PostgreSQL est arrêtée :
   - le stockage refuse les messages (nack) qui restent dans la file ;
   - au retour de la base, tout est rattrapé.

Attention : ces tests arrêtent de vrais conteneurs (durée ~1 min).
"""
import httpx

from conftest import GATEWAY, admin, attendre, compose, get, mesure, nombre_mesures, nouvelle_parcelle, publier

N = 50


def en_attente(file: str) -> int:
    files = get("/api/etat")["files"]
    return next(f["en_attente"] for f in files if f["file"] == file)


def test_panne_du_service_de_stockage():
    parcelle = nouvelle_parcelle()
    compose("stop", "stockage")
    try:
        # La gateway détecte la panne
        etat = get("/api/etat")
        assert {s["nom"]: s["disponible"] for s in etat["services"]}["stockage"] is False
        r = httpx.get(f"{GATEWAY}/api/mesures/nombre", params={"parcelle": parcelle}, headers=admin(), timeout=5)
        assert r.status_code == 503 or r.headers.get("X-Mode-Degrade") == "oui"

        # Les capteurs continuent d'envoyer : les messages s'accumulent dans la file
        publier(*[mesure(parcelle, "humidite_sol", 1.0 if i == 0 else 50) for i in range(N)])
        attendre(lambda: en_attente("stockage.mesures") >= N, delai=15)

        # Le service d'alertes, indépendant, fonctionne toujours
        alertes = attendre(lambda: get("/api/alertes", parcelle=parcelle))
        assert alertes[0]["niveau"] == "trop_bas"
    finally:
        compose("start", "stockage")

    # Rattrapage : les N mesures sont stockées, aucune perte
    attendre(lambda: nombre_mesures(parcelle) == N, delai=60)


def test_panne_de_la_base_de_donnees():
    parcelle = nouvelle_parcelle()
    compose("stop", "postgres")
    try:
        publier(*[mesure(parcelle) for _ in range(N)])
        # Le stockage ne peut pas écrire : les messages restent dans RabbitMQ
        attendre(lambda: en_attente("stockage.mesures") >= 1, delai=15)
        r = httpx.get(f"{GATEWAY}/api/mesures/nombre", params={"parcelle": parcelle}, headers=admin(), timeout=10)
        assert r.status_code == 503 or r.headers.get("X-Mode-Degrade") == "oui"
    finally:
        compose("start", "postgres")
    attendre(lambda: nombre_mesures(parcelle) == N, delai=90)
