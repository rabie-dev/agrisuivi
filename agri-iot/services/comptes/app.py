"""
Service COMPTES (FastAPI) : utilisateurs, authentification et parcelles.

- Inscription / connexion (remise d'un jeton JWT).
- Profil de l'utilisateur connecté.
- Gestion des parcelles (créer, modifier, supprimer) et des capteurs installés.
- Administration des comptes (rôle « admin »).

L'identité de l'appelant est transmise par la gateway dans les en-têtes
« X-Utilisateur-Id » et « X-Utilisateur-Role » (la gateway a déjà vérifié le jeton).
Ce service n'est pas exposé directement au navigateur.

Documentation interactive : http://localhost:8003/docs
"""
import time
from contextlib import asynccontextmanager
from typing import Literal

import psycopg2
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from prometheus_client import Histogram, make_asgi_app
from pydantic import BaseModel, Field, field_validator

import base
import securite

LATENCE = Histogram("http_requete_duree_secondes", "Durée des requêtes HTTP", ["service", "route"])
CAPTEURS = {"humidite_sol", "temperature", "humidite_air"}


# ---------------- Modèles (validation des données reçues) ----------------
class Inscription(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+$", max_length=120)
    nom: str = Field(min_length=2, max_length=80)
    mot_de_passe: str = Field(min_length=6, max_length=100)


class Connexion(BaseModel):
    email: str
    mot_de_passe: str


class ModifProfil(BaseModel):
    nom: str | None = Field(None, min_length=2, max_length=80)
    mot_de_passe_actuel: str | None = None
    nouveau_mot_de_passe: str | None = Field(None, min_length=6, max_length=100)


class Parcelle(BaseModel):
    nom: str = Field(min_length=1, max_length=80)
    culture: str = Field("", max_length=80)
    surface_ha: float = Field(1, gt=0, le=10000)
    capteurs: list[str] = Field(min_length=1)

    @field_validator("capteurs")
    @classmethod
    def capteurs_connus(cls, v):
        inconnus = set(v) - CAPTEURS
        if inconnus:
            raise ValueError(f"capteurs inconnus : {', '.join(sorted(inconnus))}")
        return sorted(set(v))


class NouvelleParcelle(Parcelle):
    code: str = Field(pattern=r"^[A-Za-z0-9_-]{1,20}$")  # identifiant envoyé par les capteurs


class MessageContact(BaseModel):
    nom: str = Field(min_length=2, max_length=80)
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+$", max_length=120)
    sujet: str = Field(min_length=2, max_length=120)
    message: str = Field(min_length=10, max_length=3000)


class ChangementRole(BaseModel):
    role: Literal["agriculteur", "admin"]


# ---------------- Identité transmise par la gateway ----------------
def identite(x_utilisateur_id: int | None = Header(None), x_utilisateur_role: str | None = Header(None)) -> dict:
    if x_utilisateur_id is None:
        raise HTTPException(401, "authentification requise")
    return {"id": x_utilisateur_id, "role": x_utilisateur_role or "agriculteur"}


def admin(moi: dict = Depends(identite)) -> dict:
    if moi["role"] != "admin":
        raise HTTPException(403, "réservé aux administrateurs")
    return moi


def public(u: dict) -> dict:
    """Retire le hachage du mot de passe avant d'envoyer un utilisateur."""
    return {k: v for k, v in u.items() if k != "mot_de_passe"}


# ---------------- Démarrage : schéma + comptes de démonstration ----------------
def donnees_de_demo():
    if base.lister_utilisateurs():
        return
    base.creer_utilisateur("admin@agri.local", "Administrateur", securite.hacher("admin123"), "admin")
    demo = base.creer_utilisateur("demo@agri.local", "Ferme de démonstration", securite.hacher("demo123"))
    tous = ["humidite_sol", "temperature", "humidite_air"]
    for code, nom, culture, surface in [("P1", "Champ nord", "Blé", 4.5), ("P2", "Champ sud", "Maïs", 3.2), ("P3", "Serre", "Tomates", 0.8)]:
        base.creer_parcelle({"code": code, "nom": nom, "culture": culture, "surface_ha": surface, "capteurs": tous}, demo["id"])
    print("[comptes] comptes de démonstration créés (admin@agri.local / demo@agri.local)", flush=True)


@asynccontextmanager
async def cycle_de_vie(_app: FastAPI):
    for _ in range(30):
        try:
            base.initialiser()
            donnees_de_demo()
            break
        except psycopg2.Error:
            print("[comptes] base pas encore prête, nouvel essai dans 2 s", flush=True)
            time.sleep(2)
    else:
        raise RuntimeError("PostgreSQL injoignable")
    yield


app = FastAPI(title="Service comptes et parcelles", lifespan=cycle_de_vie)
app.mount("/metrics", make_asgi_app())


@app.middleware("http")
async def mesurer_latence(request: Request, call_next):
    debut = time.perf_counter()
    reponse = await call_next(request)
    route = request.scope.get("route")
    LATENCE.labels("comptes", route.path if route else "autre").observe(time.perf_counter() - debut)
    return reponse


@app.exception_handler(psycopg2.Error)
async def base_indisponible(_request: Request, erreur: psycopg2.Error):
    return JSONResponse(status_code=503, content={"erreur": f"base de données indisponible ({erreur.__class__.__name__})"})


@app.get("/sante")
def sante():
    ok = base.ping()
    return JSONResponse(status_code=200 if ok else 503, content={"service": "comptes", "base": ok})


# ---------------- Authentification ----------------
@app.post("/inscription", status_code=201)
def inscription(donnees: Inscription):
    if base.utilisateur_par_email(donnees.email.lower()):
        raise HTTPException(409, "un compte existe déjà avec cet email")
    u = base.creer_utilisateur(donnees.email.lower(), donnees.nom, securite.hacher(donnees.mot_de_passe))
    return public(u)


@app.post("/connexion")
def connexion(donnees: Connexion):
    u = base.utilisateur_par_email(donnees.email.lower())
    if not u or not securite.verifier(donnees.mot_de_passe, u["mot_de_passe"]):
        raise HTTPException(401, "email ou mot de passe incorrect")
    return {"jeton": securite.creer_jeton(u), "utilisateur": public(u)}


# ---------------- Profil ----------------
@app.get("/moi")
def moi(ident: dict = Depends(identite)):
    u = base.utilisateur_par_id(ident["id"])
    if not u:
        raise HTTPException(404, "compte introuvable")
    return public(u)


@app.put("/moi")
def modifier_moi(modif: ModifProfil, ident: dict = Depends(identite)):
    u = base.utilisateur_par_id(ident["id"])
    if not u:
        raise HTTPException(404, "compte introuvable")
    champs = {}
    if modif.nom:
        champs["nom"] = modif.nom
    if modif.nouveau_mot_de_passe:
        if not modif.mot_de_passe_actuel or not securite.verifier(modif.mot_de_passe_actuel, u["mot_de_passe"]):
            raise HTTPException(400, "mot de passe actuel incorrect")
        champs["mot_de_passe"] = securite.hacher(modif.nouveau_mot_de_passe)
    return base.modifier_utilisateur(ident["id"], champs)


# ---------------- Parcelles ----------------
def parcelle_autorisee(pid: int, ident: dict) -> dict:
    p = base.parcelle_par_id(pid)
    if not p:
        raise HTTPException(404, "parcelle introuvable")
    if ident["role"] != "admin" and p["proprietaire_id"] != ident["id"]:
        raise HTTPException(403, "cette parcelle ne vous appartient pas")
    return p


@app.get("/parcelles")
def lister_parcelles(ident: dict = Depends(identite)):
    """Un agriculteur voit ses parcelles, un administrateur les voit toutes."""
    return base.lister_parcelles(None if ident["role"] == "admin" else ident["id"])


@app.post("/parcelles", status_code=201)
def creer_parcelle(donnees: NouvelleParcelle, ident: dict = Depends(identite)):
    try:
        return base.creer_parcelle({**donnees.model_dump(), "code": donnees.code.upper()}, ident["id"])
    except psycopg2.errors.UniqueViolation:
        raise HTTPException(409, f"le code {donnees.code.upper()} est déjà utilisé")


@app.get("/parcelles/{pid}")
def lire_parcelle(pid: int, ident: dict = Depends(identite)):
    return parcelle_autorisee(pid, ident)


@app.put("/parcelles/{pid}")
def modifier_parcelle(pid: int, donnees: Parcelle, ident: dict = Depends(identite)):
    parcelle_autorisee(pid, ident)
    return base.modifier_parcelle(pid, donnees.model_dump())


@app.delete("/parcelles/{pid}", status_code=204)
def supprimer_parcelle(pid: int, ident: dict = Depends(identite)):
    parcelle_autorisee(pid, ident)
    base.supprimer_parcelle(pid)


# ---------------- Usage interne (simulateur) ----------------
@app.get("/interne/parcelles")
def toutes_les_parcelles():
    """Liste minimale utilisée par le simulateur pour savoir quels capteurs simuler.
    Non relayée par la gateway : accessible seulement sur le réseau interne Docker."""
    return [{"code": p["code"], "capteurs": p["capteurs"]} for p in base.lister_parcelles()]


# ---------------- Administration ----------------
@app.get("/utilisateurs")
def lister_utilisateurs(_: dict = Depends(admin)):
    return base.lister_utilisateurs()


@app.put("/utilisateurs/{uid}/role")
def changer_role(uid: int, changement: ChangementRole, moi: dict = Depends(admin)):
    if uid == moi["id"]:
        raise HTTPException(400, "vous ne pouvez pas modifier votre propre rôle")
    u = base.modifier_utilisateur(uid, {"role": changement.role})
    if not u:
        raise HTTPException(404, "compte introuvable")
    return u


@app.delete("/utilisateurs/{uid}", status_code=204)
def supprimer_utilisateur(uid: int, moi: dict = Depends(admin)):
    if uid == moi["id"]:
        raise HTTPException(400, "vous ne pouvez pas supprimer votre propre compte")
    if not base.supprimer_utilisateur(uid):
        raise HTTPException(404, "compte introuvable")


# ---------------- Formulaire de contact (site vitrine) ----------------
@app.post("/contact", status_code=201)
def contact(m: MessageContact):
    """Public : enregistre un message envoyé depuis la page Contact."""
    base.creer_message(m.model_dump())
    return {"statut": "message reçu"}


@app.get("/messages")
def messages(_: dict = Depends(admin)):
    return base.lister_messages()


@app.put("/messages/{mid}/lu")
def message_lu(mid: int, _: dict = Depends(admin)):
    m = base.marquer_message_lu(mid)
    if not m:
        raise HTTPException(404, "message introuvable")
    return m
