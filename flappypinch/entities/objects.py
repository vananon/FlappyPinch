"""Objetos recogibles, enemigos y balas."""
import math
from enum import Enum, auto

import pygame

from flappypinch.constants import (BULLET_RADIUS, BULLET_SPEED, ENEMY_EXTRA_SPEED,
                                   ENEMY_RADIUS, GROUND_Y, ITEM_RADIUS, SCREEN_WIDTH)


class ItemKind(Enum):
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
    COLORS = {ItemKind.HEAL: (250, 250, 250), ItemKind.SHIELD: (60, 110, 220)}

    def __init__(self, kind: ItemKind, x: float, y: float):
        super().__init__(x, y)
        self.kind = kind

    def render(self, screen):
        x, y = round(self.x), round(self.y)
        pygame.draw.circle(screen, self.COLORS[self.kind], (x, y), self.radius)
        pygame.draw.circle(screen, (40, 40, 60), (x, y), self.radius, 2)
        if self.kind is ItemKind.HEAL:
            draw_heart(screen, x, y, 18, (220, 40, 60))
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

    def __init__(self, x: float, y: float, angle: float = 0.0):
        super().__init__(x, y)
        self.vx = BULLET_SPEED * math.cos(math.radians(angle))
        self.vy = BULLET_SPEED * math.sin(math.radians(angle))

    def update(self, dt: float):
        self.x += self.vx * dt
        self.y += self.vy * dt

    @property
    def offscreen(self) -> bool:
        return self.x >= SCREEN_WIDTH or not 0 <= self.y <= GROUND_Y

    def render(self, screen):
        center = (round(self.x), round(self.y))
        pygame.draw.circle(screen, (255, 120, 30), center, self.radius)
        pygame.draw.circle(screen, (90, 35, 5), center, self.radius, 2)


class ObjectField:
    def __init__(self):
        self.items: list[Item] = []
        self.enemies: list[Enemy] = []
        self.bullets: list[Bullet] = []

    def spawn_item(self, name: str, y: float):
        self.items.append(Item(ItemKind[name], SCREEN_WIDTH + ITEM_RADIUS, y))

    def spawn_enemy(self, y: float):
        self.enemies.append(Enemy(SCREEN_WIDTH + ENEMY_RADIUS, y))

    def spawn_bullet(self, x: float, y: float, angle: float = 0.0):
        self.bullets.append(Bullet(x, y, angle))

    def update(self, dt: float, speed: float):
        for item in self.items:
            item.x -= speed * dt
        for enemy in self.enemies:
            enemy.x -= (speed + ENEMY_EXTRA_SPEED) * dt
        for bullet in self.bullets:
            bullet.update(dt)
        self.items = [i for i in self.items if i.x + i.radius > 0]
        self.enemies = [e for e in self.enemies if e.x + e.radius > 0]
        self.bullets = [b for b in self.bullets if not b.offscreen]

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
