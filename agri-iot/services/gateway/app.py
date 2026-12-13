"""
API GATEWAY : point d'entrée unique de l'API (le frontend React l'appelle via /api).

Rôles :
  1. AUTHENTIFIER : vérifier le jeton JWT de chaque requête /api/... ;
  2. AUTORISER : un agriculteur n'accède qu'à SES parcelles, un admin à tout ;
  3. RELAYER les appels REST vers les services internes (comptes, stockage, alertes) ;
  4. GÉRER LES PANNES : délai maximal sur chaque appel, mode dégradé (dernière
     réponse connue, en-tête « X-Mode-Degrade: oui ») ou erreur 503 claire.
"""
import json
import os
import time
from urllib.parse import quote

import httpx
import jwt
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from prometheus_client import Counter, Histogram, make_asgi_app

COMPTES_URL = os.getenv("COMPTES_URL", "http://localhost:8003")
STOCKAGE_URL = os.getenv("STOCKAGE_URL", "http://localhost:8001")
ALERTES_URL = os.getenv("ALERTES_URL", "http://localhost:8002")
RABBITMQ_API = os.getenv("RABBITMQ_API", "http://localhost:15672/api")
RABBITMQ_AUTH = (os.getenv("RABBITMQ_USER", "agri"), os.getenv("RABBITMQ_PASS", "agri"))
JWT_SECRET = os.getenv("JWT_SECRET", "secret-de-developpement-a-changer")
TIMEOUT = float(os.getenv("TIMEOUT", "2"))

LATENCE = Histogram("http_requete_duree_secondes", "Durée des requêtes HTTP", ["service", "route"])
REPONSES_DEGRADEES = Counter("gateway_reponses_degradees_total", "Réponses servies depuis le cache", ["service"])
ECHECS_SERVICE = Counter("gateway_echecs_service_total", "Appels échoués vers un service interne", ["service"])

app = FastAPI(title="API Gateway - Supervision agricole")
app.mount("/metrics", make_asgi_app())

client = httpx.AsyncClient(timeout=TIMEOUT)
cache: dict[str, object] = {}  # dernière réponse réussie de chaque requête GET (mode dégradé)


@app.middleware("http")
async def mesurer_latence(request: Request, call_next):
    debut = time.perf_counter()
    reponse = await call_next(request)
    route = request.scope.get("route")
    LATENCE.labels("gateway", route.path if route else "autre").observe(time.perf_counter() - debut)
    return reponse


# =====================================================================
# Authentification et autorisations
# =====================================================================
def utilisateur_connecte(authorization: str | None = Header(None)) -> dict:
    """Vérifie le jeton « Authorization: Bearer <jeton> » et renvoie l'utilisateur."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "connexion requise")
    try:
        contenu = jwt.decode(authorization[7:], JWT_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, "session expirée ou jeton invalide, reconnectez-vous")
    return {"id": int(contenu["sub"]), "nom": contenu["nom"], "role": contenu["role"]}


def administrateur(u: dict = Depends(utilisateur_connecte)) -> dict:
    if u["role"] != "admin":
        raise HTTPException(403, "réservé aux administrateurs")
    return u


def entetes_identite(u: dict) -> dict:
    """Identité transmise aux services internes (ils font confiance à la gateway).
    Le nom est encodé (%xx) car un en-tête HTTP ne peut contenir que de l'ASCII."""
    return {"X-Utilisateur-Id": str(u["id"]), "X-Utilisateur-Role": u["role"], "X-Utilisateur-Nom": quote(u["nom"])}


async def codes_autorises(u: dict) -> list[str] | None:
    """Codes des parcelles que l'utilisateur peut consulter (None = toutes, pour un admin)."""
    if u["role"] == "admin":
        return None
    r = await relayer("comptes", "GET", f"{COMPTES_URL}/parcelles", headers=entetes_identite(u), cle_cache=f"u{u['id']}")
    if r.status_code != 200:
        raise HTTPException(503, "service comptes indisponible : impossible de vérifier vos parcelles")
    return [p["code"] for p in json.loads(r.body)]


async def verifier_acces(u: dict, parcelle: str):
    autorises = await codes_autorises(u)
    if autorises is not None and parcelle not in autorises:
        raise HTTPException(403, "cette parcelle ne vous appartient pas")


# =====================================================================
# Relais vers les services internes, avec gestion des pannes
# =====================================================================
async def relayer(service: str, methode: str, url: str, params=None, json=None, headers=None, cle_cache: str = "") -> Response:
    cle = f"{cle_cache}|{url}|{params}"
    try:
        r = await client.request(methode, url, params=params, json=json, headers=headers)
        if r.status_code >= 500:
            raise httpx.HTTPStatusError("erreur serveur", request=r.request, response=r)
        if r.status_code == 204:
            return Response(status_code=204)
        contenu = r.json()
        if methode == "GET" and r.status_code == 200:
            cache[cle] = contenu
        return JSONResponse(status_code=r.status_code, content=contenu)
    except (httpx.HTTPError, ValueError):
        ECHECS_SERVICE.labels(service).inc()
        if methode == "GET" and cle in cache:
            REPONSES_DEGRADEES.labels(service).inc()
            return JSONResponse(content=cache[cle], headers={"X-Mode-Degrade": "oui"})
        return JSONResponse(status_code=503, content={"erreur": f"service {service} indisponible"})


