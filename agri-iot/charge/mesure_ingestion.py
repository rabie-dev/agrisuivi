"""
Mesure du DÉBIT D'INGESTION : combien de mesures par seconde la chaîne
RabbitMQ -> service de stockage -> PostgreSQL peut-elle absorber ?

Principe : on publie N mesures d'un coup (rafale), puis on chronomètre
le temps nécessaire pour qu'elles soient toutes stockées en base.

    python charge/mesure_ingestion.py 1000 5000 10000
Résultats écrits dans charge/resultats/ingestion.csv
"""
import csv
import json
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pika

GATEWAY = "http://localhost:8080"
RABBITMQ_URL = "amqp://agri:agri@localhost:5672/"
SORTIE = Path(__file__).parent / "resultats" / "ingestion.csv"


def entete_admin() -> dict:
    r = httpx.post(f"{GATEWAY}/api/auth/connexion", json={"email": "admin@agri.local", "mot_de_passe": "admin123"})
    return {"Authorization": f"Bearer {r.json()['jeton']}"}


def rafale(n: int) -> dict:
    parcelle = "CHARGE-" + uuid.uuid4().hex[:6]
    connexion = pika.BlockingConnection(pika.URLParameters(RABBITMQ_URL))
    canal = connexion.channel()
    props = pika.BasicProperties(delivery_mode=2, content_type="application/json")

    debut = time.perf_counter()
    for i in range(n):
        m = {"id": str(uuid.uuid4()), "parcelle": parcelle, "capteur": "temperature", "valeur": 20 + i % 10,
             "unite": "°C", "horodatage": datetime.now(timezone.utc).isoformat()}
        canal.basic_publish("mesures", "", json.dumps(m), props)
    connexion.close()
    duree_publication = time.perf_counter() - debut

    while True:
        stockees = httpx.get(f"{GATEWAY}/api/mesures/nombre", params={"parcelle": parcelle},
                             headers=ENTETE, timeout=10).json()["nombre"]
        if stockees >= n:
            break
        time.sleep(0.2)
    duree_totale = time.perf_counter() - debut
    return {
        "messages": n,
        "publication_s": round(duree_publication, 2),
        "total_s": round(duree_totale, 2),
        "debit_msg_par_s": round(n / duree_totale),
    }


if __name__ == "__main__":
    ENTETE = entete_admin()
    tailles = [int(x) for x in sys.argv[1:]] or [1000, 5000, 10000]
    resultats = []
    for n in tailles:
        r = rafale(n)
        print(r, flush=True)
        resultats.append(r)
    SORTIE.parent.mkdir(exist_ok=True)
    with SORTIE.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(resultats[0]))
        w.writeheader()
        w.writerows(resultats)
    print(f"Résultats écrits dans {SORTIE}")
