"""
Consommateur RabbitMQ du service de stockage.

- La file « stockage.mesures » est DURABLE : si ce service est arrêté,
  RabbitMQ conserve les messages et les livrera au redémarrage.
- L'acquittement (ack) n'est envoyé qu'APRÈS l'écriture en base :
  si la base est en panne, le message est remis dans la file (nack)
  et sera retraité plus tard. Aucune mesure n'est perdue.
"""
import os
import threading
import time

import pika
from prometheus_client import Counter
from pydantic import ValidationError

import base
from modele import Mesure

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://agri:agri@localhost:5672/")
EXCHANGE = "mesures"
FILE = "stockage.mesures"
PREFETCH = int(os.getenv("PREFETCH", "50"))  # nb de messages non acquittés autorisés

MESURES_STOCKEES = Counter("stockage_mesures_stockees_total", "Mesures écrites en base")
MESURES_INVALIDES = Counter("stockage_mesures_invalides_total", "Messages rejetés (format invalide)")
ERREURS_BASE = Counter("stockage_erreurs_base_total", "Échecs d'écriture en base (message remis en file)")

# État partagé avec l'API (affiché par /sante)
etat = {"rabbitmq_connecte": False}


def traiter_message(canal, methode, _proprietes, corps):
    try:
        mesure = Mesure.model_validate_json(corps)
    except ValidationError:
        # Message mal formé : on le rejette définitivement (le remettre en file bouclerait à l'infini)
        MESURES_INVALIDES.inc()
        canal.basic_reject(methode.delivery_tag, requeue=False)
        return
    try:
        base.inserer_mesures([mesure.model_dump(mode="json")])
        canal.basic_ack(methode.delivery_tag)
        MESURES_STOCKEES.inc()
    except Exception as erreur:  # base indisponible
        ERREURS_BASE.inc()
        print(f"[stockage] écriture impossible ({erreur.__class__.__name__}), message remis en file", flush=True)
        canal.basic_nack(methode.delivery_tag, requeue=True)
        time.sleep(2)  # on laisse à la base le temps de revenir


def boucle_consommation():
    """Boucle infinie : (re)connexion à RabbitMQ puis consommation."""
    while True:
        try:
            parametres = pika.URLParameters(RABBITMQ_URL)
            parametres.heartbeat = 30
            connexion = pika.BlockingConnection(parametres)
            canal = connexion.channel()
            canal.exchange_declare(exchange=EXCHANGE, exchange_type="fanout", durable=True)
            canal.queue_declare(queue=FILE, durable=True)
            canal.queue_bind(queue=FILE, exchange=EXCHANGE)
            canal.basic_qos(prefetch_count=PREFETCH)
            canal.basic_consume(queue=FILE, on_message_callback=traiter_message)
            etat["rabbitmq_connecte"] = True
            print(f"[stockage] à l'écoute de la file {FILE}", flush=True)
            canal.start_consuming()
        except pika.exceptions.AMQPError as erreur:
            etat["rabbitmq_connecte"] = False
            print(f"[stockage] RabbitMQ indisponible ({erreur.__class__.__name__}), nouvel essai dans 3 s", flush=True)
            time.sleep(3)


def demarrer():
    threading.Thread(target=boucle_consommation, daemon=True, name="consommateur").start()
