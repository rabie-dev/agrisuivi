"""
Outils communs aux tests d'intégration.

Ces tests s'exécutent contre la plateforme RÉELLEMENT lancée :
    docker compose up -d --build
    pytest tests/integration
"""
import json
import os
import subprocess
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import httpx
import pika
import pytest

GATEWAY = os.getenv("GATEWAY_URL", "http://localhost:8080")
RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://agri:agri@localhost:5672/")
RACINE = Path(__file__).resolve().parents[2]  # dossier contenant docker-compose.yml


def nouvelle_parcelle() -> str:
    """Nom de parcelle unique, pour que les tests ne se gênent pas entre eux."""
    return "TEST-" + uuid.uuid4().hex[:8]


def mesure(parcelle: str, capteur: str = "temperature", valeur: float = 20.0, id_: str | None = None) -> dict:
    unites = {"temperature": "°C", "humidite_sol": "%", "humidite_air": "%"}
    return {
        "id": id_ or str(uuid.uuid4()),
        "parcelle": parcelle,
        "capteur": capteur,
        "valeur": valeur,
        "unite": unites[capteur],
        "horodatage": datetime.now(timezone.utc).isoformat(),
    }


def publier(*messages, brut: bytes | None = None):
    """Publie des messages dans l'exchange « mesures », comme le ferait un capteur."""
    connexion = pika.BlockingConnection(pika.URLParameters(RABBITMQ_URL))
    canal = connexion.channel()
    canal.confirm_delivery()
    props = pika.BasicProperties(delivery_mode=2, content_type="application/json")
    if brut is not None:
        canal.basic_publish("mesures", "", brut, props)
    for m in messages:
        canal.basic_publish("mesures", "", json.dumps(m), props)
    connexion.close()


def attendre(condition, delai: float = 20, pas: float = 0.5):
    """Réessaie `condition()` jusqu'à ce qu'elle renvoie une valeur vraie (ou échec au bout du délai)."""
    fin = time.time() + delai
    dernier = None
    while time.time() < fin:
        try:
            dernier = condition()
            if dernier:
                return dernier
        except (httpx.HTTPError, ValueError, KeyError):
            pass
        time.sleep(pas)
    raise AssertionError(f"condition non atteinte en {delai} s (dernière valeur : {dernier!r})")


def compose(*args):
    """Lance une commande docker compose (utilisé pour simuler les pannes)."""
    subprocess.run(["docker", "compose", *args], cwd=RACINE, check=True, capture_output=True)


def connexion(email: str, mot_de_passe: str) -> dict:
    """Se connecte et renvoie l'en-tête d'authentification à joindre aux requêtes."""
    r = httpx.post(f"{GATEWAY}/api/auth/connexion", json={"email": email, "mot_de_passe": mot_de_passe}, timeout=5)
    r.raise_for_status()
    return {"Authorization": f"Bearer {r.json()['jeton']}"}


_admin = {}


def admin() -> dict:
    """En-tête du compte administrateur de démonstration (voit toutes les parcelles)."""
    if not _admin:
        _admin.update(connexion("admin@agri.local", "admin123"))
    return _admin


def get(chemin: str, entetes: dict | None = None, **params):
    """GET authentifié (admin par défaut), renvoie le JSON."""
    r = httpx.get(f"{GATEWAY}{chemin}", params=params, headers=entetes or admin(), timeout=10)
    r.raise_for_status()
    return r.json()


def nombre_mesures(parcelle: str) -> int:
    return get("/api/mesures/nombre", parcelle=parcelle)["nombre"]


@pytest.fixture(scope="session", autouse=True)
def plateforme_disponible():
    try:
        httpx.get(f"{GATEWAY}/sante", timeout=3).raise_for_status()
    except httpx.HTTPError:
        pytest.skip("Plateforme non lancée : faites d'abord « docker compose up -d --build »")
