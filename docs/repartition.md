# Répartition du travail — équipe de 4

Chaque membre a une partie **identifiable** (des dossiers à lui, des tâches GitHub à son nom) mais doit pouvoir expliquer toute l'architecture (lire `docs/architecture.md`).

| | Rabie Haji — Capteurs & stockage | Jihane Karim Idrissi — Alertes & supervision | Ayoub Smaini — Conception, comptes, sécurité & gateway | Khalid Elgargati — Application web & déploiement |
|---|---|---|---|---|
| **Code** | `services/simulateur/`, `services/stockage/`, `infra/postgres/` | `services/alertes/`, `infra/prometheus/`, `infra/grafana/`, `charge/` | `services/comptes/`, `services/gateway/`, `docs/architecture.md` | `frontend/`, `docker-compose.yml`, `tests/integration/` |
| **Notions à maîtriser** | Messagerie asynchrone, exchange fanout, files durables, acquittements, idempotence, modèle de données | Règles de seuils, hystérésis, métriques, Prometheus/Grafana, tests de charge | Conception de l'architecture, API REST, JWT, hachage des mots de passe, rôles et droits, pattern API gateway, timeout et mode dégradé | Application web monopage, appels REST, conteneurs, réseau Docker, healthchecks, tests de panne |
| **Pages visibles** | historique, export CSV | alertes, seuils par parcelle | connexion, inscription, profil, parcelles, administration | site public, tableau de bord, navigation, graphiques |
| **Tests** | tests du simulateur et du stockage | tests des alertes, Locust, mesure d'ingestion | tests des comptes et de la gateway | tests d'intégration et de panne |
| **Rapport** | §2 État de l'art (RabbitMQ, asynchrone vs synchrone) | §6 Tests et évaluation (performances) | §3 Architecture, §4 Implémentation (sécurité) | §5 Déploiement |
| **Soutenance** | Explique le flux capteur → base de données | Explique le flux mesure → alerte et les métriques | Explique la connexion, les droits et la panne côté gateway | Fait la démo (dont la panne en direct) |

Communs : introduction, limites, conclusion, diapositives, répétition.

L'avancement de chaque tâche est suivi sur GitHub : voir **[docs/suivi.md](suivi.md)**.
