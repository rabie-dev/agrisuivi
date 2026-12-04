# Conception de l'architecture (étape 2)

## 1. Composants et responsabilités

| Composant | Responsabilité | Entrées | Sorties | Données possédées |
|---|---|---|---|---|
| **Frontend** (React, servi par nginx) | Site public (accueil, à propos, contact) + application : tableau de bord, parcelles, historique, alertes, profil, administration, messages | actions de l'utilisateur | appels REST à la gateway (avec jeton JWT) | jeton de session (navigateur) |
| **Service comptes** | Inscription, connexion (émet le jeton JWT), profil, parcelles et capteurs installés, administration des comptes | API REST | API REST `/connexion`, `/parcelles`, `/moi`, `/utilisateurs` | base `comptes_db` |
| **Simulateur** | Imiter les capteurs des parcelles déclarées dans l'application (liste relue toutes les 30 s auprès du service comptes) | `GET /interne/parcelles` | messages JSON vers l'exchange `mesures` | aucune |
| **RabbitMQ** | Recevoir les mesures et en distribuer une copie à chaque file liée (exchange *fanout*) ; conserver les messages tant qu'ils ne sont pas acquittés | messages AMQP | files `stockage.mesures`, `alertes.mesures` | messages en transit |
| **Service de stockage** | Persister chaque mesure ; fournir l'historique et les dernières valeurs | file `stockage.mesures` | API REST `/mesures`, `/mesures/dernieres`, `/parcelles` | base `mesures_db` |
| **Service d'alertes** | Comparer chaque mesure aux seuils (personnalisés par parcelle ou par défaut) ; enregistrer les alertes ; acquittement | file `alertes.mesures`, API REST | API REST `/alertes`, `/seuils` | base `alertes_db` |
| **API Gateway** | Point d'entrée unique de l'API ; **vérifier le jeton** ; **contrôler les droits** (un agriculteur n'accède qu'à ses parcelles) ; relayer ; mode dégradé | HTTP navigateur | HTTP vers les services | cache des dernières réponses |
| **Prometheus + Grafana** | Collecter et afficher les métriques techniques (débits, files, latences, pannes) | `/metrics` de chaque service | tableau de bord | séries temporelles |

### Format d'une mesure (contrat d'interface commun)
```json
{
  "id": "1b4e28ba-2fa1-11d2-883f-0016d3cca427",
  "parcelle": "P1",
  "capteur": "humidite_sol",
  "valeur": 42.5,
  "unite": "%",
  "horodatage": "2026-12-03T20:18:41.826850+00:00"
}
```
`capteur` ∈ {`humidite_sol`, `temperature`, `humidite_air`}. Le champ `id` (UUID) rend le traitement **idempotent** : un message reçu deux fois n'est stocké qu'une fois.

## 2. Diagramme d'architecture

```mermaid
flowchart LR
    subgraph Capteurs
        SIM["Simulateur<br/>capteurs des parcelles déclarées"]
    end
    subgraph Messagerie["Messagerie asynchrone (AMQP)"]
        EX{{"exchange « mesures »<br/>type fanout, durable"}}
        Q1[("stockage.mesures<br/>file durable")]
        Q2[("alertes.mesures<br/>file durable")]
        EX --> Q1
        EX --> Q2
    end
    subgraph Services
        CPT["Service comptes<br/>FastAPI"]
        STO["Service stockage<br/>FastAPI"]
        ALE["Service alertes<br/>FastAPI"]
    end
    subgraph Données
        DB0[("comptes_db")]
        DB1[("mesures_db")]
        DB2[("alertes_db")]
    end
    GW["API Gateway<br/>JWT, droits, mode dégradé"]
    NAV(["Navigateur"])
    FE["Frontend<br/>nginx + React"]

    SIM -- "publish (persistant, confirmé)" --> EX
    Q1 -- "consume + ack" --> STO
    Q2 -- "consume + ack" --> ALE
    STO --> DB1
    ALE --> DB2
    CPT --> DB0
    SIM -- "REST GET /interne/parcelles" --> CPT
    NAV -- "HTTP :8080" --> FE
    FE -- "relais /api + jeton JWT" --> GW
    GW -- "REST /connexion, /parcelles, /moi…" --> CPT
    GW -- "REST GET /mesures…" --> STO
    GW -- "REST GET /alertes, PUT /seuils" --> ALE
    GW -- "HTTP API management<br/>(taille des files)" --> EX
```

