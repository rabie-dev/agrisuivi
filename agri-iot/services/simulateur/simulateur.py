"""
Simulateur de capteurs agricoles.

Chaque parcelle possède 3 capteurs :
  - humidite_sol  (%)
  - temperature   (°C)
  - humidite_air  (%)

Toutes les INTERVALLE secondes, le simulateur génère une mesure par capteur
et la publie dans RabbitMQ (exchange "mesures" de type fanout).

La liste des parcelles et de leurs capteurs vient du service COMPTES (REST),
relue toutes les 30 s : une parcelle créée dans l'application web se met
donc à « émettre » automatiquement. Si le service comptes est en panne,
le simulateur continue avec la dernière liste connue.
Il ne connaît PAS les services qui consomment les mesures : c'est tout
l'intérêt de la messagerie asynchrone (découplage producteur / consommateurs).
"""
import json
import os
import urllib.request
import random
import time
import uuid
from datetime import datetime, timezone

import pika
from prometheus_client import Counter, start_http_server

# ---------- Configuration (variables d'environnement) ----------
RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://agri:agri@localhost:5672/")
EXCHANGE = "mesures"
COMPTES_URL = os.getenv("COMPTES_URL", "http://localhost:8003")
INTERVALLE = float(os.getenv("INTERVALLE", "2"))
RELECTURE_PARCELLES = 30  # secondes

# Unité de chaque type de capteur
UNITES = {"humidite_sol": "%", "temperature": "°C", "humidite_air": "%"}

# Métrique Prometheus : nombre de mesures publiées
MESURES_PUBLIEES = Counter("simulateur_mesures_publiees_total", "Mesures publiées dans RabbitMQ", ["capteur"])
ERREURS_PUBLICATION = Counter("simulateur_erreurs_publication_total", "Échecs de publication")


class Parcelle:
    """État courant (simulé) d'une parcelle. Les valeurs évoluent par petits pas aléatoires."""

    def __init__(self, nom: str, rng: random.Random):
        self.nom = nom
        self.rng = rng
        self.valeurs = {
            "humidite_sol": rng.uniform(35, 60),
            "temperature": rng.uniform(15, 25),
            "humidite_air": rng.uniform(50, 70),
        }
        # La parcelle P3 « s'assèche » doucement pour provoquer des alertes pendant la démo
        self.assechement = 0.4 if nom == "P3" else 0.0
        self.capteurs = list(UNITES)  # capteurs installés (mis à jour depuis le service comptes)

    def mesurer(self) -> dict:
        """Fait évoluer les valeurs et les renvoie (bornées dans des intervalles réalistes)."""
        v = self.valeurs
        v["humidite_sol"] += self.rng.uniform(-1, 1) - self.assechement
        # Température et humidité de l'air reviennent doucement vers une valeur moyenne
        v["temperature"] += self.rng.uniform(-0.5, 0.5) + 0.05 * (20 - v["temperature"])
        v["humidite_air"] += self.rng.uniform(-1.5, 1.5) + 0.05 * (65 - v["humidite_air"])
        # De temps en temps un pic de chaleur (1 % de chance)
        if self.rng.random() < 0.01:
            v["temperature"] += 12
        v["humidite_sol"] = min(max(v["humidite_sol"], 0), 100)
        v["temperature"] = min(max(v["temperature"], -10), 50)
        v["humidite_air"] = min(max(v["humidite_air"], 0), 100)
        # Si la parcelle est trop sèche, on « arrose » (remise à 60 %)
        if v["humidite_sol"] <= 5:
            v["humidite_sol"] = 60
        return {c: v[c] for c in self.capteurs if c in v}


def construire_message(parcelle: str, capteur: str, valeur: float) -> dict:
    """Format JSON commun à tous les services (contrat d'interface)."""
    return {
        "id": str(uuid.uuid4()),  # identifiant unique -> permet l'idempotence côté stockage
        "parcelle": parcelle,
        "capteur": capteur,
        "valeur": round(valeur, 2),
        "unite": UNITES[capteur],
        "horodatage": datetime.now(timezone.utc).isoformat(),
    }


def connecter() -> pika.adapters.blocking_connection.BlockingChannel:
    """Se connecte à RabbitMQ en réessayant tant que le broker n'est pas prêt."""
    while True:
        try:
            connexion = pika.BlockingConnection(pika.URLParameters(RABBITMQ_URL))
            canal = connexion.channel()
            canal.exchange_declare(exchange=EXCHANGE, exchange_type="fanout", durable=True)
            canal.confirm_delivery()  # le broker confirme chaque message reçu
            print("[simulateur] connecté à RabbitMQ", flush=True)
            return canal
        except pika.exceptions.AMQPConnectionError:
            print("[simulateur] RabbitMQ indisponible, nouvel essai dans 3 s", flush=True)
            time.sleep(3)


def publier(canal, message: dict) -> None:
    canal.basic_publish(
        exchange=EXCHANGE,
        routing_key="",
        body=json.dumps(message),
        properties=pika.BasicProperties(
            content_type="application/json",
            delivery_mode=2,  # message persistant : survit à un redémarrage du broker
        ),
    )


def lire_parcelles() -> list[dict] | None:
    """Demande au service comptes la liste des parcelles ; None s'il ne répond pas."""
    try:
        with urllib.request.urlopen(f"{COMPTES_URL}/interne/parcelles", timeout=3) as r:
            return json.loads(r.read())
    except (OSError, ValueError):
        return None


def synchroniser(parcelles: dict, liste: list[dict], rng: random.Random) -> dict:
    """Ajoute les nouvelles parcelles, retire les supprimées, met à jour les capteurs installés."""
    nouvelles = {}
    for p in liste:
        parcelle = parcelles.get(p["code"]) or Parcelle(p["code"], rng)
        parcelle.capteurs = [c for c in p["capteurs"] if c in UNITES]
        nouvelles[p["code"]] = parcelle
    return nouvelles


def main():
    start_http_server(8000)  # expose /metrics pour Prometheus
    rng = random.Random()
    parcelles: dict[str, Parcelle] = {}
    derniere_lecture = 0.0
    canal = connecter()
    print(f"[simulateur] une série de mesures toutes les {INTERVALLE} s", flush=True)
    while True:
        if time.time() - derniere_lecture > RELECTURE_PARCELLES or not parcelles:
            liste = lire_parcelles()
            if liste is not None:
                parcelles = synchroniser(parcelles, liste, rng)
                print(f"[simulateur] parcelles simulées : {', '.join(parcelles) or 'aucune'}", flush=True)
            else:
                print("[simulateur] service comptes indisponible, on garde la dernière liste connue", flush=True)
            derniere_lecture = time.time()
        for parcelle in parcelles.values():
            for capteur, valeur in parcelle.mesurer().items():
                message = construire_message(parcelle.nom, capteur, valeur)
                try:
                    publier(canal, message)
                    MESURES_PUBLIEES.labels(capteur).inc()
                except pika.exceptions.AMQPError:
                    ERREURS_PUBLICATION.inc()
                    print("[simulateur] connexion perdue, reconnexion...", flush=True)
                    canal = connecter()
        time.sleep(INTERVALLE)


if __name__ == "__main__":
    main()
