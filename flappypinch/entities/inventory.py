"""Estado del jugador: corazones y escudo."""
from flappypinch.constants import MAX_HEARTS, SHIELD_SECONDS
from flappypinch.entities.objects import ItemKind


class Inventory:
    def __init__(self):
        self.hearts = MAX_HEARTS
        self.shield = 0.0  # segundos que le quedan al escudo

    @property
    def shielded(self) -> bool:
        return self.shield > 0

    def collect(self, kind: ItemKind):
        if kind is ItemKind.HEAL:
            self.hearts = min(self.hearts + 1, MAX_HEARTS)
        elif kind is ItemKind.SHIELD:
            self.shield = SHIELD_SECONDS

    def update(self, dt: float):
        self.shield = max(0.0, self.shield - dt)

    def refill(self):
        """Tras quedarse sin corazones: salud completa."""
        self.hearts = MAX_HEARTS
        self.shield = 0.0
