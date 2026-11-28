"""Objetos recogibles, enemigos y balas."""
import math
import random
from enum import Enum, auto

import pygame

from constants import (AIM_TOLERANCE, BULLET_RADIUS,BULLET_SPEED, ENEMY_EXTRA_SPEED,
                       ENEMY_INTERVALS, ENEMY_RADIUS, GROUND_Y, ITEM_CHANCE,
                       ITEM_RADIUS, ITEM_WEIGHTS, LEVELS, SCREEN_WIDTH, Level)


class ItemKind(Enum):
    AMMO = auto()
    HEAL = auto()
    SHIELD = auto()


def draw_heart(screen, x, y, size, color):
    half = size // 2
    pygame.draw.circle(screen, color, (x - half // 2, y - half // 3), half // 2 + 1)
    pygame.draw.circle(screen, color, (x + half // 2, y - half // 3), half // 2 + 1)
    pygame.draw.polygon(screen, color,
                        [(x - half, y - half // 4), (x + half, y - half // 4), (x, y + half)])


class Entity:
    radius = 0

    def __init__(self, x: float, y: float):
        self.x = float(x)
        self.y = float(y)

    def touches(self, x: float, y: float, radius: float) -> bool:
        return math.hypot(self.x - x, self.y - y) < self.radius + radius


class Item(Entity):
    radius = ITEM_RADIUS
    COLORS = {ItemKind.AMMO: (245, 160, 40), ItemKind.HEAL: (250, 250, 250),
              ItemKind.SHIELD: (60, 110, 220)}

    def __init__(self, kind: ItemKind, x: float, y: float):
        super().__init__(x, y)
        self.kind = kind

    def render(self, screen):
        x, y = round(self.x), round(self.y)
        pygame.draw.circle(screen, self.COLORS[self.kind], (x, y), self.radius)
        pygame.draw.circle(screen, (40, 40, 60), (x, y), self.radius, 2)
        if self.kind is ItemKind.HEAL:
            draw_heart(screen, x, y, 18, (220, 40, 60))
        elif self.kind is ItemKind.AMMO:
            for dx in (-6, 0, 6):
                pygame.draw.rect(screen, (60, 40, 20), (x + dx - 2, y - 7, 4, 14),
                                 border_radius=2)
        else:
            pygame.draw.polygon(screen, "white", [(x - 7, y - 7), (x + 7, y - 7),
                                                  (x + 6, y + 2), (x, y + 8), (x - 6, y + 2)])


class Enemy(Entity):
    radius = ENEMY_RADIUS

    def render(self, screen):
        x, y = round(self.x), round(self.y)
        for side in (-1, 1):  # cuernos
            pygame.draw.polygon(screen, (90, 30, 110), [(x + side * 6, y - 14),
                                (x + side * 17, y - 25), (x + side * 15, y - 8)])
        pygame.draw.circle(screen, (150, 55, 165), (x, y), self.radius)
        for side in (-1, 1):  # ojos
            pygame.draw.circle(screen, "white", (x + side * 6, y - 3), 5)
            pygame.draw.circle(screen, (200, 20, 20), (x + side * 6 - 1, y - 2), 2)
        pygame.draw.line(screen, "black", (x - 7, y + 9), (x + 7, y + 9), 3)


class Bullet(Entity):
    radius = BULLET_RADIUS

    def render(self, screen):
        center = (round(self.x), round(self.y))
        pygame.draw.circle(screen, (255, 120, 30), center, self.radius)
        pygame.draw.circle(screen, (90, 35, 5), center, self.radius, 2)


class ObjectField:
    def __init__(self, rng: random.Random | None = None):
        self.rng = rng or random.Random()
        self.items: list[Item] = []
        self.enemies: list[Enemy] = []
        self.bullets: list[Bullet] = []
        self.enemy_timer = 0.0

    def on_new_pipe(self, pipe, level: Level):
        """A veces deja un objeto a medio camino de la tubería siguiente."""
        if self.rng.random() >= ITEM_CHANCE:
            return
        names = list(ITEM_WEIGHTS)
        name = self.rng.choices(names, [ITEM_WEIGHTS[n] for n in names])[0]
        x = pipe.x + pipe.width + (level.spacing - pipe.width) / 2
        # A la altura del hueco anterior, para que sea alcanzable.
        self.items.append(Item(ItemKind[name], x, pipe.gap_y))

    def spawn_bullet(self, x: float, y: float):
        self.bullets.append(Bullet(x, y))

    def has_target(self, x: float, y: float) -> bool:
        """True si hay un enemigo visible, adelante y casi a la misma altura."""
        return any(x < enemy.x < SCREEN_WIDTH and abs(enemy.y - y) <= AIM_TOLERANCE
                   for enemy in self.enemies)

    def update(self, dt: float, level_number: int):
        speed = LEVELS[level_number - 1].speed
        for item in self.items:
            item.x -= speed * dt
        for enemy in self.enemies:
            enemy.x -= (speed + ENEMY_EXTRA_SPEED) * dt
        for bullet in self.bullets:
            bullet.x += BULLET_SPEED * dt
        self.items = [i for i in self.items if i.x + i.radius > 0]
        self.enemies = [e for e in self.enemies if e.x + e.radius > 0]
        self.bullets = [b for b in self.bullets if b.x < SCREEN_WIDTH]

        self.enemy_timer += dt
        if self.enemy_timer >= ENEMY_INTERVALS[level_number - 1]:
            self.enemy_timer = 0.0
            y = self.rng.randint(60, GROUND_Y - 60)
            self.enemies.append(Enemy(SCREEN_WIDTH + ENEMY_RADIUS, y))

    def resolve_bullets(self, pipes) -> int:
        """Aplica los impactos de las balas y devuelve los enemigos derrotados."""
        defeated = 0
        for bullet in list(self.bullets):
            if any(p.collides(bullet.x, bullet.y, bullet.radius) for p in pipes):
                self.bullets.remove(bullet)
                continue
            for enemy in self.enemies:
                if enemy.touches(bullet.x, bullet.y, bullet.radius):
                    self.enemies.remove(enemy)
                    self.bullets.remove(bullet)
                    defeated += 1
                    break
        return defeated

    def render(self, screen):
        for entity in (*self.items, *self.enemies, *self.bullets):
            entity.render(screen)
