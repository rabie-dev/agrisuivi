"""
Consommateur RabbitMQ du service d'alertes.

Ce service reçoit une COPIE de chaque mesure grâce à sa propre file
« alertes.mesures » (l'exchange fanout duplique les messages vers
toutes les files liées). Il fonctionne donc même si le stockage est en panne.
"""
import os
import threading
import time

import pika
from prometheus_client import Counter
from pydantic import ValidationError

import base
from modele import Mesure
from regles import SEUILS_PAR_DEFAUT, Detecteur

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://agri:agri@localhost:5672/")
EXCHANGE = "mesures"
FILE = "alertes.mesures"

MESURES_ANALYSEES = Counter("alertes_mesures_analysees_total", "Mesures analysées")
ALERTES_CREEES = Counter("alertes_creees_total", "Alertes déclenchées", ["capteur", "niveau"])

etat = {"rabbitmq_connecte": False}
detecteur = Detecteur()
# Copie en mémoire des seuils {(parcelle, capteur): {...}}, parcelle '*' = défaut.
# Mise à jour à chaque modification via l'API (évite une requête SQL par mesure).
seuils = {("*", k): dict(v) for k, v in SEUILS_PAR_DEFAUT.items()}


def seuil_pour(parcelle: str, capteur: str) -> dict:
    """Seuil personnalisé de la parcelle s'il existe, sinon le seuil par défaut."""
    return seuils.get((parcelle, capteur)) or seuils[("*", capteur)]


def traiter_message(canal, methode, _proprietes, corps):
    try:
        mesure = Mesure.model_validate_json(corps)
    except ValidationError:
        canal.basic_reject(methode.delivery_tag, requeue=False)
        return
    MESURES_ANALYSEES.inc()
    seuil = seuil_pour(mesure.parcelle, mesure.capteur)
    niveau = detecteur.analyser(mesure.parcelle, mesure.capteur, mesure.valeur, seuil)
    if niveau:
        try:
            base.enregistrer_alerte({
                "mesure_id": str(mesure.id),
                "parcelle": mesure.parcelle,
                "capteur": mesure.capteur,
                "valeur": mesure.valeur,
                "niveau": niveau,
                "seuil_min": seuil["min"],
                "seuil_max": seuil["max"],
                "horodatage": mesure.horodatage,
            })
            ALERTES_CREEES.labels(mesure.capteur, niveau).inc()
            print(f"[alertes] ALERTE {mesure.parcelle} {mesure.capteur}={mesure.valeur} ({niveau})", flush=True)
        except Exception as erreur:
            # On oublie l'état pour que l'alerte soit recréée quand le message reviendra
            detecteur.etats.pop((mesure.parcelle, mesure.capteur), None)
            print(f"[alertes] base indisponible ({erreur.__class__.__name__}), message remis en file", flush=True)
            canal.basic_nack(methode.delivery_tag, requeue=True)
            time.sleep(2)
            return
    canal.basic_ack(methode.delivery_tag)


def boucle_consommation():
    while True:
        try:
            parametres = pika.URLParameters(RABBITMQ_URL)
            parametres.heartbeat = 30
            connexion = pika.BlockingConnection(parametres)
            canal = connexion.channel()
            canal.exchange_declare(exchange=EXCHANGE, exchange_type="fanout", durable=True)
            canal.queue_declare(queue=FILE, durable=True)
            canal.queue_bind(queue=FILE, exchange=EXCHANGE)
            canal.basic_qos(prefetch_count=50)
            canal.basic_consume(queue=FILE, on_message_callback=traiter_message)
            etat["rabbitmq_connecte"] = True
            print(f"[alertes] à l'écoute de la file {FILE}", flush=True)
            canal.start_consuming()
        except pika.exceptions.AMQPError as erreur:
            etat["rabbitmq_connecte"] = False
            print(f"[alertes] RabbitMQ indisponible ({erreur.__class__.__name__}), nouvel essai dans 3 s", flush=True)
            time.sleep(3)


def demarrer():
    threading.Thread(target=boucle_consommation, daemon=True, name="consommateur").start()
