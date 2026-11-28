"""Física del pájaro: gravedad, aleteo y límites de la pantalla."""
import pygame

from constants import BIRD_RADIUS, BIRD_X, FLAP_SPEED, GRAVITY, GROUND_Y


class Bird:
    def __init__(self, y: float):
        self.x = BIRD_X
        self.y = float(y)
        self.speed = 0.0

    @property
    def on_ground(self) -> bool:
        return self.y >= GROUND_Y - BIRD_RADIUS

    def flap(self):
        self.speed = FLAP_SPEED

    def update(self, dt: float):
        self.speed += GRAVITY * dt
        self.y += self.speed * dt
        if self.y < BIRD_RADIUS:
            self.y, self.speed = BIRD_RADIUS, 0.0
        elif self.on_ground:
            self.y, self.speed = GROUND_Y - BIRD_RADIUS, 0.0

    def render(self, screen):
        x, y = self.x, round(self.y)
        pygame.draw.circle(screen, (250, 205, 45), (x, y), BIRD_RADIUS)
        # El ala sube mientras el pájaro asciende.
        wing_y = y - 6 if self.speed < 0 else y + 3
        pygame.draw.ellipse(screen, (255, 235, 150), (x - 17, wing_y, 20, 11))
        pygame.draw.circle(screen, "white", (x + 7, y - 6), 6)
        pygame.draw.circle(screen, "black", (x + 9, y - 6), 3)
        pygame.draw.polygon(screen, (235, 120, 35),
                            [(x + 13, y), (x + 28, y + 4), (x + 13, y + 9)])