def sans_vides(**params):
    return {k: v for k, v in params.items() if v is not None}


@app.get("/sante")
def sante():
    return {"service": "gateway", "statut": "ok"}


# =====================================================================
# Comptes : inscription, connexion, profil (service comptes)
# =====================================================================
@app.post("/api/auth/inscription")
async def inscription(request: Request):
    return await relayer("comptes", "POST", f"{COMPTES_URL}/inscription", json=await request.json())


@app.post("/api/auth/connexion")
async def connexion(request: Request):
    return await relayer("comptes", "POST", f"{COMPTES_URL}/connexion", json=await request.json())


@app.post("/api/contact")
async def contact(request: Request):
    """Public : formulaire de contact du site vitrine."""
    return await relayer("comptes", "POST", f"{COMPTES_URL}/contact", json=await request.json())


@app.get("/api/moi")
async def moi(u: dict = Depends(utilisateur_connecte)):
    return await relayer("comptes", "GET", f"{COMPTES_URL}/moi", headers=entetes_identite(u), cle_cache=f"u{u['id']}")


@app.put("/api/moi")
async def modifier_moi(request: Request, u: dict = Depends(utilisateur_connecte)):
    return await relayer("comptes", "PUT", f"{COMPTES_URL}/moi", json=await request.json(), headers=entetes_identite(u))


# =====================================================================
# Parcelles (service comptes)
# =====================================================================
@app.get("/api/parcelles")
async def parcelles(u: dict = Depends(utilisateur_connecte)):
    return await relayer("comptes", "GET", f"{COMPTES_URL}/parcelles", headers=entetes_identite(u), cle_cache=f"u{u['id']}")


@app.post("/api/parcelles")
async def creer_parcelle(request: Request, u: dict = Depends(utilisateur_connecte)):
    return await relayer("comptes", "POST", f"{COMPTES_URL}/parcelles", json=await request.json(), headers=entetes_identite(u))


@app.get("/api/parcelles/{pid}")
async def parcelle(pid: int, u: dict = Depends(utilisateur_connecte)):
    return await relayer("comptes", "GET", f"{COMPTES_URL}/parcelles/{pid}", headers=entetes_identite(u), cle_cache=f"u{u['id']}")


@app.put("/api/parcelles/{pid}")
async def modifier_parcelle(pid: int, request: Request, u: dict = Depends(utilisateur_connecte)):
    return await relayer("comptes", "PUT", f"{COMPTES_URL}/parcelles/{pid}", json=await request.json(), headers=entetes_identite(u))


@app.delete("/api/parcelles/{pid}")
async def supprimer_parcelle(pid: int, u: dict = Depends(utilisateur_connecte)):
    return await relayer("comptes", "DELETE", f"{COMPTES_URL}/parcelles/{pid}", headers=entetes_identite(u))


# =====================================================================
# Mesures (service stockage)
# =====================================================================
@app.get("/api/mesures")
async def mesures(parcelle: str, capteur: str | None = None, debut: str | None = None, fin: str | None = None,
                  limite: int = 100, u: dict = Depends(utilisateur_connecte)):
    await verifier_acces(u, parcelle)
    params = sans_vides(parcelle=parcelle, capteur=capteur, debut=debut, fin=fin, limite=limite)
    return await relayer("stockage", "GET", f"{STOCKAGE_URL}/mesures", params=params)


@app.get("/api/mesures/dernieres")
async def dernieres(u: dict = Depends(utilisateur_connecte)):
    autorises = await codes_autorises(u)
    params = None if autorises is None else {"parcelles": ",".join(autorises)}
    return await relayer("stockage", "GET", f"{STOCKAGE_URL}/mesures/dernieres", params=params)


@app.get("/api/mesures/nombre")
async def nombre(parcelle: str, u: dict = Depends(utilisateur_connecte)):
    await verifier_acces(u, parcelle)
    return await relayer("stockage", "GET", f"{STOCKAGE_URL}/mesures/nombre", params={"parcelle": parcelle})


# =====================================================================
# Alertes et seuils (service alertes)
# =====================================================================
@app.get("/api/alertes")
async def alertes(parcelle: str | None = None, capteur: str | None = None, niveau: str | None = None,
                  statut: str | None = None, debut: str | None = None, fin: str | None = None,
                  limite: int = 50, u: dict = Depends(utilisateur_connecte)):
    if parcelle:
        await verifier_acces(u, parcelle)
        parcelles = parcelle
    else:
        autorises = await codes_autorises(u)
        parcelles = None if autorises is None else ",".join(autorises)
    params = sans_vides(parcelles=parcelles, capteur=capteur, niveau=niveau, statut=statut, debut=debut, fin=fin, limite=limite)
    return await relayer("alertes", "GET", f"{ALERTES_URL}/alertes", params=params)


