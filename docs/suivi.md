# Suivi de réalisation du projet

Cette page résume l'avancement. Le suivi détaillé est sur GitHub : onglets **Issues** (une tâche = une issue), **Milestones** (les 5 phases) et **Projects** (tableau À faire / En cours / Terminé).

## Équipe

| Membre | Rôle | GitHub |
|---|---|---|
| Rabie Haji | Capteurs & stockage | @rabie-dev |
| Jihane Karim Idrissi | Alertes & supervision | à compléter |
| Ayoub Smaini | Conception, architecture, comptes, sécurité & gateway | à compléter |
| Khalid Elgargati | Application web & déploiement | à compléter |

Répartition détaillée : [repartition.md](repartition.md).

## Phases

| Phase | Échéance | Avancement |
|---|---|---|
| Phase 1 — Conception et architecture | 20/11/2026 | 0/3 tâches (0 %) |
| Phase 2 — Services backend | 30/11/2026 | 0/10 tâches (0 %) |
| Phase 3 — Application web | 05/12/2026 | 0/5 tâches (0 %) |
| Phase 4 — Déploiement, supervision et tests | 09/12/2026 | 0/4 tâches (0 %) |
| Phase 5 — Rapport et soutenance | 13/12/2026 | 0/6 tâches (0 %) |

## Tâches

### Phase 1 — Conception et architecture

| # | Tâche | Responsable | État |
|---|---|---|---|
| #1 | Définir l'architecture et les échanges entre services | Ayoub Smaini | ⏳ à faire |
| #2 | Concevoir le modèle de données (PostgreSQL) | Rabie Haji | ⏳ à faire |
| #3 | Initialiser le dépôt et le squelette Docker Compose | Ayoub Smaini | ⏳ à faire |

### Phase 2 — Services backend

| # | Tâche | Responsable | État |
|---|---|---|---|
| #4 | Simulateur de capteurs publiant sur RabbitMQ | Rabie Haji | ⏳ à faire |
| #5 | Service stockage : consommation des mesures et API d'historique | Rabie Haji | ⏳ à faire |
| #6 | Tests unitaires du simulateur et du stockage | Rabie Haji | ⏳ à faire |
| #7 | Service alertes : règles de seuils et hystérésis | Jihane Karim Idrissi | ⏳ à faire |
| #8 | Service alertes : seuils par parcelle et acquittement | Jihane Karim Idrissi | ⏳ à faire |
| #9 | Tests unitaires du service alertes | Jihane Karim Idrissi | ⏳ à faire |
| #10 | Service comptes : inscription, connexion JWT et rôles | Ayoub Smaini | ⏳ à faire |
| #11 | Gestion des parcelles (création, modification, suppression) | Ayoub Smaini | ⏳ à faire |
| #12 | Gateway API : routage, contrôle d'accès et mode dégradé | Ayoub Smaini | ⏳ à faire |
| #13 | Tests unitaires des comptes et de la gateway | Ayoub Smaini | ⏳ à faire |

### Phase 3 — Application web

| # | Tâche | Responsable | État |
|---|---|---|---|
| #14 | Site public : accueil, à propos, contact | Khalid Elgargati | ⏳ à faire |
| #15 | Application : tableau de bord et navigation | Khalid Elgargati | ⏳ à faire |
| #16 | Pages historique et export CSV | Rabie Haji, Khalid Elgargati | ⏳ à faire |
| #17 | Pages alertes et seuils d'une parcelle | Jihane Karim Idrissi, Khalid Elgargati | ⏳ à faire |
| #18 | Pages profil, parcelles et administration | Ayoub Smaini, Khalid Elgargati | ⏳ à faire |

### Phase 4 — Déploiement, supervision et tests

| # | Tâche | Responsable | État |
|---|---|---|---|
| #19 | Docker Compose complet avec healthchecks | Khalid Elgargati | ⏳ à faire |
| #20 | Supervision : Prometheus et tableau de bord Grafana | Jihane Karim Idrissi | ⏳ à faire |
| #21 | Tests d'intégration et scénarios de panne | Khalid Elgargati | ⏳ à faire |
| #22 | Tests de charge (Locust) et mesure d'ingestion | Jihane Karim Idrissi | ⏳ à faire |

### Phase 5 — Rapport et soutenance

| # | Tâche | Responsable | État |
|---|---|---|---|
| #23 | Rapport §2 : état de l'art | Rabie Haji | ⏳ à faire |
| #24 | Rapport §3–4 : architecture et implémentation | Ayoub Smaini | ⏳ à faire |
| #25 | Rapport §5 : déploiement | Khalid Elgargati | ⏳ à faire |
| — | Rapport §6 : tests et évaluation | Jihane Karim Idrissi | ⏳ à faire |
| — | Introduction, limites, conclusion et diapositives | Rabie Haji, Jihane Karim Idrissi, Ayoub Smaini, Khalid Elgargati | ⏳ à faire |
| — | Répétition de la soutenance et de la démo | Rabie Haji, Jihane Karim Idrissi, Ayoub Smaini, Khalid Elgargati | ⏳ à faire |

## Comment on travaille

1. Chacun prend une issue qui lui est assignée.
2. Il crée une branche, pousse son code depuis **son propre compte** et ouvre une Pull Request avec `Closes #numéro` dans la description.
3. Un autre membre relit la Pull Request puis la fusionne : l'issue se ferme toute seule et la phase avance.
