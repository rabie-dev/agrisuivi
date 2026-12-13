"""
Test de charge de l'API (gateway -> services -> PostgreSQL) avec Locust.

Chaque utilisateur virtuel imite l'interface web : il consulte l'état,
les dernières mesures, l'historique d'une parcelle et les alertes.

Lancement sans interface (exemple : 50 utilisateurs pendant 60 s) :
    locust -f charge/locustfile.py --host http://localhost:8080 \
           --headless -u 50 -r 10 -t 60s --csv charge/resultats/locust_50
Avec interface web : locust -f charge/locustfile.py --host http://localhost:8080
puis ouvrir http://localhost:8089
"""
import random

from locust import HttpUser, between, task


class Agriculteur(HttpUser):
    wait_time = between(0.5, 1.5)

    def on_start(self):
        """Chaque utilisateur virtuel se connecte avec le compte de démonstration."""
        r = self.client.post("/api/auth/connexion", json={"email": "demo@agri.local", "mot_de_passe": "demo123"})
        self.client.headers["Authorization"] = f"Bearer {r.json()['jeton']}"

    @task(3)
    def dernieres_mesures(self):
        self.client.get("/api/mesures/dernieres")

    @task(3)
    def historique(self):
        p = random.choice(["P1", "P2", "P3"])
        c = random.choice(["humidite_sol", "temperature", "humidite_air"])
        self.client.get(f"/api/mesures?parcelle={p}&capteur={c}&limite=60", name="/api/mesures")

    @task(2)
    def alertes(self):
        self.client.get("/api/alertes?statut=a_traiter&limite=30", name="/api/alertes")

    @task(1)
    def etat(self):
        self.client.get("/api/etat")
