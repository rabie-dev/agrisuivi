# Résultats expérimentaux

Machine de test : 4 cœurs, 16 Go RAM, tous les conteneurs sur la même machine.
Fichiers bruts : `charge/resultats/` (CSV) — graphiques régénérables avec `python charge/graphiques.py`.

## 1. Débit d'ingestion (RabbitMQ → stockage → PostgreSQL)

On publie une rafale de N mesures, puis on chronomètre jusqu'à ce qu'elles soient toutes en base (`charge/mesure_ingestion.py`).

| Rafale | Publication | Tout stocké après | Débit |
|---|---|---|---|
| 1 000 | 0,10 s | 1,3 s | 794 mesures/s |
| 5 000 | 0,47 s | 4,5 s | 1 101 mesures/s |
| 10 000 | 0,79 s | 9,4 s | 1 066 mesures/s |
| 20 000 | 1,77 s | 17,7 s | 1 127 mesures/s |

![Ingestion](../charge/resultats/ingestion.png)

**Interprétation.** La publication est ~10 fois plus rapide que le stockage : c'est la **file RabbitMQ qui joue le rôle de tampon** pendant que le service de stockage écrit en base à environ 1 000 mesures/s (une transaction par mesure). Le simulateur n'en produit que 4,5/s pour 3 parcelles : la marge permet environ 650 parcelles avant saturation. Pour aller plus loin : écrire par lots, ou lancer plusieurs instances du stockage sur la même file (RabbitMQ répartit alors les messages entre elles).

## 2. Charge sur l'application (Locust, 45 s par palier)

Chaque utilisateur virtuel **se connecte** (compte démo), puis imite le frontend : dernières mesures, historique d'une parcelle, alertes à traiter, état du système. Chaque requête passe par la vérification du jeton et des droits dans la gateway.

| Utilisateurs | Requêtes | Erreurs | Débit | Médiane | 95e centile |
|---|---|---|---|---|---|
| 10 | 459 | 0 | 10 req/s | 15 ms | 28 ms |
| 50 | 2 259 | 0 | 50 req/s | 17 ms | 66 ms |
| 100 | 4 347 | 0 | 97 req/s | 19 ms | 130 ms |
| 200 | 5 510 | 0 | 122 req/s | 530 ms | 1 000 ms |

![Charge API](../charge/resultats/charge_api.png)

**Interprétation.** Jusqu'à 100 utilisateurs, le débit suit la charge et la latence reste faible. À 200, le débit plafonne (~122 req/s) et la latence est multipliée par 25 : le système est **saturé** (tous les conteneurs partagent 4 cœurs). Le contrôle des droits coûte un appel supplémentaire au service comptes pour chaque requête d'un agriculteur ; un petit cache dans la gateway le réduirait. La connexion est volontairement lente (~100 à 300 ms) : le hachage PBKDF2 ralentit les attaques par force brute sur les mots de passe. Améliorations possibles : plusieurs instances de la gateway et des services derrière un répartiteur de charge, cache des droits, écriture par lots.

## 3. Scénarios de panne

| Scénario | Observé | Résultat |
|---|---|---|
| `docker compose stop stockage` pendant 25 s | 117 messages accumulés dans `stockage.mesures`, pastille rouge, bandeau « mode dégradé », alertes toujours produites | File vidée quelques secondes après `start`, **0 mesure perdue** |
| `docker compose stop postgres` + 50 mesures | Stockage refuse (nack), messages gardés, API → 503 | 50/50 mesures stockées au retour de la base |

Ces deux scénarios sont automatisés dans `tests/integration/test_pannes.py` (réussis).

## 4. Tests

| Suite | Nombre | Résultat |
|---|---|---|
| Unitaires/fonctionnels (5 services) | 55 | ✅ tous réussis |
| Intégration (chaîne complète) | 9 | ✅ tous réussis |
| Intégration (application : comptes, droits, parcelles) | 7 | ✅ tous réussis |
| Pannes (conteneurs réellement arrêtés) | 2 | ✅ tous réussis |
