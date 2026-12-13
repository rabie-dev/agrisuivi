"""Tests fonctionnels du simulateur (sans RabbitMQ)."""
import random
import uuid

from simulateur import Parcelle, construire_message


def test_message_respecte_le_contrat():
    m = construire_message("P1", "temperature", 21.456)
    assert set(m) == {"id", "parcelle", "capteur", "valeur", "unite", "horodatage"}
    assert m["valeur"] == 21.46
    assert m["unite"] == "°C"
    uuid.UUID(m["id"])  # lève une erreur si l'id n'est pas un UUID


def test_ids_uniques():
    ids = {construire_message("P1", "humidite_sol", 1)["id"] for _ in range(1000)}
    assert len(ids) == 1000


def test_valeurs_restent_bornees():
    p = Parcelle("P1", random.Random(42))
    for _ in range(5000):
        v = p.mesurer()
        assert 0 <= v["humidite_sol"] <= 100
        assert -10 <= v["temperature"] <= 50
        assert 0 <= v["humidite_air"] <= 100


def test_parcelle_p3_s_asseche():
    p3 = Parcelle("P3", random.Random(1))
    depart = p3.valeurs["humidite_sol"]
    for _ in range(30):
        p3.mesurer()
    assert p3.valeurs["humidite_sol"] < depart


def test_seuls_les_capteurs_installes_sont_simules():
    p = Parcelle("P9", random.Random(3))
    p.capteurs = ["temperature"]
    assert list(p.mesurer()) == ["temperature"]


def test_synchronisation_des_parcelles():
    from simulateur import synchroniser
    rng = random.Random(0)
    parcelles = synchroniser({}, [{"code": "A", "capteurs": ["temperature"]}, {"code": "B", "capteurs": ["humidite_sol"]}], rng)
    a = parcelles["A"]
    parcelles = synchroniser(parcelles, [{"code": "A", "capteurs": ["temperature", "humidite_air"]}], rng)
    assert list(parcelles) == ["A"]          # B supprimée
    assert parcelles["A"] is a                # A conservée (ses valeurs continuent d'évoluer)
    assert parcelles["A"].capteurs == ["temperature", "humidite_air"]
