"""Fondo con desplazamiento horizontal, dibujado sin imágenes."""
import pygame

from constants import GROUND_Y, SCREEN_HEIGHT, SCREEN_WIDTH

SKY = (112, 197, 206)
CLOUDS = ((60, 90), (330, 160), (600, 70))
CLOUD_SPAN = SCREEN_WIDTH + 150  # distancia tras la que se repiten las nubes
STRIPE = 40


class Background:
    def __init__(self):
        self.distance = 0.0

    def update(self, dt: float, speed: float):
        self.distance += speed * dt

    def render(self, screen):
        screen.fill(SKY)
        # Las nubes avanzan más despacio que el suelo (efecto de profundidad).
        for x, y in CLOUDS:
            cx = (x - self.distance * 0.25) % CLOUD_SPAN - 100
            for dx, dy, radius in ((0, 0, 26), (28, -12, 32), (60, 0, 24)):
                pygame.draw.circle(screen, (235, 248, 250), (round(cx + dx), y + dy), radius)

    def render_ground(self, screen):
        pygame.draw.rect(screen, (222, 196, 120),
                         (0, GROUND_Y, SCREEN_WIDTH, SCREEN_HEIGHT - GROUND_Y))
        pygame.draw.rect(screen, (120, 190, 70), (0, GROUND_Y, SCREEN_WIDTH, 14))
        offset = -(self.distance % STRIPE)
        for i in range(SCREEN_WIDTH // STRIPE + 2):
            x = round(offset + i * STRIPE)
            pygame.draw.line(screen, (90, 150, 50), (x + 12, GROUND_Y), (x, GROUND_Y + 13), 6)
