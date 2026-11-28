"""Pruebas de corazones, munición, escudo, objetos y enemigos."""
import os

os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame
import pytest

from constants import (AIM_TOLERANCE, AMMO_PICKUP, ENEMY_POINTS,
                       HIT_INVULNERABLE_SECONDS, KNOCKOUT_PENALTY, MAX_AMMO,
                       MAX_HEARTS, READY_SECONDS, RESPAWN_SECONDS, SHIELD_SECONDS,
                       START_AMMO)
from game import Game, State
from inventory import Inventory
from objects import Bullet, Enemy, Item, ItemKind, ObjectField
from obstacles import Meteor, Pillar, Portal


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

def test_bullet_destroys_an_enemy():
    objects = ObjectField()
    objects.enemies = [Enemy(x=400, y=200)]
    objects.bullets = [Bullet(x=390, y=200)]
    assert objects.resolve_bullets(pipes=[]) == 1
    assert objects.enemies == [] and objects.bullets == []


def test_pipes_block_bullets():
    objects = ObjectField()
    pipe = Pillar(x=380, gap_y=450, gap=100)
    objects.enemies = [Enemy(x=600, y=200)]
    objects.bullets = [Bullet(x=400, y=200)]
    assert objects.resolve_bullets(pipes=[pipe]) == 0
    assert objects.bullets == [] and len(objects.enemies) == 1


def test_offscreen_objects_are_removed():
    objects = ObjectField()
    objects.items = [Item(ItemKind.HEAL, x=1, y=200)]
    objects.enemies = [Enemy(x=1, y=200)]
    objects.bullets = [Bullet(x=799, y=200)]
    objects.update(0.5, speed=160)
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
    return Pillar(x=game.bird.x - 10, gap_y=100, gap=100)


def press_space(game):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    game.update(1 / 60)


def test_pipe_hit_costs_one_heart_and_play_continues(game):
    game.obstacles = [wall(game)]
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
    game.obstacles = [wall(game)]
    game.update(1 / 60)
    assert game.state is State.RESPAWN
    assert game.session.crashes == 1 and game.session.score == 4
    game.update(RESPAWN_SECONDS)
    assert game.state is State.PLAYING and game.inventory.hearts == MAX_HEARTS


def test_penalty_never_makes_the_score_negative(game):
    game.inventory.hearts = 1
    game.obstacles = [wall(game)]
    game.update(1 / 60)
    assert game.session.score == 0


def test_shield_passes_through_pipes_and_ground(game):
    game.inventory.collect(ItemKind.SHIELD)
    game.obstacles = [wall(game)]
    game.update(1 / 60)
    game.bird.y = 10_000
    game.update(1 / 60)
    assert game.inventory.hearts == MAX_HEARTS


def test_expiring_shield_leaves_a_grace_period_inside_a_pipe(game):
    game.inventory.shield = 0.01
    game.obstacles = [wall(game)]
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


def test_meteor_hit_costs_a_heart_and_breaks_the_meteor(game):
    game.obstacles = [Meteor(x=game.bird.x, y=game.bird.y)]
    game.update(1 / 60)
    assert game.inventory.hearts == MAX_HEARTS - 1 and game.obstacles == []


def test_gravity_portal_inverts_the_bird_with_a_grace_period(game):
    game.obstacles = [Portal(game.bird.x + 1, "gravity", -1)]
    game.update(1 / 60)
    assert game.bird.direction == -1 and game.invulnerable > 0
    assert game.inventory.hearts == MAX_HEARTS


def test_ceiling_hurts_with_inverted_gravity(game):
    game.bird.set_gravity(-1)
    game.bird.y = -100
    game.update(1 / 60)
    assert game.inventory.hearts == MAX_HEARTS - 1 and game.bird.speed > 0


def test_speed_portal_changes_the_scroll_speed(game):
    game.obstacles = [Portal(game.bird.x + 1, "speed", 1.2)]
    game.update(1 / 60)
    assert game.speed_factor == 1.2


def test_new_part_clears_the_screen_and_restores_gravity(game):
    game.bird.set_gravity(-1)
    game.speed_factor = 1.2
    game.obstacles = [wall(game)]
    game.session.elapsed = 59.99
    game.update(1 / 30)
    assert game.part_number == 2 and game.obstacles == []
    assert game.bird.direction == 1 and game.speed_factor == 1.0


def test_passing_an_obstacle_scores_a_point(game):
    game.obstacles = [Pillar(x=game.bird.x - 79, gap_y=game.bird.y, gap=300)]
    game.update(1 / 30)
    assert game.session.score == 1