## 3. Diagramme de déploiement

Tous les composants sont des **conteneurs Docker** sur un même réseau virtuel créé par Docker Compose. Ils se trouvent par leur nom (DNS interne : `rabbitmq`, `postgres`, `stockage`…). Seuls certains ports sont exposés sur la machine hôte.

```mermaid
flowchart TB
    subgraph Hote["Machine hôte (Docker Engine)"]
        subgraph Reseau["Réseau Docker « agri-iot_default »"]
            C1["conteneur simulateur<br/>python:3.12-slim"]
            C2["conteneur rabbitmq<br/>rabbitmq:3.13-management<br/>:5672 AMQP, :15672 web, :15692 métriques"]
            C3["conteneur stockage<br/>python:3.12-slim, uvicorn :8000"]
            C4["conteneur alertes<br/>python:3.12-slim, uvicorn :8000"]
            C5["conteneur gateway<br/>python:3.12-slim, uvicorn :8000"]
            C10["conteneur frontend<br/>nginx:1.27-alpine :80<br/>(construit avec node:20-alpine)"]
            C9["conteneur comptes<br/>python:3.12-slim, uvicorn :8000"]
            C6["conteneur postgres<br/>postgres:16-alpine :5432"]
            C7["conteneur prometheus :9090"]
            C8["conteneur grafana :3000"]
        end
        V1[("volume rabbitmq-data")]
        V2[("volume postgres-data")]
    end
    C2 --- V1
    C6 --- V2
    U(["Utilisateur"]) -- "localhost:8080" --> C10
    C10 -- "/api" --> C5
    U -- "localhost:3000" --> C8
    U -- "localhost:15672" --> C2
```

| Conteneur | Port hôte → conteneur | Redémarrage | Dépend de (healthcheck) |
|---|---|---|---|
| rabbitmq | 5672, 15672 | — | — |
| postgres | (non exposé) | — | — |
| comptes | 8003 → 8000 | `unless-stopped` | postgres sain |
| simulateur | — | `unless-stopped` | rabbitmq sain, comptes |
| stockage | 8001 → 8000 | `unless-stopped` | rabbitmq, postgres sains |
| alertes | 8002 → 8000 | `unless-stopped` | rabbitmq, postgres sains |
| gateway | 8000 → 8000 | `unless-stopped` | comptes, stockage, alertes |
| frontend | 8080 → 80 | `unless-stopped` | gateway |
| prometheus | 9090 | — | — |
| grafana | 3000 | — | prometheus |

## 4. Diagrammes de séquence

### Connexion puis consultation d'une parcelle (contrôle des droits)

```mermaid
sequenceDiagram
    autonumber
    participant N as Navigateur
    participant G as Gateway
    participant C as Service comptes
    participant ST as Service stockage

    N->>G: POST /api/auth/connexion {email, mot de passe}
    G->>C: POST /connexion
    C->>C: vérifie le hachage du mot de passe
    C-->>G: {jeton JWT signé, utilisateur}
    G-->>N: jeton (gardé par le navigateur)
    N->>G: GET /api/mesures?parcelle=P3 (Authorization: Bearer jeton)
    G->>G: vérifie la signature et l'expiration du jeton
    G->>C: GET /parcelles (X-Utilisateur-Id)
    C-->>G: parcelles de l'utilisateur [P1, P2, P3]
    alt P3 appartient à l'utilisateur (ou admin)
        G->>ST: GET /mesures?parcelle=P3
        ST-->>G: mesures
        G-->>N: 200 + mesures → graphiques
    else parcelle d'un autre agriculteur
        G-->>N: 403 « cette parcelle ne vous appartient pas »
    end
```

### D'une mesure à une alerte

```mermaid
sequenceDiagram
    autonumber
    participant S as Simulateur
    participant R as RabbitMQ
    participant ST as Service stockage
    participant A as Service alertes
    participant DB as PostgreSQL
    participant G as Gateway
    participant N as Navigateur

    S->>R: publish mesure {P3, humidite_sol, 18.2 %} (persistante)
    R-->>S: confirmation (publisher confirm)
    par Copie pour le stockage
        R->>ST: livre la mesure (file stockage.mesures)
        ST->>DB: INSERT … ON CONFLICT (id) DO NOTHING
        DB-->>ST: OK
        ST->>R: ack (le message peut être supprimé)
    and Copie pour les alertes
        R->>A: livre la mesure (file alertes.mesures)
        A->>A: seuil de P3 (personnalisé ou par défaut) : 18.2 < min 20 → trop_bas
        A->>DB: INSERT alerte
        A->>R: ack
    end
    loop toutes les 3 s
        N->>G: GET /api/alertes
        G->>A: GET /alertes
        A-->>G: [alerte P3 humidité du sol trop basse]
        G-->>N: JSON → badge « trop bas » + compteur d'alertes
    end
    N->>G: PUT /api/alertes/{id}/acquitter (l'agriculteur traite l'alerte)
    G->>A: PUT /alertes/{id}/acquitter
```

