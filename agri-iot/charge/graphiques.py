"""
Génère les graphiques des résultats de charge (pour le rapport).
    python charge/graphiques.py
Lit charge/resultats/locust_*u_stats.csv et ingestion.csv, écrit des PNG dans charge/resultats/.
"""
import csv
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DOSSIER = Path(__file__).parent / "resultats"

# ---- Locust : latence et débit selon le nombre d'utilisateurs ----
points = []
for f in DOSSIER.glob("locust_*u_stats.csv"):
    n = int(re.search(r"locust_(\d+)u", f.name).group(1))
    for ligne in csv.DictReader(f.open()):
        if ligne["Name"] == "Aggregated":
            points.append((n, float(ligne["Median Response Time"]), float(ligne["95%"]),
                           float(ligne["Requests/s"]), int(ligne["Failure Count"])))
points.sort()
if points:
    u = [p[0] for p in points]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4))
    a1.plot(u, [p[1] for p in points], "o-", label="médiane")
    a1.plot(u, [p[2] for p in points], "s-", label="95e centile")
    a1.set(xlabel="utilisateurs simultanés", ylabel="latence (ms)", title="Latence de l'API (gateway)")
    a1.legend(); a1.grid(alpha=.3)
    a2.plot(u, [p[3] for p in points], "o-", color="tab:green")
    a2.set(xlabel="utilisateurs simultanés", ylabel="requêtes / s", title="Débit servi (0 erreur)" if not any(p[4] for p in points) else "Débit servi")
    a2.grid(alpha=.3)
    fig.tight_layout()
    fig.savefig(DOSSIER / "charge_api.png", dpi=130)
    print("charge_api.png écrit")

# ---- Ingestion ----
f = DOSSIER / "ingestion.csv"
if f.exists():
    lignes = list(csv.DictReader(f.open()))
    fig, ax = plt.subplots(figsize=(5, 4))
    ax.bar([l["messages"] for l in lignes], [float(l["debit_msg_par_s"]) for l in lignes], color="tab:olive")
    ax.set(xlabel="taille de la rafale (messages)", ylabel="mesures stockées / s", title="Débit d'ingestion")
    ax.grid(axis="y", alpha=.3)
    fig.tight_layout()
    fig.savefig(DOSSIER / "ingestion.png", dpi=130)
    print("ingestion.png écrit")
