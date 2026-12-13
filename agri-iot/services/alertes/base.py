"""
Accès à la base PostgreSQL du service d'alertes (« alertes_db »).
Base séparée de celle du stockage : chaque service possède ses propres données.
"""
import os
import threading
from contextlib import contextmanager

import psycopg2
import psycopg2.extras

from regles import SEUILS_PAR_DEFAUT

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://agri:agri@localhost:5432/alertes_db")

SCHEMA = """
-- Mise à jour depuis la première version du projet (seuils sans colonne parcelle,
-- alertes sans acquittement) : on adapte les tables existantes.
DO $$ BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'seuils')
       AND NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name = 'seuils' AND column_name = 'parcelle') THEN
        DROP TABLE seuils;
    END IF;
END $$;
ALTER TABLE IF EXISTS alertes ADD COLUMN IF NOT EXISTS acquittee BOOLEAN NOT NULL DEFAULT false;
ALTER TABLE IF EXISTS alertes ADD COLUMN IF NOT EXISTS acquittee_par TEXT;
ALTER TABLE IF EXISTS alertes ADD COLUMN IF NOT EXISTS acquittee_le TIMESTAMPTZ;

-- parcelle = '*' : seuil par défaut, sinon seuil personnalisé d'une parcelle
CREATE TABLE IF NOT EXISTS seuils (
    parcelle TEXT NOT NULL DEFAULT '*',
    capteur  TEXT NOT NULL,
    min      DOUBLE PRECISION NOT NULL,
    max      DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (parcelle, capteur)
);
CREATE TABLE IF NOT EXISTS alertes (
    id          SERIAL PRIMARY KEY,
    mesure_id   UUID UNIQUE NOT NULL,
    parcelle    TEXT NOT NULL,
    capteur     TEXT NOT NULL,
    valeur      DOUBLE PRECISION NOT NULL,
    niveau      TEXT NOT NULL,          -- 'trop_bas' ou 'trop_haut'
    seuil_min   DOUBLE PRECISION NOT NULL,
    seuil_max   DOUBLE PRECISION NOT NULL,
    horodatage  TIMESTAMPTZ NOT NULL,
    acquittee      BOOLEAN NOT NULL DEFAULT false,  -- l'agriculteur a pris connaissance de l'alerte
    acquittee_par  TEXT,
    acquittee_le   TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_alertes_parcelle ON alertes (parcelle, horodatage DESC);
"""

_local = threading.local()


def _obtenir_connexion():
    conn = getattr(_local, "conn", None)
    if conn is None or conn.closed:
        conn = psycopg2.connect(DATABASE_URL, connect_timeout=3)
        _local.conn = conn
    return conn


@contextmanager
def connexion():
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
        for capteur, s in SEUILS_PAR_DEFAUT.items():
            cur.execute(
                "INSERT INTO seuils (parcelle, capteur, min, max) VALUES ('*', %s, %s, %s) ON CONFLICT DO NOTHING",
                (capteur, s["min"], s["max"]),
            )


def lire_seuils() -> dict:
    """Tous les seuils, sous la forme {(parcelle, capteur): {"min":…, "max":…}}."""
    with connexion() as cur:
        cur.execute("SELECT parcelle, capteur, min, max FROM seuils")
        return {(l["parcelle"], l["capteur"]): {"min": l["min"], "max": l["max"]} for l in cur.fetchall()}


def modifier_seuil(parcelle: str, capteur: str, minimum: float, maximum: float):
    with connexion() as cur:
        cur.execute(
            """INSERT INTO seuils (parcelle, capteur, min, max) VALUES (%s, %s, %s, %s)
               ON CONFLICT (parcelle, capteur) DO UPDATE SET min = EXCLUDED.min, max = EXCLUDED.max""",
            (parcelle, capteur, minimum, maximum),
        )


def supprimer_seuil(parcelle: str, capteur: str):
    with connexion() as cur:
        cur.execute("DELETE FROM seuils WHERE parcelle = %s AND capteur = %s", (parcelle, capteur))


def enregistrer_alerte(a: dict):
    with connexion() as cur:
        cur.execute(
            """INSERT INTO alertes (mesure_id, parcelle, capteur, valeur, niveau, seuil_min, seuil_max, horodatage)
               VALUES (%(mesure_id)s, %(parcelle)s, %(capteur)s, %(valeur)s, %(niveau)s,
                       %(seuil_min)s, %(seuil_max)s, %(horodatage)s)
               ON CONFLICT (mesure_id) DO NOTHING""",
            a,
        )


def lister_alertes(parcelles: list[str] | None = None, capteur: str | None = None, niveau: str | None = None,
                   statut: str | None = None, debut=None, fin=None, limite: int = 50) -> list[dict]:
    """Alertes filtrées. statut : 'a_traiter' (non acquittées) ou 'acquittees'."""
    conditions, params = [], []
    if parcelles is not None:
        conditions.append("parcelle = ANY(%s)")
        params.append(parcelles)
    if capteur:
        conditions.append("capteur = %s")
        params.append(capteur)
    if niveau:
        conditions.append("niveau = %s")
        params.append(niveau)
    if statut == "a_traiter":
        conditions.append("NOT acquittee")
    elif statut == "acquittees":
        conditions.append("acquittee")
    if debut:
        conditions.append("horodatage >= %s")
        params.append(debut)
    if fin:
        conditions.append("horodatage <= %s")
        params.append(fin)
    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    with connexion() as cur:
        cur.execute(f"SELECT * FROM alertes {where} ORDER BY horodatage DESC LIMIT %s", params + [limite])
        return cur.fetchall()


def alerte_par_id(aid: int) -> dict | None:
    with connexion() as cur:
        cur.execute("SELECT * FROM alertes WHERE id = %s", (aid,))
        return cur.fetchone()


def acquitter(aid: int, par: str) -> dict | None:
    with connexion() as cur:
        cur.execute(
            "UPDATE alertes SET acquittee = true, acquittee_par = %s, acquittee_le = now() WHERE id = %s RETURNING *",
            (par, aid),
        )
        return cur.fetchone()


def ping() -> bool:
    try:
        with connexion() as cur:
            cur.execute("SELECT 1")
        return True
    except psycopg2.Error:
        return False
