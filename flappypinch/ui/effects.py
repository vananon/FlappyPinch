"""Efectos: destellos y partículas."""
import math
import random

import pygame

from flappypinch.constants import SCREEN_HEIGHT, SCREEN_WIDTH

FLASH_MAX_ALPHA = 90   # suave a propósito: sin destellos agresivos
FLASH_SECONDS = 0.45
PARTICLE_SECONDS = 0.6


class Effects:
    def __init__(self):
        self.rng = random.Random()
        self.flash_time = 0.0
        self.flash_color = (255, 255, 255)
        self.particles = []  # [x, y, vx, vy, vida, color]
        self.overlay = None

    @property
    def active(self) -> bool:
        return self.flash_time > 0 or bool(self.particles)

    def flash(self, color):
        self.flash_color = color
        self.flash_time = FLASH_SECONDS

    def burst(self, x, y, color, count=18):
        for _ in range(count):
            angle = self.rng.uniform(0, math.tau)
            force = self.rng.uniform(60, 240)
            self.particles.append([x, y, force * math.cos(angle), force * math.sin(angle),
                                   PARTICLE_SECONDS, color])

    def update(self, dt: float):
        self.flash_time = max(0.0, self.flash_time - dt)
        for particle in self.particles:
            particle[0] += particle[2] * dt
            particle[1] += particle[3] * dt
            particle[4] -= dt
        self.particles = [p for p in self.particles if p[4] > 0]

    def render(self, screen):
        for x, y, _, _, life, color in self.particles:
            size = max(2, round(7 * life / PARTICLE_SECONDS))
            pygame.draw.rect(screen, color, (round(x), round(y), size, size))
        if self.flash_time > 0:
            if self.overlay is None:
                self.overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            self.overlay.fill(self.flash_color)
            self.overlay.set_alpha(round(FLASH_MAX_ALPHA * self.flash_time / FLASH_SECONDS))
            screen.blit(self.overlay, (0, 0))
