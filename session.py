"""Sesión de 5 minutos: cronómetro, niveles y puntaje acumulado."""
import math

from constants import LEVEL_SECONDS, LEVELS, SESSION_SECONDS


class Session:
    def __init__(self):
        self.elapsed = 0.0
        self.score = 0
        self.crashes = 0

    def update(self, dt: float):
        self.elapsed = min(self.elapsed + dt, SESSION_SECONDS)

    @property
    def remaining(self) -> float:
        return SESSION_SECONDS - self.elapsed

    @property
    def finished(self) -> bool:
        return self.remaining <= 0

    @property
    def level(self) -> int:
        """Nivel actual, de 1 a len(LEVELS)."""
        return min(int(self.elapsed // LEVEL_SECONDS) + 1, len(LEVELS))

    @property
    def clock_text(self) -> str:
        minutes, seconds = divmod(math.ceil(self.remaining), 60)
        return f"{minutes}:{seconds:02d}"

    def add_points(self, points: int):
        self.score += points

    def add_crash(self):
        self.crashes += 1
