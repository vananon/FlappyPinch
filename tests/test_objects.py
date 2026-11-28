"""Pruebas de corazones, munición, escudo, objetos y enemigos."""
import os
import random

os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame
import pytest

from constants import (AIM_TOLERANCE, AMMO_PICKUP, ENEMY_INTERVALS, ENEMY_POINTS, GROUND_Y,
                       HIT_INVULNERABLE_SECONDS, KNOCKOUT_PENALTY, LEVELS,
                       MAX_AMMO, MAX_HEARTS, READY_SECONDS, RESPAWN_SECONDS,
                       SHIELD_SECONDS, START_AMMO)
from game import Game, State
from inventory import Inventory
from objects import Bullet, Enemy, Item, ItemKind, ObjectField
from pipe import Pipe


# --- inventario ---

def test_starts_with_five_hearts_and_some_ammo():
    inventory = Inventory()
    assert (inventory.hearts, inventory.ammo, inventory.shield) == (5, START_AMMO, 0)
    assert MAX_HEARTS == 5


def test_heal_adds_one_heart_up_to_the_maximum():
    inventory = Inventory()
    inventory.hearts = 3
    inventory.collect(ItemKind.HEAL)
    assert inventory.hearts == 4
    inventory.collect(ItemKind.HEAL)
    inventory.collect(ItemKind.HEAL)
    assert inventory.hearts == MAX_HEARTS


def test_ammo_pickup_is_capped():
    inventory = Inventory()
    inventory.collect(ItemKind.AMMO)
    assert inventory.ammo == START_AMMO + AMMO_PICKUP
    for _ in range(10):
        inventory.collect(ItemKind.AMMO)
    assert inventory.ammo == MAX_AMMO


def test_shield_lasts_for_a_limited_time():
    inventory = Inventory()
    inventory.collect(ItemKind.SHIELD)
    assert inventory.shield == SHIELD_SECONDS and inventory.shielded
    inventory.update(SHIELD_SECONDS + 1)
    assert inventory.shield == 0 and not inventory.shielded


def test_throwing_spends_ammo_and_stops_at_zero():
    inventory = Inventory()
    assert all(inventory.use_ammo() for _ in range(START_AMMO))
    assert inventory.use_ammo() is False and inventory.ammo == 0


# --- objetos en el mundo ---

def test_items_appear_between_pipes():
    objects = ObjectField(random.Random(3))
    pipe = Pipe(x=800, gap_y=300, gap=200)
    for _ in range(200):
        objects.on_new_pipe(pipe, LEVELS[0])
    assert {item.kind for item in objects.items} == set(ItemKind)
    assert len(objects.items) < 200  # no aparece uno en cada tubería
    for item in objects.items:
        assert pipe.x + pipe.width < item.x < pipe.x + LEVELS[0].spacing
        assert item.y == pipe.gap_y


def test_enemies_appear_on_a_timer_that_gets_shorter():
    assert all(b < a for a, b in zip(ENEMY_INTERVALS, ENEMY_INTERVALS[1:]))
    objects = ObjectField(random.Random(1))
    objects.update(ENEMY_INTERVALS[0] - 0.1, level_number=1)
    assert objects.enemies == []
    objects.update(0.2, level_number=1)
    assert len(objects.enemies) == 1
    assert 0 < objects.enemies[0].y < GROUND_Y


def test_bullet_destroys_an_enemy():
    objects = ObjectField(random.Random(1))
    objects.enemies = [Enemy(x=400, y=200)]
    objects.bullets = [Bullet(x=390, y=200)]
    assert objects.resolve_bullets(pipes=[]) == 1
    assert objects.enemies == [] and objects.bullets == []


def test_pipes_block_bullets():
    objects = ObjectField(random.Random(1))
    pipe = Pipe(x=380, gap_y=450, gap=100)
    objects.enemies = [Enemy(x=600, y=200)]
    objects.bullets = [Bullet(x=400, y=200)]
    assert objects.resolve_bullets(pipes=[pipe]) == 0
    assert objects.bullets == [] and len(objects.enemies) == 1


def test_offscreen_objects_are_removed():
    objects = ObjectField(random.Random(1))
    objects.items = [Item(ItemKind.HEAL, x=1, y=200)]
    objects.enemies = [Enemy(x=1, y=200)]
    objects.bullets = [Bullet(x=799, y=200)]
    objects.update(0.5, level_number=1)
    assert (objects.items, objects.enemies, objects.bullets) == ([], [], [])


# --- reglas dentro del juego ---

@pytest.fixture
def game():
    game = Game()
    game.start_session()
    game.update(READY_SECONDS)
    game.invulnerable = 0
    game.bird.y = 300
    yield game
    pygame.quit()


def wall(game):
    """Tubería encima del pájaro cuyo hueco queda lejos de él."""
    return Pipe(x=game.bird.x - 10, gap_y=100, gap=100)


def press_space(game):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    game.update(1 / 60)