### Séquence du scénario de panne (stockage arrêté)

```mermaid
sequenceDiagram
    participant S as Simulateur
    participant R as RabbitMQ
    participant ST as Service stockage
    participant G as Gateway
    participant N as Navigateur

    Note over ST: docker compose stop stockage
    S->>R: publish mesures…
    Note over R: les messages s'accumulent<br/>dans stockage.mesures (durable)
    N->>G: GET /api/mesures/dernieres
    G-xST: appel (échec / délai de 2 s dépassé)
    G-->>N: dernière réponse en cache + X-Mode-Degrade: oui
    Note over N: bandeau « mode dégradé », pastille rouge
    Note over ST: docker compose start stockage
    R->>ST: livre tous les messages en attente
    ST->>R: ack un par un après écriture en base
    Note over R: file vide → aucune mesure perdue
```

## 5. Risques de panne et solutions

| Risque | Conséquence sans protection | Solution mise en place | Vérifié par |
|---|---|---|---|
| Service de stockage arrêté | Mesures perdues, interface vide | Files **durables** + messages **persistants** : RabbitMQ garde les mesures ; **rejeu** au redémarrage ; gateway en **mode dégradé** (cache) | `test_panne_du_service_de_stockage` |
| Base PostgreSQL arrêtée | Mesures perdues, erreurs 500 | Acquittement **après** écriture ; en cas d'échec `nack` + remise en file ; API → **503** explicite ; reconnexion automatique | `test_panne_de_la_base_de_donnees` |
| Service d'alertes arrêté | Plus d'alertes | Sa propre file conserve les mesures ; le stockage n'est pas impacté (services indépendants) | démonstration manuelle |
| Service comptes arrêté | Plus de connexion ni de liste des parcelles | Le simulateur garde la dernière liste connue ; la gateway sert ses dernières réponses en cache (mode dégradé) ; les utilisateurs déjà connectés gardent leur jeton | démonstration manuelle |
| RabbitMQ redémarre | Producteur/consommateurs déconnectés | Boucles de **reconnexion** automatique dans chaque service ; volume persistant pour les files | démonstration manuelle |
| Service lent | Interface bloquée | **Timeout** de 2 s sur chaque appel de la gateway | `test_gateway.py` |
| Message livré deux fois (au moins une fois) | Doublons en base | **Idempotence** : `id` UUID en clé primaire, `ON CONFLICT DO NOTHING` | `test_message_duplique_stocke_une_seule_fois` |
| Message mal formé | Le consommateur boucle sur le même message | Validation (Pydantic) puis **rejet définitif** (`reject`, sans remise en file) | `test_message_invalide_ne_bloque_pas_la_file` |
| Plantage d'un conteneur | Service indisponible | `restart: unless-stopped` + `healthcheck` | Docker Compose |
| Démarrage dans le désordre | Services qui plantent au lancement | `depends_on: service_healthy` + attentes avec réessais | Docker Compose |

### Limites connues (à citer dans le rapport)
- Un seul nœud RabbitMQ et un seul PostgreSQL : ce sont des **points uniques de défaillance** (en production : cluster RabbitMQ avec files *quorum*, réplication PostgreSQL).
- Les deux bases sont dans le même serveur PostgreSQL (séparées logiquement, pas physiquement).
- Les seuils sont gardés en mémoire dans le service d'alertes : il ne peut pas être répliqué tel quel (il faudrait relire les seuils en base ou les diffuser par message).
- Les services internes font confiance à l'identité transmise par la gateway (en-têtes `X-Utilisateur-*`) : ils ne doivent pas être exposés directement en production (ici leurs ports sont ouverts pour consulter Swagger).
- Clé JWT dans `docker-compose.yml`, pas de HTTPS : acceptable pour un prototype seulement.
