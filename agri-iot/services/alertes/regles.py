"""
Règles d'alerte : logique « pure » (sans base ni réseau), donc facile à tester.

Un seuil = une valeur minimale et une valeur maximale pour un type de capteur.
Une alerte est créée quand une mesure SORT de l'intervalle [min, max].
Pour éviter de créer une alerte à chaque mesure, on ne signale que le CHANGEMENT
d'état (normal -> trop_bas, normal -> trop_haut, ...).

Hystérésis : une valeur qui oscille autour du seuil (19.9, 20.1, 19.8...) ne doit pas
déclencher une alerte toutes les 2 secondes. Une fois en alerte, on ne revient
à « normal » que si la valeur est revenue franchement dans l'intervalle (marge HYSTERESIS).
"""

HYSTERESIS = 1.0

SEUILS_PAR_DEFAUT = {
    "humidite_sol": {"min": 20.0, "max": 80.0},
    "temperature": {"min": 5.0, "max": 35.0},
    "humidite_air": {"min": 30.0, "max": 90.0},
}


def evaluer(valeur: float, seuil: dict) -> str:
    """Renvoie 'trop_bas', 'trop_haut' ou 'normal'."""
    if valeur < seuil["min"]:
        return "trop_bas"
    if valeur > seuil["max"]:
        return "trop_haut"
    return "normal"


class Detecteur:
    """Mémorise l'état courant de chaque (parcelle, capteur) pour ne signaler que les changements."""

    def __init__(self):
        self.etats: dict[tuple[str, str], str] = {}

    def analyser(self, parcelle: str, capteur: str, valeur: float, seuil: dict) -> str | None:
        """Renvoie le nouveau niveau d'alerte s'il faut créer une alerte, sinon None."""
        ancien_etat = self.etats.get((parcelle, capteur), "normal")
        nouvel_etat = evaluer(valeur, seuil)
        if ancien_etat != "normal" and nouvel_etat == "normal":
            # retour à la normale seulement avec la marge d'hystérésis
            marge = {"min": seuil["min"] + HYSTERESIS, "max": seuil["max"] - HYSTERESIS}
            if evaluer(valeur, marge) != "normal":
                nouvel_etat = ancien_etat
        self.etats[(parcelle, capteur)] = nouvel_etat
        if nouvel_etat != "normal" and nouvel_etat != ancien_etat:
            return nouvel_etat
        return None

    def alertes_actives(self) -> list[dict]:
        return [
            {"parcelle": p, "capteur": c, "etat": e}
            for (p, c), e in sorted(self.etats.items())
            if e != "normal"
        ]
