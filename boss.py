"""Jefe final por fases y viento de la tormenta."""
import math

import pygame

from constants import (BOSS_HP, BOSS_INTERVALS, BOSS_RADIUS, BOSS_X, INTRO_SECONDS,
                       PART_SECONDS, REST_SECONDS, SCREEN_WIDTH, WIND_CALM_SECONDS,
                       WIND_GUST_SECONDS)
from obstacles import Meteor

ENTRY_SPEED = 150     # px/s al entrar en pantalla
HOVER_CENTER = 270
HOVER_AMPLITUDE = 150
HOVER_PERIOD = 6.0


def wind_direction(time_in_part: float) -> int:
    """-1, 0 o 1: calma y ráfagas alternando de lado; sin viento al entrar ni al final."""
    if not INTRO_SECONDS <= time_in_part < PART_SECONDS - REST_SECONDS:
        return 0
    cycle = WIND_CALM_SECONDS + WIND_GUST_SECONDS
    number, offset = divmod(time_in_part - INTRO_SECONDS, cycle)
    if offset < WIND_CALM_SECONDS:
        return 0
    return -1 if int(number) % 2 == 0 else 1


class Boss:
    radius = BOSS_RADIUS

    def __init__(self):
        self.hp = BOSS_HP
        self.enter()

    def enter(self):
        """Vuelve a entrar por la derecha; conserva el daño recibido."""
        self.x = float(SCREEN_WIDTH + self.radius)
        self.y = float(HOVER_CENTER)
        self.age = 0.0
        self.cooldown = 0.0

    @property
    def arrived(self) -> bool:
        return self.x <= BOSS_X

    @property
    def defeated(self) -> bool:
        return self.hp <= 0

    @property
    def phase(self) -> int:
        """1, 2 o 3 según la vida que le queda."""
        if self.hp > BOSS_HP * 2 / 3:
            return 1
        return 2 if self.hp > BOSS_HP / 3 else 3

    @property
    def interval(self) -> float:
        return BOSS_INTERVALS[self.phase - 1]

    def hit(self):
        self.hp = max(0, self.hp - 1)

    def touches(self, x, y, radius) -> bool:
        return math.hypot(self.x - x, self.y - y) < self.radius + radius

    def update(self, dt: float, bird_y: float) -> list[Meteor]:
        """Se mueve y devuelve los proyectiles que lanza en este paso."""
        if not self.arrived:
            self.x = max(float(BOSS_X), self.x - ENTRY_SPEED * dt)
            return []
        self.age += dt
        self.y = HOVER_CENTER + HOVER_AMPLITUDE * math.sin(math.tau * self.age / HOVER_PERIOD)
        self.cooldown += dt
        if self.cooldown < self.interval:
            return []
        self.cooldown = 0.0
        return self._attack(bird_y)

    def _attack(self, bird_y):
        x = self.x - self.radius
        if self.phase == 1:    # disparo recto
            return [Meteor(x, self.y, vx=60, vy=0)]
        if self.phase == 2:    # apunta suavemente hacia el pájaro
            drift = max(-80.0, min(80.0, (bird_y - self.y) / 1.6))
            return [Meteor(x, self.y, vx=70, vy=drift)]
        # Fase 3: dos proyectiles que se separan y dejan libre el centro.
        return [Meteor(x, self.y - 40, vx=60, vy=-70), Meteor(x, self.y + 40, vx=60, vy=70)]

    def render(self, screen, accent=(255, 40, 90)):
        x, y = round(self.x), round(self.y)
        spikes = []
        for i in range(20):
            reach = self.radius + (14 if i % 2 == 0 else -2)
            angle = self.age * 1.5 + math.tau * i / 20
            spikes.append((x + reach * math.cos(angle), y + reach * math.sin(angle)))
        pygame.draw.polygon(screen, accent, spikes)
        pygame.draw.circle(screen, (25, 0, 8), (x, y), self.radius - 4)
        for side in (-1, 1):  # ojos furiosos
            pygame.draw.polygon(screen, (255, 220, 60), [
                (x + side * 8, y - 8), (x + side * 32, y - 22), (x + side * 26, y - 4)])
        pygame.draw.arc(screen, accent, (x - 26, y + 6, 52, 34), 0.3, math.pi - 0.3, 5)
