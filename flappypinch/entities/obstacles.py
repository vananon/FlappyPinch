"""Obstáculos: pilares (fijos o móviles), sierras, meteoritos y portales."""
import math

import pygame

from flappypinch.constants import (GROUND_Y, METEOR_EXTRA_SPEED, METEOR_FALL_SPEED,
                                   METEOR_RADIUS, PILLAR_WIDTH, SAW_RADIUS)


def circle_hits_rect(x, y, radius, rect) -> bool:
    left, top, width, height = rect
    dx = x - max(left, min(x, left + width))
    dy = y - max(top, min(y, top + height))
    return dx * dx + dy * dy < radius * radius


class Obstacle:
    scores = True  # superarlo suma un punto

    def __init__(self, x: float):
        self.x = float(x)
        self.age = 0.0
        self.passed = False

    @property
    def right(self) -> float:
        raise NotImplementedError

    @property
    def offscreen(self) -> bool:
        return self.right <= 0

    def update(self, dt: float, speed: float):
        self.age += dt
        self.x -= speed * dt

    def pass_by(self, bird_x: float) -> bool:
        """True una sola vez, cuando el pájaro lo deja atrás."""
        if self.scores and not self.passed and self.right < bird_x:
            self.passed = True
            return True
        return False

    def collides(self, x: float, y: float, radius: float) -> bool:
        raise NotImplementedError


def wave(center, amp, age, period):
    return center + amp * math.sin(math.tau * age / period) if amp else center


class Pillar(Obstacle):
    width = PILLAR_WIDTH

    def __init__(self, x, gap_y, gap, amp=0, period=3.0):
        super().__init__(x)
        self.center_y = gap_y
        self.gap_y = gap_y  # centro actual del hueco
        self.gap = gap
        self.amp = amp
        self.period = period

    @property
    def right(self):
        return self.x + self.width

    def update(self, dt, speed):
        super().update(dt, speed)
        self.gap_y = wave(self.center_y, self.amp, self.age, self.period)

    def rects(self):
        """(x, y, ancho, alto) de los tramos superior e inferior."""
        top = round(self.gap_y - self.gap / 2)
        bottom = round(self.gap_y + self.gap / 2)
        x = round(self.x)
        return (x, 0, self.width, top), (x, bottom, self.width, GROUND_Y - bottom)

    def collides(self, x, y, radius):
        return any(circle_hits_rect(x, y, radius, rect) for rect in self.rects())

    def render(self, screen, accent=(40, 200, 255)):
        for rect in self.rects():
            pygame.draw.rect(screen, (10, 10, 22), rect)
            pygame.draw.rect(screen, accent, rect, 3)


class Saw(Obstacle):
    radius = SAW_RADIUS

    def __init__(self, x, y, amp=0, period=2.5):
        super().__init__(x)
        self.center_y = y
        self.y = float(y)
        self.amp = amp
        self.period = period

    @property
    def right(self):
        return self.x + self.radius

    def update(self, dt, speed):
        super().update(dt, speed)
        self.y = wave(self.center_y, self.amp, self.age, self.period)

    def collides(self, x, y, radius):
        return math.hypot(self.x - x, self.y - y) < self.radius + radius

    def render(self, screen, accent=(40, 200, 255)):
        spin = self.age * 6
        points = []
        for i in range(24):
            reach = self.radius + (5 if i % 2 == 0 else -6)
            angle = spin + math.tau * i / 24
            points.append((self.x + reach * math.cos(angle),
                           self.y + reach * math.sin(angle)))
        pygame.draw.polygon(screen, (200, 205, 220), points)
        pygame.draw.polygon(screen, accent, points, 2)
        pygame.draw.circle(screen, (25, 25, 40), (round(self.x), round(self.y)), 11)


class Meteor(Obstacle):
    radius = METEOR_RADIUS
    scores = False

    def __init__(self, x, y, vx=METEOR_EXTRA_SPEED, vy=METEOR_FALL_SPEED):
        super().__init__(x)
        self.y = float(y)
        self.vx = vx  # velocidad propia, además del avance del escenario
        self.vy = vy

    @property
    def right(self):
        return self.x + self.radius

    def update(self, dt, speed):
        super().update(dt, speed + self.vx)
        self.y += self.vy * dt

    def collides(self, x, y, radius):
        return math.hypot(self.x - x, self.y - y) < self.radius + radius

    def render(self, screen, accent=(40, 200, 255)):
        center = (round(self.x), round(self.y))
        for i in (3, 2, 1):  # estela
            pygame.draw.circle(screen, (120 + 30 * (3 - i), 60, 30),
                               (center[0] + 16 * i, center[1] - 3 * i), self.radius - 5 * i)
        pygame.draw.circle(screen, (150, 90, 70), center, self.radius)
        pygame.draw.circle(screen, accent, center, self.radius, 3)


class Portal(Obstacle):
    """Puerta de toda la altura: no se puede esquivar. No hace daño."""
    width = 36
    scores = False

    def __init__(self, x, kind: str, value: float):
        super().__init__(x)
        self.kind = kind    # "gravity" o "speed"
        self.value = value  # gravedad: 1 o -1; velocidad: multiplicador
        self.used = False

    @property
    def right(self):
        return self.x + self.width

    def trigger(self, bird_x: float) -> bool:
        if not self.used and self.x <= bird_x:
            self.used = True
            return True
        return False

    def collides(self, x, y, radius):
        return False

    def color(self):
        if self.kind == "speed":
            return (255, 150, 30) if self.value > 1 else (80, 220, 255)
        return (255, 225, 40) if self.value < 0 else (70, 140, 255)

    def render(self, screen, accent=(40, 200, 255)):
        rect = pygame.Rect(round(self.x), 6, self.width, GROUND_Y - 12)
        pygame.draw.ellipse(screen, self.color(), rect, 6)
        pygame.draw.ellipse(screen, "white", rect.inflate(-16, -30), 2)