@app.put("/api/alertes/{aid}/acquitter")
async def acquitter(aid: int, u: dict = Depends(utilisateur_connecte)):
    try:
        r = await client.get(f"{ALERTES_URL}/alertes/{aid}")
    except httpx.HTTPError:
        return JSONResponse(status_code=503, content={"erreur": "service alertes indisponible"})
    if r.status_code != 200:
        return JSONResponse(status_code=r.status_code, content=r.json())
    await verifier_acces(u, r.json()["parcelle"])
    return await relayer("alertes", "PUT", f"{ALERTES_URL}/alertes/{aid}/acquitter", headers=entetes_identite(u))


@app.get("/api/seuils")
async def seuils(parcelle: str = "defaut", u: dict = Depends(utilisateur_connecte)):
    if parcelle != "defaut":
        await verifier_acces(u, parcelle)
    return await relayer("alertes", "GET", f"{ALERTES_URL}/seuils", params={"parcelle": parcelle})


@app.put("/api/seuils/{parcelle}/{capteur}")
async def modifier_seuil(parcelle: str, capteur: str, request: Request, u: dict = Depends(utilisateur_connecte)):
    if parcelle == "defaut":
        administrateur(u)  # seuls les admins changent les seuils par défaut
    else:
        await verifier_acces(u, parcelle)
    return await relayer("alertes", "PUT", f"{ALERTES_URL}/seuils/{parcelle}/{capteur}", json=await request.json())


@app.delete("/api/seuils/{parcelle}/{capteur}")
async def reinitialiser_seuil(parcelle: str, capteur: str, u: dict = Depends(utilisateur_connecte)):
    await verifier_acces(u, parcelle)
    return await relayer("alertes", "DELETE", f"{ALERTES_URL}/seuils/{parcelle}/{capteur}")


# =====================================================================
# Administration
# =====================================================================
@app.get("/api/admin/utilisateurs")
async def utilisateurs(u: dict = Depends(administrateur)):
    return await relayer("comptes", "GET", f"{COMPTES_URL}/utilisateurs", headers=entetes_identite(u))


@app.put("/api/admin/utilisateurs/{uid}/role")
async def changer_role(uid: int, request: Request, u: dict = Depends(administrateur)):
    return await relayer("comptes", "PUT", f"{COMPTES_URL}/utilisateurs/{uid}/role", json=await request.json(), headers=entetes_identite(u))


@app.delete("/api/admin/utilisateurs/{uid}")
async def supprimer_utilisateur(uid: int, u: dict = Depends(administrateur)):
    return await relayer("comptes", "DELETE", f"{COMPTES_URL}/utilisateurs/{uid}", headers=entetes_identite(u))


@app.get("/api/admin/messages")
async def messages(u: dict = Depends(administrateur)):
    return await relayer("comptes", "GET", f"{COMPTES_URL}/messages", headers=entetes_identite(u))


@app.put("/api/admin/messages/{mid}/lu")
async def message_lu(mid: int, u: dict = Depends(administrateur)):
    return await relayer("comptes", "PUT", f"{COMPTES_URL}/messages/{mid}/lu", headers=entetes_identite(u))


# =====================================================================
# État du système (pastilles de l'interface)
# =====================================================================
async def sante_service(nom: str, url: str) -> dict:
    try:
        r = await client.get(f"{url}/sante", timeout=1)
        return {"nom": nom, "disponible": r.status_code == 200, "details": r.json()}
    except (httpx.HTTPError, ValueError):
        return {"nom": nom, "disponible": False, "details": "ne répond pas"}


async def etat_files() -> list[dict]:
    """Nombre de messages en attente dans chaque file RabbitMQ (API de management)."""
    try:
        r = await client.get(f"{RABBITMQ_API}/queues", auth=RABBITMQ_AUTH, timeout=1)
        return [
            {"file": q["name"], "en_attente": q.get("messages", 0), "consommateurs": q.get("consumers", 0)}
            for q in r.json()
        ]
    except (httpx.HTTPError, ValueError, TypeError, KeyError):
        return []


@app.get("/api/etat")
async def etat(_: dict = Depends(utilisateur_connecte)):
    services = [
        {"nom": "gateway", "disponible": True, "details": "ok"},
        await sante_service("comptes", COMPTES_URL),
        await sante_service("stockage", STOCKAGE_URL),
        await sante_service("alertes", ALERTES_URL),
    ]
    files = await etat_files()
    services.append({"nom": "rabbitmq", "disponible": bool(files), "details": f"{len(files)} files"})
    return {"services": services, "files": files}
