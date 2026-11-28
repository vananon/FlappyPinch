"""Física del pájaro: gravedad (normal o invertida), aleteo, puntería y límites."""
import math

import pygame

from flappypinch.constants import BIRD_RADIUS, BIRD_X, FLAP_SPEED, GRAVITY, GROUND_Y


class Bird:
    def __init__(self, y: float):
        self.x = float(BIRD_X)
        self.y = float(y)
        self.speed = 0.0
        self.direction = 1  # 1: cae hacia abajo; -1: gravedad invertida
        self.aim = 0.0      # grados del pico: negativo arriba, positivo abajo

    @property
    def on_danger_edge(self) -> bool:
        """El borde hacia el que cae hace daño: el suelo, o el techo si está invertido."""
        if self.direction > 0:
            return self.y >= GROUND_Y - BIRD_RADIUS
        return self.y <= BIRD_RADIUS

    def set_gravity(self, direction: int):
        if direction != self.direction:
            self.direction = direction
            self.speed = 0.0

    def muzzle(self):
        """Punta del pico, de donde salen las balas."""
        angle = math.radians(self.aim)
        return (self.x + BIRD_RADIUS * math.cos(angle),
                self.y + BIRD_RADIUS * math.sin(angle))

    def flap(self):
        self.speed = FLAP_SPEED * self.direction

    def update(self, dt: float):
        self.speed += GRAVITY * self.direction * dt
        self.y += self.speed * dt
        if self.y < BIRD_RADIUS:
            self.y, self.speed = float(BIRD_RADIUS), 0.0
        elif self.y > GROUND_Y - BIRD_RADIUS:
            self.y, self.speed = float(GROUND_Y - BIRD_RADIUS), 0.0

    def render(self, screen):
        size = BIRD_RADIUS * 2 + 24
        sprite = pygame.Surface((size, size), pygame.SRCALPHA)
        x = y = size // 2
        pygame.draw.circle(sprite, (250, 205, 45), (x, y), BIRD_RADIUS)
        # El ala sube mientras el pájaro impulsa contra la gravedad.
        wing_y = y - 6 if self.speed * self.direction < 0 else y + 3
        pygame.draw.ellipse(sprite, (255, 235, 150), (x - 17, wing_y, 20, 11))
        pygame.draw.circle(sprite, "white", (x + 7, y - 6), 6)
        pygame.draw.circle(sprite, "black", (x + 9, y - 6), 3)
        pygame.draw.polygon(sprite, (235, 120, 35),
                            [(x + 13, y), (x + 28, y + 4), (x + 13, y + 9)])
        if self.direction < 0:
            sprite = pygame.transform.flip(sprite, False, True)
        if self.aim:  # pygame gira en sentido antihorario
            sprite = pygame.transform.rotate(sprite, -self.aim)
        screen.blit(sprite, sprite.get_rect(center=(round(self.x), round(self.y))))
