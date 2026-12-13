"""
Service d'ALERTES (FastAPI).

Rôle :
  1. analyser chaque mesure reçue de RabbitMQ et déclencher une alerte
     si elle sort des seuils configurés ;
  2. exposer une API REST pour consulter les alertes et modifier les seuils.

Documentation interactive : http://localhost:8002/docs
"""
import time
from datetime import datetime
from typing import Literal
from urllib.parse import unquote
from contextlib import asynccontextmanager

import psycopg2
from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from prometheus_client import Histogram, make_asgi_app
from pydantic import BaseModel, model_validator

import base
import consommateur
from modele import Capteur

LATENCE = Histogram("http_requete_duree_secondes", "Durée des requêtes HTTP", ["service", "route"])


class Seuil(BaseModel):
    min: float
    max: float

    @model_validator(mode="after")
    def verifier_ordre(self):
        if self.min >= self.max:
            raise ValueError("min doit être strictement inférieur à max")
        return self


@asynccontextmanager
async def cycle_de_vie(_app: FastAPI):
    for _ in range(30):
        try:
            base.initialiser()
            consommateur.seuils.update(base.lire_seuils())
            break
        except Exception:
            print("[alertes] base pas encore prête, nouvel essai dans 2 s", flush=True)
            time.sleep(2)
    else:
        raise RuntimeError("PostgreSQL injoignable")
    consommateur.demarrer()
    yield


app = FastAPI(title="Service d'alertes", lifespan=cycle_de_vie)
app.mount("/metrics", make_asgi_app())


@app.middleware("http")
async def mesurer_latence(request: Request, call_next):
    debut = time.perf_counter()
    reponse = await call_next(request)
    route = request.scope.get("route")
    LATENCE.labels("alertes", route.path if route else "autre").observe(time.perf_counter() - debut)
    return reponse


@app.exception_handler(psycopg2.Error)
async def base_indisponible(_request: Request, erreur: psycopg2.Error):
    return JSONResponse(status_code=503, content={"erreur": f"base de données indisponible ({erreur.__class__.__name__})"})


@app.get("/sante")
def sante():
    base_ok = base.ping()
    corps = {"service": "alertes", "base": base_ok, "rabbitmq": consommateur.etat["rabbitmq_connecte"]}
    return JSONResponse(status_code=200 if base_ok else 503, content=corps)


# ---------------- Seuils ----------------
# Le code de parcelle « defaut » désigne les seuils par défaut (utilisés quand une
# parcelle n'a pas de seuil personnalisé).
def cle_parcelle(parcelle: str) -> str:
    return "*" if parcelle == "defaut" else parcelle


@app.get("/seuils")
def lire_seuils(parcelle: str = "defaut"):
    """Seuils effectifs d'une parcelle (personnalisés ou, à défaut, par défaut)."""
    p = cle_parcelle(parcelle)
    return {
        capteur: {**consommateur.seuil_pour(p, capteur), "personnalise": p != "*" and (p, capteur) in consommateur.seuils}
        for capteur in ("humidite_sol", "temperature", "humidite_air")
    }


@app.put("/seuils/{parcelle}/{capteur}")
def modifier_seuil(parcelle: str, capteur: Capteur, seuil: Seuil):
    p = cle_parcelle(parcelle)
    base.modifier_seuil(p, capteur, seuil.min, seuil.max)
    consommateur.seuils[(p, capteur)] = {"min": seuil.min, "max": seuil.max}
    return {"parcelle": parcelle, "capteur": capteur, "min": seuil.min, "max": seuil.max}


@app.delete("/seuils/{parcelle}/{capteur}", status_code=204)
def reinitialiser_seuil(parcelle: str, capteur: Capteur):
    """Supprime le seuil personnalisé : la parcelle revient au seuil par défaut."""
    if parcelle == "defaut":
        raise HTTPException(400, "les seuils par défaut ne peuvent pas être supprimés")
    base.supprimer_seuil(parcelle, capteur)
    consommateur.seuils.pop((parcelle, capteur), None)


# ---------------- Alertes ----------------
@app.get("/alertes")
def alertes(
    parcelles: str | None = Query(None, description="codes séparés par des virgules"),
    capteur: Capteur | None = None,
    niveau: Literal["trop_bas", "trop_haut"] | None = None,
    statut: Literal["a_traiter", "acquittees"] | None = None,
    debut: datetime | None = None,
    fin: datetime | None = None,
    limite: int = Query(50, ge=1, le=1000),
):
    """Historique des alertes (les plus récentes d'abord), avec filtres."""
    liste = parcelles.split(",") if parcelles is not None else None
    return base.lister_alertes(liste, capteur, niveau, statut, debut, fin, limite)


@app.get("/alertes/actives")
def alertes_actives():
    """Couples (parcelle, capteur) actuellement hors seuil."""
    return consommateur.detecteur.alertes_actives()


@app.get("/alertes/{aid}")
def alerte(aid: int):
    a = base.alerte_par_id(aid)
    if not a:
        raise HTTPException(404, "alerte introuvable")
    return a


@app.put("/alertes/{aid}/acquitter")
def acquitter(aid: int, x_utilisateur_nom: str = Header("inconnu")):
    """Marque l'alerte comme traitée par l'utilisateur."""
    a = base.acquitter(aid, unquote(x_utilisateur_nom))
    if not a:
        raise HTTPException(404, "alerte introuvable")
    return a
