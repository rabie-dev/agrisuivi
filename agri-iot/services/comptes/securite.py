"""
Sécurité : hachage des mots de passe et jetons de connexion (JWT).

- Les mots de passe ne sont JAMAIS stockés en clair : on stocke un hachage
  PBKDF2-SHA256 avec un sel aléatoire (bibliothèque standard Python).
- À la connexion, on remet un jeton JWT signé. Le navigateur le renvoie à
  chaque requête ; la gateway vérifie la signature avec la même clé secrète.
"""
import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone

import jwt

JWT_SECRET = os.getenv("JWT_SECRET", "secret-de-developpement-a-changer")
DUREE_JETON = timedelta(hours=12)
ITERATIONS = 100_000


def hacher(mot_de_passe: str) -> str:
    sel = secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", mot_de_passe.encode(), bytes.fromhex(sel), ITERATIONS).hex()
    return f"{sel}${h}"


def verifier(mot_de_passe: str, stocke: str) -> bool:
    sel, h = stocke.split("$")
    calcule = hashlib.pbkdf2_hmac("sha256", mot_de_passe.encode(), bytes.fromhex(sel), ITERATIONS).hex()
    return hmac.compare_digest(calcule, h)  # comparaison à temps constant


def creer_jeton(utilisateur: dict) -> str:
    contenu = {
        "sub": str(utilisateur["id"]),
        "nom": utilisateur["nom"],
        "role": utilisateur["role"],
        "exp": datetime.now(timezone.utc) + DUREE_JETON,
    }
    return jwt.encode(contenu, JWT_SECRET, algorithm="HS256")
