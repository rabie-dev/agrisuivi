"""
Service de STOCKAGE (FastAPI).

Rôle :
  1. consommer les mesures publiées dans RabbitMQ et les enregistrer dans PostgreSQL ;
  2. exposer une API REST de consultation des mesures.

Documentation interactive : http://localhost:8001/docs
"""
import time
from datetime import datetime
from contextlib import asynccontextmanager

import psycopg2
from fastapi import FastAPI, Query, Request
from fastapi.responses import JSONResponse
from prometheus_client import Histogram, make_asgi_app

import base
import consommateur

LATENCE = Histogram("http_requete_duree_secondes", "Durée des requêtes HTTP", ["service", "route"])


def initialiser_base_avec_attente():
    """La base peut démarrer après nous : on réessaie pendant ~60 s."""
    for _ in range(30):
        try:
            base.initialiser()
            return
        except Exception:
            print("[stockage] base pas encore prête, nouvel essai dans 2 s", flush=True)
            time.sleep(2)
    raise RuntimeError("PostgreSQL injoignable")


@asynccontextmanager
async def cycle_de_vie(_app: FastAPI):
    initialiser_base_avec_attente()
    consommateur.demarrer()
    yield


app = FastAPI(title="Service de stockage des mesures", lifespan=cycle_de_vie)
app.mount("/metrics", make_asgi_app())


@app.middleware("http")
async def mesurer_latence(request: Request, call_next):
    debut = time.perf_counter()
    reponse = await call_next(request)
    route = request.scope.get("route")
    LATENCE.labels("stockage", route.path if route else "autre").observe(time.perf_counter() - debut)
    return reponse


@app.exception_handler(psycopg2.Error)
async def base_indisponible(_request: Request, erreur: psycopg2.Error):
    # Base injoignable -> réponse 503 claire plutôt qu'une erreur 500
    return JSONResponse(status_code=503, content={"erreur": f"base de données indisponible ({erreur.__class__.__name__})"})


@app.get("/sante")
def sante():
    base_ok = base.ping()
    corps = {"service": "stockage", "base": base_ok, "rabbitmq": consommateur.etat["rabbitmq_connecte"]}
    return JSONResponse(status_code=200 if base_ok else 503, content=corps)


@app.get("/mesures")
def mesures(
    parcelle: str | None = None,
    capteur: str | None = None,
    debut: datetime | None = None,
    fin: datetime | None = None,
    limite: int = Query(100, ge=1, le=5000),
):
    """Mesures (les plus récentes d'abord), filtrables par parcelle, capteur et période."""
    return base.lister_mesures(parcelle, capteur, limite, debut, fin)


@app.get("/mesures/dernieres")
def dernieres(parcelles: str | None = Query(None, description="codes séparés par des virgules")):
    """Dernière valeur connue de chaque capteur de chaque parcelle."""
    return base.dernieres_valeurs(parcelles.split(",") if parcelles is not None else None)


@app.get("/mesures/nombre")
def nombre(parcelle: str | None = None):
    return {"parcelle": parcelle, "nombre": base.compter_mesures(parcelle)}


@app.get("/parcelles")
def parcelles():
    return base.lister_parcelles()