def test_pipe_hit_costs_one_heart_and_play_continues(game):
    game.field.pipes = [wall(game)]
    game.update(1 / 60)
    assert game.state is State.PLAYING
    assert game.inventory.hearts == MAX_HEARTS - 1
    assert game.invulnerable == HIT_INVULNERABLE_SECONDS
    game.update(1 / 60)  # sigue dentro de la tubería: no pierde otro corazón
    assert game.inventory.hearts == MAX_HEARTS - 1


def test_ground_hit_costs_one_heart_and_bounces(game):
    game.bird.y = 10_000
    game.update(1 / 60)
    assert game.inventory.hearts == MAX_HEARTS - 1
    assert game.bird.speed < 0


def test_losing_all_hearts_respawns_with_full_health_and_a_penalty(game):
    game.inventory.hearts = 1
    game.session.score = KNOCKOUT_PENALTY + 4
    game.field.pipes = [wall(game)]
    game.update(1 / 60)
    assert game.state is State.RESPAWN
    assert game.session.crashes == 1 and game.session.score == 4
    game.update(RESPAWN_SECONDS)
    assert game.state is State.PLAYING and game.inventory.hearts == MAX_HEARTS


def test_penalty_never_makes_the_score_negative(game):
    game.inventory.hearts = 1
    game.field.pipes = [wall(game)]
    game.update(1 / 60)
    assert game.session.score == 0


def test_shield_passes_through_pipes_and_ground(game):
    game.inventory.collect(ItemKind.SHIELD)
    game.field.pipes = [wall(game)]
    game.update(1 / 60)
    game.bird.y = 10_000
    game.update(1 / 60)
    assert game.inventory.hearts == MAX_HEARTS


def test_expiring_shield_leaves_a_grace_period_inside_a_pipe(game):
    game.inventory.shield = 0.01
    game.field.pipes = [wall(game)]
    game.update(1 / 30)
    assert not game.inventory.shielded
    assert game.inventory.hearts == MAX_HEARTS
    assert game.invulnerable == HIT_INVULNERABLE_SECONDS


def test_enemy_hit_costs_one_heart(game):
    game.objects.enemies = [Enemy(x=game.bird.x, y=game.bird.y)]
    game.update(1 / 60)
    assert game.inventory.hearts == MAX_HEARTS - 1
    assert game.objects.enemies == []


def test_shield_destroys_enemies_without_damage(game):
    game.inventory.collect(ItemKind.SHIELD)
    game.objects.enemies = [Enemy(x=game.bird.x, y=game.bird.y)]
    game.update(1 / 60)
    assert game.inventory.hearts == MAX_HEARTS and game.objects.enemies == []


def test_touching_an_item_collects_it(game):
    game.inventory.hearts = 2
    game.objects.items = [Item(ItemKind.HEAL, x=game.bird.x, y=game.bird.y)]
    game.update(1 / 60)
    assert game.inventory.hearts == 3 and game.objects.items == []


def test_flap_throws_a_bullet_only_with_an_enemy_ahead(game):
    press_space(game)
    assert game.objects.bullets == [] and game.inventory.ammo == START_AMMO
    game.objects.enemies = [Enemy(x=700, y=game.bird.y)]
    press_space(game)
    assert len(game.objects.bullets) == 1
    assert game.inventory.ammo == START_AMMO - 1


@pytest.mark.parametrize("dx, dy", [(480, AIM_TOLERANCE + 30), (480, -AIM_TOLERANCE - 30),
                                    (-100, 0)])
def test_no_ammo_wasted_on_enemies_out_of_aim(game, dx, dy):
    game.objects.enemies = [Enemy(x=game.bird.x + dx, y=game.bird.y + dy)]
    press_space(game)
    assert game.objects.bullets == [] and game.inventory.ammo == START_AMMO


def test_only_one_bullet_in_the_air_at_a_time(game):
    game.objects.enemies = [Enemy(x=700, y=game.bird.y)]
    press_space(game)
    press_space(game)
    assert len(game.objects.bullets) == 1
    assert game.inventory.ammo == START_AMMO - 1


def test_no_bullet_without_ammo(game):
    game.inventory.ammo = 0
    game.objects.enemies = [Enemy(x=700, y=game.bird.y)]
    press_space(game)
    assert game.objects.bullets == []


def test_defeating_an_enemy_scores_points(game):
    game.objects.enemies = [Enemy(x=400, y=200)]
    game.objects.bullets = [Bullet(x=390, y=200)]
    game.update(1 / 60)
    assert game.session.score == ENEMY_POINTS


def test_new_session_resets_inventory_and_objects(game):
    game.inventory.hearts = 1
    game.objects.enemies = [Enemy(x=700, y=100)]
    game.start_session()
    assert game.inventory.hearts == MAX_HEARTS and game.objects.enemies == []


def test_renders_every_object(game):
    game.inventory.collect(ItemKind.SHIELD)
    game.objects.items = [Item(kind, x=300 + 80 * i, y=200) for i, kind in enumerate(ItemKind)]
    game.objects.enemies = [Enemy(x=600, y=300)]
    game.objects.bullets = [Bullet(x=400, y=300)]
    game.render()
