"""Tuberías: generación, movimiento, puntaje y colisiones."""
import random

import pygame

from constants import GROUND_Y, PIPE_MARGIN, PIPE_WIDTH, SCREEN_WIDTH, Level


class Pipe:
    width = PIPE_WIDTH

    def __init__(self, x: float, gap_y: float, gap: int):
        self.x = float(x)
        self.gap_y = gap_y  # centro del hueco
        self.gap = gap
        self.passed = False

    def rects(self):
        top = round(self.gap_y - self.gap / 2)
        bottom = round(self.gap_y + self.gap / 2)
        x = round(self.x)
        return (pygame.Rect(x, 0, self.width, top),
                pygame.Rect(x, bottom, self.width, GROUND_Y - bottom))

    def collides(self, x: float, y: float, radius: float) -> bool:
        """Colisión círculo-rectángulo contra los dos tramos."""
        for rect in self.rects():
            dx = x - max(rect.left, min(x, rect.right))
            dy = y - max(rect.top, min(y, rect.bottom))
            if dx * dx + dy * dy < radius * radius:
                return True
        return False

    def render(self, screen):
        top, bottom = self.rects()
        caps = (pygame.Rect(top.x - 5, top.bottom - 22, self.width + 10, 22),
                pygame.Rect(bottom.x - 5, bottom.top, self.width + 10, 22))
        for rect in (top, bottom, *caps):
            pygame.draw.rect(screen, (85, 170, 60), rect)
            pygame.draw.rect(screen, (45, 100, 35), rect, 3)


class PipeField:
    def __init__(self, rng: random.Random | None = None):
        self.rng = rng or random.Random()
        self.pipes: list[Pipe] = []

    def update(self, dt: float, level: Level, bird_x: float) -> int:
        """Avanza las tuberías y devuelve cuántas se superaron en este paso."""
        points = 0
        for pipe in self.pipes:
            pipe.x -= level.speed * dt
            if not pipe.passed and pipe.x + pipe.width < bird_x:
                pipe.passed = True
                points += 1
        self.pipes = [p for p in self.pipes if p.x + p.width > 0]
        if not self.pipes or self.pipes[-1].x <= SCREEN_WIDTH - level.spacing:
            self.pipes.append(self._new_pipe(level))
        return points

    def _new_pipe(self, level: Level) -> Pipe:
        lowest = PIPE_MARGIN + level.gap // 2
        highest = GROUND_Y - PIPE_MARGIN - level.gap // 2
        return Pipe(SCREEN_WIDTH, self.rng.randint(lowest, highest), level.gap)

    def render(self, screen):
        for pipe in self.pipes:
            pipe.render(screen)
