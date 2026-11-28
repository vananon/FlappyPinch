"""Fondos neón con desplazamiento, uno por parte, dibujados sin imágenes."""
import math
import random

import pygame

from flappypinch.constants import GROUND_Y, SCREEN_HEIGHT, SCREEN_WIDTH
from flappypinch.game.parts import PARTS

GRID = 80
SPAN = SCREEN_WIDTH + 200  # distancia tras la que se repite la decoración
SPIKE = 20


def mix(a, b, amount):
    return tuple(round(x + (y - x) * amount) for x, y in zip(a, b))


class Background:
    def __init__(self):
        self.distance = 0.0
        self.time = 0.0
        rng = random.Random(4)  # semilla fija: la decoración es siempre igual
        self.dots = [(rng.uniform(0, SPAN), rng.uniform(0, GROUND_Y - 40),
                      rng.uniform(0.15, 0.6)) for _ in range(70)]
        self.blocks = [(i * 95, rng.randint(70, 210), rng.randint(55, 85))
                       for i in range(SPAN // 95 + 1)]
        self.skies = {}

    def update(self, dt: float, speed: float):
        self.time += dt
        self.distance += speed * dt

    def _sky(self, part):
        """Degradado vertical, calculado una sola vez por parte."""
        if part.name not in self.skies:
            sky = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            horizon = mix(part.sky, part.accent, 0.28)
            for y in range(SCREEN_HEIGHT):
                color = mix(part.sky, horizon, min(1.0, y / GROUND_Y))
                pygame.draw.line(sky, color, (0, y), (SCREEN_WIDTH, y))
            self.skies[part.name] = sky
        return self.skies[part.name]

    def _scroll(self, x, factor, span=SPAN):
        return (x - self.distance * factor) % span - 100

    def render(self, screen, number: int = 1):
        part = PARTS[number - 1]
        screen.blit(self._sky(part), (0, 0))
        dim = mix(part.sky, part.accent, 0.22)
        offset = -(self.distance * 0.3 % GRID)
        for i in range(SCREEN_WIDTH // GRID + 2):
            x = round(offset + i * GRID)
            pygame.draw.line(screen, dim, (x, 60), (x, GROUND_Y))
        for y in range(GRID, GROUND_Y, GRID):
            pygame.draw.line(screen, dim, (0, y), (SCREEN_WIDTH, y))
        (self._city, self._factory, self._space,
         self._storm, self._core)[number - 1](screen, part)

    def _skyline(self, screen, part, chimneys):
        fill = mix(part.sky, (0, 0, 0), 0.35)
        edge = mix(part.sky, part.accent, 0.55)
        for x, height, width in self.blocks:
            left = round(self._scroll(x, 0.35, len(self.blocks) * 95))
            rect = pygame.Rect(left, GROUND_Y - height, width, height)
            pygame.draw.rect(screen, fill, rect)
            pygame.draw.rect(screen, edge, rect, 2)
            if chimneys:
                pygame.draw.rect(screen, edge, (left + width // 3, rect.top - 34, 14, 34), 2)
            else:
                for y in range(rect.top + 14, GROUND_Y - 10, 26):
                    pygame.draw.rect(screen, edge, (left + 14, y, 8, 8))

    def _city(self, screen, part):
        self._skyline(screen, part, chimneys=False)

    def _factory(self, screen, part):
        edge = mix(part.sky, part.accent, 0.5)
        for x, y, radius in ((150, 150, 70), (470, 230, 45), (760, 120, 90)):
            center = (round(self._scroll(x, 0.2)), y)
            pygame.draw.circle(screen, edge, center, radius, 5)
            for i in range(8):  # dientes del engranaje
                angle = self.time * 0.7 + math.tau * i / 8
                direction = (math.cos(angle), math.sin(angle))
                pygame.draw.line(screen, edge,
                                 [c + d * radius for c, d in zip(center, direction)],
                                 [c + d * (radius + 18) for c, d in zip(center, direction)], 9)
        self._skyline(screen, part, chimneys=True)

    def _space(self, screen, part):
        for x, y, depth in self.dots:
            color = mix(part.accent, (255, 255, 255), depth)
            pygame.draw.circle(screen, color, (round(self._scroll(x, depth)), round(y)),
                               2 if depth > 0.4 else 1)
        planet = (round(self._scroll(620, 0.08)), 150)
        pygame.draw.circle(screen, mix(part.sky, part.accent, 0.4), planet, 60)
        pygame.draw.ellipse(screen, part.accent, (planet[0] - 100, 138, 200, 28), 3)

    def _storm(self, screen, part):
        rain = mix(part.sky, part.accent, 0.55)
        for x, y, depth in self.dots:
            rx = round(self._scroll(x, depth))
            ry = round((y + self.time * 420 * (0.5 + depth)) % GROUND_Y)
            pygame.draw.line(screen, rain, (rx, ry), (rx - 6, ry + 16), 1)
        if self.time % 4 < 0.12:  # relámpago lejano, breve y tenue
            x = round(self._scroll(500, 0.2))
            pygame.draw.lines(screen, mix(part.accent, (255, 255, 255), 0.5), False,
                              [(x, 60), (x - 30, 170), (x + 5, 180), (x - 40, 330)], 3)

    def _core(self, screen, part):
        pulse = (self.time * 90) % 130
        for i in range(5):
            radius = round(60 + i * 130 + pulse)
            pygame.draw.circle(screen, mix(part.sky, part.accent, 0.35),
                               (680, 270), radius, 3)

    def render_ground(self, screen, number: int = 1, inverted: bool = False):
        part = PARTS[number - 1]
        floor = pygame.Rect(0, GROUND_Y, SCREEN_WIDTH, SCREEN_HEIGHT - GROUND_Y)
        pygame.draw.rect(screen, mix(part.sky, (0, 0, 0), 0.45), floor)
        pygame.draw.line(screen, part.accent, (0, GROUND_Y), (SCREEN_WIDTH, GROUND_Y), 4)
        offset = -(self.distance % 40)
        for i in range(SCREEN_WIDTH // 40 + 2):
            x = round(offset + i * 40)
            pygame.draw.line(screen, mix(part.sky, part.accent, 0.35),
                             (x + 24, GROUND_Y + 4), (x, SCREEN_HEIGHT), 2)
        if inverted:  # con la gravedad invertida el peligro está en el techo
            for i in range(SCREEN_WIDTH // SPIKE):
                x = i * SPIKE
                pygame.draw.polygon(screen, part.accent,
                                    [(x, 0), (x + SPIKE, 0), (x + SPIKE // 2, 14)])
