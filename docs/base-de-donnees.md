# Bases de données

Un seul serveur PostgreSQL, mais **une base par service** : chaque service est le seul à lire et écrire dans la sienne.
Les tables sont créées **automatiquement** au démarrage de chaque service (`CREATE TABLE IF NOT EXISTS`, dans son fichier `base.py`).

| Base | Service | Table | Colonnes principales |
|---|---|---|---|
| `comptes_db` | comptes | `utilisateurs` | id, email (unique), nom, mot_de_passe (haché), role (`agriculteur`/`admin`), cree_le |
| `comptes_db` | comptes | `parcelles` | id, code (unique, ex. P1), nom, culture, surface_ha, capteurs (liste), proprietaire_id → utilisateurs |
| `comptes_db` | comptes | `messages_contact` | id, nom, email, sujet, message, lu, cree_le (formulaire de la page Contact) |
| `mesures_db` | stockage | `mesures` | id (UUID du message), parcelle, capteur, valeur, unite, horodatage, recu_le |
| `alertes_db` | alertes | `seuils` | parcelle (`*` = défaut), capteur, min, max |
| `alertes_db` | alertes | `alertes` | id, mesure_id, parcelle, capteur, valeur, niveau, seuil_min, seuil_max, horodatage, acquittee, acquittee_par, acquittee_le |

```mermaid
erDiagram
    utilisateurs ||--o{ parcelles : possede
    utilisateurs { int id PK
        text email
        text nom
        text mot_de_passe
        text role }
    parcelles { int id PK
        text code
        text nom
        text culture
        float surface_ha
        text_array capteurs
        int proprietaire_id FK }
    messages_contact { int id PK
        text nom
        text email
        text sujet
        text message
        bool lu }
    mesures { uuid id PK
        text parcelle
        text capteur
        float valeur
        timestamptz horodatage }
    seuils { text parcelle PK
        text capteur PK
        float min
        float max }
    alertes { int id PK
        uuid mesure_id
        text parcelle
        text capteur
        float valeur
        text niveau
        bool acquittee }
```

Le lien entre `parcelles.code` (comptes_db) et `mesures.parcelle` / `alertes.parcelle` est **logique** : il n'y a pas de clé étrangère entre deux bases, c'est le prix de l'indépendance des services.

## Voir les tables
```bash
docker compose exec postgres psql -U agri -d comptes_db -c '\dt'                 # liste des tables
docker compose exec postgres psql -U agri -d comptes_db -c 'SELECT id, email, role FROM utilisateurs;'
docker compose exec postgres psql -U agri -d mesures_db -c 'SELECT * FROM mesures ORDER BY horodatage DESC LIMIT 10;'
docker compose exec postgres psql -U agri -d alertes_db -c 'SELECT * FROM seuils;'
docker compose exec postgres psql -U agri -d alertes_db   # console SQL interactive (\q pour quitter)
```
