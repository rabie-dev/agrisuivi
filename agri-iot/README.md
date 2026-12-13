# 🌱 AgriSuivi — application web de supervision IoT agricole

**Projet 3 — Module Systèmes Répartis et Distribués (2026)**

AgriSuivi est une application web complète (frontend + backend) pour les exploitants agricoles :

- ils **créent un compte** et se connectent ;
- ils **déclarent leurs parcelles** (culture, surface, capteurs installés) ;
- des capteurs (simulés) mesurent **l'humidité du sol**, **la température** et **l'humidité de l'air** ;
- le système **stocke les mesures** et **déclenche des alertes** quand une valeur sort des **seuils** choisis pour chaque parcelle ;
- l'exploitant suit tout sur un **tableau de bord temps réel**, consulte **l'historique**, **traite ses alertes** ;
- un **administrateur** gère les comptes, les seuils par défaut et surveille l'état des services.

Derrière, l'application est un **système distribué** : 5 services indépendants qui communiquent par REST et par messagerie asynchrone (RabbitMQ).

![Page d'accueil du site](docs/captures/accueil-haut.png)

![Tableau de bord](docs/captures/tableau-de-bord.png)

---

## 1. Fonctionnalités de l'application web

Le projet contient **un site public** et **une application** accessible après connexion.

| Page | Qui | Ce qu'on peut faire |
|---|---|---|
| **Accueil** (`/`) | tous | présentation : phrases d'accroche qui changent, carrousels de diapositives, fonctionnalités, étapes, chiffres animés, témoignages |
| **À propos** (`/a-propos`) | tous | histoire du projet, valeurs, équipe de 4, carrousel des technologies |
| **Contact** (`/contact`) | tous | formulaire de contact (**enregistré en base**), coordonnées, questions fréquentes |
| **Connexion / Inscription** | tous | créer un compte agriculteur, se connecter (jeton JWT) |
| **Tableau de bord** | connecté | indicateurs, dernières valeurs de chaque parcelle (en rouge si hors seuil), alertes à traiter, état des services, rafraîchi toutes les 3 s |
| **Parcelles** | connecté | lister, créer, modifier, supprimer ses parcelles et choisir les capteurs installés |
| **Détail d'une parcelle** | propriétaire / admin | courbes temps réel, **seuils d'alerte personnalisés** pour cette parcelle, dernières alertes |
| **Historique** | connecté | mesures d'une parcelle sur une période, graphique, statistiques (min/moy/max), **export CSV** |
| **Alertes** | connecté | filtres (parcelle, capteur, type, statut, période), **marquer une alerte comme traitée** |
| **Profil** | connecté | modifier son nom, changer son mot de passe |
| **Administration** | admin | gérer les comptes (rôle, suppression), **seuils par défaut**, état détaillé des services et des files |
| **Messages** | admin | lire les messages envoyés depuis la page Contact, les marquer comme lus, répondre par email |

Un agriculteur ne voit **que ses propres parcelles** ; un administrateur voit tout.

**Comptes de démonstration** (créés automatiquement au premier lancement) :

| Rôle | Email | Mot de passe |
|---|---|---|
| Agriculteur (parcelles P1, P2, P3) | `demo@agri.local` | `demo123` |
| Administrateur | `admin@agri.local` | `admin123` |

L'application est sous `/app` (tableau de bord : `/app`, parcelles : `/app/parcelles`…).

Captures : [accueil](docs/captures/accueil.png) · [à propos](docs/captures/a-propos.png) · [contact](docs/captures/contact.png) · [messages](docs/captures/messages.png) · [mobile](docs/captures/mobile-accueil.png) · [connexion](docs/captures/connexion.png) · [parcelles](docs/captures/parcelles.png) · [détail parcelle](docs/captures/parcelle.png) · [historique](docs/captures/historique.png) · [alertes](docs/captures/alertes.png) · [profil](docs/captures/profil.png) · [administration](docs/captures/admin.png) · [panne](docs/captures/panne.png)

---

## 2. Architecture

```mermaid
flowchart LR
    NAV["Navigateur"] -- HTTP --> FE["Frontend<br/>nginx + React"]
    FE -- "/api + jeton JWT" --> GW["API Gateway<br/>authentification, droits,<br/>mode dégradé"]
    GW -- REST --> CPT["Service comptes<br/>utilisateurs, parcelles"]
    GW -- REST --> STO["Service stockage<br/>mesures"]
    GW -- REST --> ALE["Service alertes<br/>seuils, alertes"]
    SIM["Simulateur de capteurs"] -- "REST : quelles parcelles ?" --> CPT
    SIM -- "AMQP : publie les mesures" --> EX{{"RabbitMQ<br/>exchange « mesures » (fanout)"}}
    EX --> Q1[("file stockage.mesures")] --> STO
    EX --> Q2[("file alertes.mesures")] --> ALE
    CPT --> DB0[("comptes_db")]
    STO --> DB1[("mesures_db")]
    ALE --> DB2[("alertes_db")]
    PROM["Prometheus + Grafana"] -. "/metrics" .-> GW & CPT & STO & ALE & SIM
```

| Composant | Rôle | Techno | Port local |
|---|---|---|---|
| **frontend** | Site public (3 pages) + application (8 pages). nginx sert les fichiers et relaie `/api` vers la gateway | React 18, Vite, React Router, Recharts, nginx | **[8080](http://localhost:8080)** |
| **gateway** | API unique : vérifie le jeton, contrôle les droits, relaie vers les services, gère leurs pannes | FastAPI, httpx, PyJWT | [8000/docs](http://localhost:8000/docs) |
| **comptes** | Inscription, connexion (JWT), profil, parcelles, administration des comptes, messages de contact | FastAPI, PostgreSQL | [8003/docs](http://localhost:8003/docs) |
| **stockage** | Consomme les mesures depuis RabbitMQ, les enregistre, API de consultation | FastAPI, PostgreSQL | [8001/docs](http://localhost:8001/docs) |
| **alertes** | Consomme les mesures, compare aux seuils (par parcelle), enregistre et acquitte les alertes | FastAPI, PostgreSQL | [8002/docs](http://localhost:8002/docs) |
| **simulateur** | Simule les capteurs des parcelles déclarées dans l'application | Python, pika | — |
| **rabbitmq** | Messagerie : distribue une copie de chaque mesure à chaque service | RabbitMQ 3.13 | [15672](http://localhost:15672) |
| **postgres** | Une base par service (`comptes_db`, `mesures_db`, `alertes_db`) | PostgreSQL 16 | — |
| **prometheus / grafana** | Supervision technique (débits, files, latences) | | [9090](http://localhost:9090) / [3000](http://localhost:3000) |

Détails, diagrammes de déploiement et de séquence, risques de panne : **[docs/architecture.md](docs/architecture.md)**. Tables PostgreSQL et commandes pour les consulter : **[docs/base-de-donnees.md](docs/base-de-donnees.md)**.

### Pourquoi ces choix ?

- **Messagerie asynchrone (RabbitMQ) pour les mesures.** Les capteurs ne connaissent pas les services qui les utilisent. Les files sont **durables** : si un service tombe, les mesures l'attendent au lieu d'être perdues.
- **Frontend séparé (React servi par nginx).** Le site et l'application sont construits une fois en fichiers statiques ; nginx relaie les appels `/api` vers la gateway, donc le navigateur n'a qu'une seule adresse.
- **REST entre le navigateur, la gateway et les services.** La consultation est une question/réponse immédiate ; REST est simple et documenté automatiquement (Swagger).
- **Une gateway unique.** Le navigateur ne parle qu'à elle : un seul endroit pour vérifier l'identité (jeton JWT) et les droits, et pour gérer les pannes des services internes.
- RPC classique, Java RMI et CORBA ne sont pas utilisés (exclus par le sujet).

---

## 3. Lancer le projet

**Prérequis :** Docker et Docker Compose (Docker Desktop sous Windows/macOS). Python 3.11+ pour les tests.

```bash
docker compose up -d --build      # construit et lance les 10 conteneurs (1re fois : 3-5 min)
docker compose ps                 # vérifier que tout est « Up »
```

Puis ouvrir **http://localhost:8080** : le site s'affiche. Cliquer sur **Connexion** et utiliser `demo@agri.local` / `demo123`.

**Développer le frontend sans Docker** (rechargement instantané) : lancer le reste avec Docker, puis
```bash
cd frontend
npm install
npm run dev                       # http://localhost:5173 (les appels /api vont vers la gateway sur le port 8000)
```

```bash
docker compose logs -f alertes    # voir les alertes en direct
docker compose down               # arrêter
docker compose down -v            # arrêter ET effacer toutes les données (repartir de zéro)
```

> Si vous aviez lancé une ancienne version du projet, faites une fois `docker compose down -v` : le schéma des bases a changé.

La parcelle **P3 (Serre)** s'assèche progressivement : elle déclenche des alertes « humidité du sol trop basse » au bout d'une minute environ, pratique pour la démo. Une parcelle créée dans l'application commence à recevoir des mesures dans les 30 secondes.

---

## 4. Démonstration d'une panne (soutenance)

```bash
docker compose stop stockage      # 1. on « tue » le service de stockage
```
2. Dans l'application : la pastille **stockage** passe au rouge, un bandeau orange annonce le **mode dégradé**, et le nombre de messages en attente dans la file `stockage.mesures` **augmente** (RabbitMQ les conserve).
3. Les **alertes continuent** d'arriver : le service d'alertes est indépendant.
```bash
docker compose start stockage     # 4. on relance
```
5. La file se **vide en quelques secondes** : toutes les mesures en attente sont stockées. Aucune perte.

Autres scénarios : `docker compose stop postgres` (rattrapage complet au retour de la base) ou `docker compose stop comptes` (le simulateur continue avec la dernière liste de parcelles connue).

---

## 5. Tests

```bash
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt
```

**Tests fonctionnels** — chaque service testé isolément, sans Docker (base et RabbitMQ simulés) :
```bash
for s in simulateur comptes stockage alertes gateway; do (cd services/$s && pytest -q); done
```

**Tests d'intégration** — contre l'application réellement lancée (`docker compose up -d` d'abord) :
```bash
pytest tests/integration/test_chaine.py tests/integration/test_application.py
pytest tests/integration/test_pannes.py    # arrête et relance de vrais conteneurs (~1 min)
```

| Suite | Tests | Ce qui est vérifié |
|---|---|---|
| Unitaires (5 services) | 55 | mots de passe hachés, jetons, validations, droits d'accès, règles d'alerte, seuils par parcelle, mode dégradé de la gateway… |
| `test_chaine.py` | 9 | mesure → stockée ; hors seuil → alerte ; seuil personnalisé ; acquittement ; doublon ignoré ; message invalide |
| `test_application.py` | 7 | inscription/connexion/profil ; un agriculteur ne voit que ses parcelles ; parcelle créée → mesures du simulateur |
| `test_pannes.py` | 2 | stockage arrêté → 0 perte ; base arrêtée → rattrapage complet |

---

## 6. Mesures de performance

```bash
python charge/mesure_ingestion.py 1000 5000 10000 20000     # débit RabbitMQ -> stockage -> PostgreSQL
locust -f charge/locustfile.py --host http://localhost:8080 --headless -u 50 -r 10 -t 60s --csv charge/resultats/locust_50u
python charge/graphiques.py                                 # graphiques PNG pour le rapport
```

En résumé : environ **1 000 mesures/s** ingérées (le simulateur en produit 4,5/s), et **100 utilisateurs connectés simultanés** servis sans erreur avec une latence médiane de 19 ms. Détails et interprétation : **[docs/resultats.md](docs/resultats.md)**.

---

## 7. Organisation du dépôt

```
agri-iot/
├── docker-compose.yml          # déploiement de toute la plateforme
├── frontend/                   # SITE + APPLICATION WEB (React)
│   ├── Dockerfile, nginx.conf  # construction puis service par nginx
│   └── src/
│       ├── App.jsx             # les routes (une adresse = une page)
│       ├── styles.css          # tout le design
│       ├── site/               # site public : Accueil, À propos, Contact, carrousels, illustrations
│       ├── pages/              # application : tableau de bord, parcelles, historique, alertes, profil, admin, messages
│       └── components/         # morceaux réutilisés (menu, graphiques, tableaux, fenêtres…)
├── services/
│   ├── gateway/                # API gateway (app.py)
│   ├── comptes/                # utilisateurs, authentification, parcelles
│   ├── stockage/               # RabbitMQ -> PostgreSQL + API des mesures
│   ├── alertes/                # RabbitMQ -> règles de seuils + API alertes/seuils
│   └── simulateur/             # capteurs simulés -> RabbitMQ
│       (chaque service : Dockerfile, requirements.txt, code, tests/)
├── infra/                      # configuration PostgreSQL, Prometheus, Grafana
├── tests/integration/          # tests d'intégration et scénarios de panne
├── charge/                     # tests de charge (Locust) et d'ingestion + résultats
└── docs/                       # architecture, résultats, répartition, captures
```

Répartition du travail entre les 4 membres : **[docs/repartition.md](docs/repartition.md)**. Suivi de réalisation (phases, tâches, avancement) : **[docs/suivi.md](docs/suivi.md)**.

## 8. Sécurité (niveau prototype)
- Mots de passe hachés (PBKDF2-SHA256 + sel), jamais stockés en clair.
- Jeton JWT signé, valable 12 h, vérifié par la gateway à chaque requête.
- Droits vérifiés côté serveur (gateway + service comptes), pas seulement dans l'interface.
- Textes saisis échappés à l'affichage par React (protection XSS).
- Limites : clé JWT dans `docker-compose.yml` (à changer), pas de HTTPS, jeton conservé dans le `localStorage` du navigateur.

## 9. Références
- RabbitMQ — https://www.rabbitmq.com/docs · FastAPI — https://fastapi.tiangolo.com · PyJWT — https://pyjwt.readthedocs.io
- Prometheus / Grafana — https://prometheus.io/docs, https://grafana.com/docs · Locust — https://docs.locust.io
- React — https://react.dev · Vite — https://vite.dev · Recharts — https://recharts.org · icônes Lucide — https://lucide.dev
