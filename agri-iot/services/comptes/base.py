"""Base « comptes_db » : utilisateurs et parcelles (seul ce service y accède)."""
import os
import threading
from contextlib import contextmanager

import psycopg2
import psycopg2.extras

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://agri:agri@localhost:5432/comptes_db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS utilisateurs (
    id            SERIAL PRIMARY KEY,
    email         TEXT UNIQUE NOT NULL,
    nom           TEXT NOT NULL,
    mot_de_passe  TEXT NOT NULL,                       -- hachage, jamais en clair
    role          TEXT NOT NULL DEFAULT 'agriculteur', -- 'agriculteur' ou 'admin'
    cree_le       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS parcelles (
    id               SERIAL PRIMARY KEY,
    code             TEXT UNIQUE NOT NULL,             -- identifiant utilisé par les capteurs (ex. P1)
    nom              TEXT NOT NULL,
    culture          TEXT NOT NULL DEFAULT '',
    surface_ha       DOUBLE PRECISION NOT NULL DEFAULT 1,
    capteurs         TEXT[] NOT NULL,                  -- capteurs installés sur la parcelle
    proprietaire_id  INTEGER NOT NULL REFERENCES utilisateurs(id) ON DELETE CASCADE,
    cree_le          TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS messages_contact (
    id       SERIAL PRIMARY KEY,
    nom      TEXT NOT NULL,
    email    TEXT NOT NULL,
    sujet    TEXT NOT NULL,
    message  TEXT NOT NULL,
    lu       BOOLEAN NOT NULL DEFAULT false,
    cree_le  TIMESTAMPTZ NOT NULL DEFAULT now()
);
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


COLONNES_UTILISATEUR = "id, email, nom, role, cree_le"
COLONNES_PARCELLE = """p.id, p.code, p.nom, p.culture, p.surface_ha, p.capteurs,
                       p.proprietaire_id, u.nom AS proprietaire, p.cree_le"""


# ---------------- Utilisateurs ----------------
def creer_utilisateur(email, nom, hachage, role="agriculteur") -> dict:
    with connexion() as cur:
        cur.execute(
            f"INSERT INTO utilisateurs (email, nom, mot_de_passe, role) VALUES (%s, %s, %s, %s) RETURNING {COLONNES_UTILISATEUR}",
            (email, nom, hachage, role),
        )
        return cur.fetchone()


def utilisateur_par_email(email) -> dict | None:
    with connexion() as cur:
        cur.execute("SELECT * FROM utilisateurs WHERE email = %s", (email,))
        return cur.fetchone()


def utilisateur_par_id(uid) -> dict | None:
    with connexion() as cur:
        cur.execute("SELECT * FROM utilisateurs WHERE id = %s", (uid,))
        return cur.fetchone()


def lister_utilisateurs() -> list[dict]:
    with connexion() as cur:
        cur.execute(
            f"""SELECT {COLONNES_UTILISATEUR},
                       (SELECT count(*) FROM parcelles p WHERE p.proprietaire_id = u.id) AS nb_parcelles
                FROM utilisateurs u ORDER BY id"""
        )
        return cur.fetchall()


def modifier_utilisateur(uid, champs: dict) -> dict | None:
    if not champs:
        return utilisateur_par_id(uid)
    affectations = ", ".join(f"{k} = %s" for k in champs)
    with connexion() as cur:
        cur.execute(
            f"UPDATE utilisateurs SET {affectations} WHERE id = %s RETURNING {COLONNES_UTILISATEUR}",
            [*champs.values(), uid],
        )
        return cur.fetchone()


def supprimer_utilisateur(uid) -> bool:
    with connexion() as cur:
        cur.execute("DELETE FROM utilisateurs WHERE id = %s", (uid,))
        return cur.rowcount == 1


# ---------------- Parcelles ----------------
def lister_parcelles(proprietaire_id=None) -> list[dict]:
    with connexion() as cur:
        if proprietaire_id is None:
            cur.execute(f"SELECT {COLONNES_PARCELLE} FROM parcelles p JOIN utilisateurs u ON u.id = p.proprietaire_id ORDER BY p.code")
        else:
            cur.execute(
                f"SELECT {COLONNES_PARCELLE} FROM parcelles p JOIN utilisateurs u ON u.id = p.proprietaire_id "
                "WHERE p.proprietaire_id = %s ORDER BY p.code",
                (proprietaire_id,),
            )
        return cur.fetchall()


def parcelle_par_id(pid) -> dict | None:
    with connexion() as cur:
        cur.execute(f"SELECT {COLONNES_PARCELLE} FROM parcelles p JOIN utilisateurs u ON u.id = p.proprietaire_id WHERE p.id = %s", (pid,))
        return cur.fetchone()


def creer_parcelle(donnees: dict, proprietaire_id: int) -> dict:
    with connexion() as cur:
        cur.execute(
            """INSERT INTO parcelles (code, nom, culture, surface_ha, capteurs, proprietaire_id)
               VALUES (%(code)s, %(nom)s, %(culture)s, %(surface_ha)s, %(capteurs)s, %(proprietaire_id)s) RETURNING id""",
            {**donnees, "proprietaire_id": proprietaire_id},
        )
        pid = cur.fetchone()["id"]
    return parcelle_par_id(pid)


def modifier_parcelle(pid, donnees: dict) -> dict | None:
    with connexion() as cur:
        cur.execute(
            """UPDATE parcelles SET nom = %(nom)s, culture = %(culture)s, surface_ha = %(surface_ha)s,
                      capteurs = %(capteurs)s WHERE id = %(id)s""",
            {**donnees, "id": pid},
        )
    return parcelle_par_id(pid)


def supprimer_parcelle(pid) -> bool:
    with connexion() as cur:
        cur.execute("DELETE FROM parcelles WHERE id = %s", (pid,))
        return cur.rowcount == 1


# ---------------- Messages du formulaire de contact (site vitrine) ----------------
def creer_message(donnees: dict) -> dict:
    with connexion() as cur:
        cur.execute(
            "INSERT INTO messages_contact (nom, email, sujet, message) VALUES (%(nom)s, %(email)s, %(sujet)s, %(message)s) RETURNING *",
            donnees,
        )
        return cur.fetchone()


def lister_messages() -> list[dict]:
    with connexion() as cur:
        cur.execute("SELECT * FROM messages_contact ORDER BY cree_le DESC LIMIT 200")
        return cur.fetchall()


def marquer_message_lu(mid: int) -> dict | None:
    with connexion() as cur:
        cur.execute("UPDATE messages_contact SET lu = true WHERE id = %s RETURNING *", (mid,))
        return cur.fetchone()


def ping() -> bool:
    try:
        with connexion() as cur:
            cur.execute("SELECT 1")
        return True
    except psycopg2.Error:
        return False
