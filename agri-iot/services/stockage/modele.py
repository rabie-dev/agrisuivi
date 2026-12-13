"""Contrat d'interface d'une mesure (identique pour tous les services)."""
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

Capteur = Literal["humidite_sol", "temperature", "humidite_air"]


class Mesure(BaseModel):
    id: UUID
    parcelle: str = Field(min_length=1, max_length=50)
    capteur: Capteur
    valeur: float
    unite: str
    horodatage: datetime
