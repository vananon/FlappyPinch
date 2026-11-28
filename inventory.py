"""Estado del jugador: corazones, munición y escudo."""
from constants import (AMMO_PICKUP, MAX_AMMO, MAX_HEARTS, SHIELD_SECONDS,
                       START_AMMO)
from objects import ItemKind


class Inventory:
    def __init__(self):
        self.hearts = MAX_HEARTS
        self.ammo = START_AMMO
        self.shield = 0.0  # segundos que le quedan al escudo

    @property
    def shielded(self) -> bool:
        return self.shield > 0

    def collect(self, kind: ItemKind):
        if kind is ItemKind.HEAL:
            self.hearts = min(self.hearts + 1, MAX_HEARTS)
        elif kind is ItemKind.AMMO:
            self.ammo = min(self.ammo + AMMO_PICKUP, MAX_AMMO)
        elif kind is ItemKind.SHIELD:
            self.shield = SHIELD_SECONDS

    def use_ammo(self) -> bool:
        if self.ammo <= 0:
            return False
        self.ammo -= 1
        return True

    def update(self, dt: float):
        self.shield = max(0.0, self.shield - dt)

    def refill(self):
        """Tras quedarse sin corazones: salud completa y munición mínima."""
        self.hearts = MAX_HEARTS
        self.ammo = max(self.ammo, START_AMMO)
        self.shield = 0.0
