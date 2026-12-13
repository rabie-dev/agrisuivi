"""
Accès à la base PostgreSQL du service de stockage.

Ce service est le SEUL à lire/écrire dans la base « mesures_db »
(principe « une base par service » des microservices).
"""
import os
import threading
from contextlib import contextmanager

import psycopg2
import psycopg2.extras

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://agri:agri@localhost:5432/mesures_db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS mesures (
    id          UUID PRIMARY KEY,
    parcelle    TEXT NOT NULL,
    capteur     TEXT NOT NULL,
    valeur      DOUBLE PRECISION NOT NULL,
    unite       TEXT NOT NULL,
    horodatage  TIMESTAMPTZ NOT NULL,
    recu_le     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_mesures_parcelle_capteur
    ON mesures (parcelle, capteur, horodatage DESC);
"""


# Une connexion par thread, réutilisée entre les requêtes (ouvrir une connexion coûte cher).
_local = threading.local()


def _obtenir_connexion():
    conn = getattr(_local, "conn", None)
    if conn is None or conn.closed:
        conn = psycopg2.connect(DATABASE_URL, connect_timeout=3)
        _local.conn = conn
    return conn


@contextmanager
def connexion():
    """Fournit un curseur dans une transaction (commit si tout va bien, rollback sinon).
    Si la base est tombée, la connexion est jetée : la suivante sera recréée."""
    conn = _obtenir_connexion()
    try:
        with conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                yield cur
    except (psycopg2.OperationalError, psycopg2.InterfaceError):
        conn.close()
        _local.conn = None
        raise


def creer_base_si_absente():
    """Crée la base de ce service si elle n'existe pas encore.
    Utile quand le volume PostgreSQL vient d'une ancienne version du projet :
    le script infra/postgres/init.sql n'est alors pas rejoué."""
    from urllib.parse import urlparse
    nom_base = urlparse(DATABASE_URL).path.lstrip("/")
    conn = psycopg2.connect(DATABASE_URL.rsplit("/", 1)[0] + "/postgres", connect_timeout=3)
    conn.autocommit = True  # CREATE DATABASE est interdit dans une transaction
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (nom_base,))
            if cur.fetchone() is None:
                cur.execute(f'CREATE DATABASE "{nom_base}"')
                print(f"[base] base {nom_base} créée", flush=True)
    finally:
        conn.close()


def initialiser():
    creer_base_si_absente()
    with connexion() as cur:
        cur.execute(SCHEMA)


def inserer_mesures(mesures: list[dict]) -> int:
    """Insère un lot de mesures. ON CONFLICT DO NOTHING rend l'insertion idempotente :
    si RabbitMQ redélivre un message déjà stocké, il n'est pas dupliqué."""
    with connexion() as cur:
        psycopg2.extras.execute_values(
            cur,
            """INSERT INTO mesures (id, parcelle, capteur, valeur, unite, horodatage)
               VALUES %s ON CONFLICT (id) DO NOTHING""",
            [(m["id"], m["parcelle"], m["capteur"], m["valeur"], m["unite"], m["horodatage"]) for m in mesures],
        )
        return cur.rowcount


def lister_mesures(parcelle: str | None, capteur: str | None, limite: int, debut=None, fin=None) -> list[dict]:
    conditions, params = [], []
    if parcelle:
        conditions.append("parcelle = %s")
        params.append(parcelle)
    if capteur:
        conditions.append("capteur = %s")
        params.append(capteur)
    if debut:
        conditions.append("horodatage >= %s")
        params.append(debut)
    if fin:
        conditions.append("horodatage <= %s")
        params.append(fin)
    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    with connexion() as cur:
        cur.execute(
            f"SELECT id::text, parcelle, capteur, valeur, unite, horodatage FROM mesures {where} "
            "ORDER BY horodatage DESC LIMIT %s",
            params + [limite],
        )
        return cur.fetchall()


def dernieres_valeurs(parcelles: list[str] | None = None) -> list[dict]:
    """Dernière valeur de chaque capteur de chaque parcelle (éventuellement limité à certaines parcelles)."""
    filtre = "WHERE parcelle = ANY(%s)" if parcelles is not None else ""
    with connexion() as cur:
        cur.execute(
            f"""SELECT DISTINCT ON (parcelle, capteur)
                      parcelle, capteur, valeur, unite, horodatage
               FROM mesures {filtre} ORDER BY parcelle, capteur, horodatage DESC""",
            [parcelles] if parcelles is not None else [],
        )
        return cur.fetchall()


def lister_parcelles() -> list[str]:
    with connexion() as cur:
        cur.execute("SELECT DISTINCT parcelle FROM mesures ORDER BY parcelle")
        return [ligne["parcelle"] for ligne in cur.fetchall()]


def compter_mesures(parcelle: str | None = None) -> int:
    with connexion() as cur:
        if parcelle:
            cur.execute("SELECT count(*) AS n FROM mesures WHERE parcelle = %s", [parcelle])
        else:
            cur.execute("SELECT count(*) AS n FROM mesures")
        return cur.fetchone()["n"]


def ping() -> bool:
    try:
        with connexion() as cur:
            cur.execute("SELECT 1")
        return True
    except psycopg2.Error:
        return False
