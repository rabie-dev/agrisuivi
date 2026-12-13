-- Exécuté une seule fois, à la création du conteneur PostgreSQL.
-- Une base par service : mesures_db (stockage) est créée par POSTGRES_DB,
-- on crée ici alertes_db (service d'alertes) et comptes_db (service comptes).
CREATE DATABASE alertes_db;
CREATE DATABASE comptes_db;
