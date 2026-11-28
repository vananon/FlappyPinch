"""Pruebas del movimiento con la cabeza, el viento y el jefe final."""
import os
from types import SimpleNamespace

os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame
import pytest

from boss import Boss, wind_direction
from constants import (BIRD_MAX_X, BIRD_MIN_X, BIRD_X, BOSS_ARRIVAL_SECONDS,
                       BOSS_HP, BOSS_POINTS, INTRO_SECONDS, PART_SECONDS,
                       READY_SECONDS, REST_SECONDS, START_AMMO)
from game import Game, State
from objects import Bullet


class HeadController:
    camera_available = True

    def __init__(self, tilt=None):
        self.tilt = tilt

    def poll(self):
        return SimpleNamespace(flap=False, hand_visible=True, preview=None,
                               head_tilt=self.tilt)


def playing(controller=None, part=1, time_in_part=0.0):
    game = Game(controller)
    if controller is not None:
        game.hand_visible = True
    game.start_session()
    game.update(READY_SECONDS)
    assert game.state is State.PLAYING
    game.session.elapsed = (part - 1) * PART_SECONDS + time_in_part
    game.update(0.001)
    game.bird.y, game.bird.speed = 270, 0
    game.invulnerable = 999
    return game


@pytest.fixture(autouse=True)
def quit_pygame():
    yield
    pygame.quit()


def hold(game, seconds):
    for _ in range(round(seconds * 60)):
        game.bird.y, game.bird.speed = 270, 0
        game.update(1 / 60)


@pytest.mark.parametrize("tilt, sign", [(1.0, 1), (-1.0, -1)])
def test_head_tilt_moves_the_bird_in_head_parts(tilt, sign):
    game = playing(HeadController(tilt), part=3)
    hold(game, 0.5)
    assert (game.bird.x - BIRD_X) * sign > 60


def test_head_movement_stays_inside_the_limits():
    controller = HeadController(1.0)
    game = playing(controller, part=3)
    hold(game, 3)
    assert game.bird.x == BIRD_MAX_X
    controller.tilt = -1.0
    hold(game, 3)
    assert game.bird.x == BIRD_MIN_X


def test_small_head_movements_are_ignored():
    game = playing(HeadController(0.1), part=3)
    hold(game, 1)
    assert game.bird.x == BIRD_X


def test_head_does_nothing_before_the_space_part():
    game = playing(HeadController(1.0), part=1)
    hold(game, 1)
    assert game.bird.x == BIRD_X


def test_arrow_keys_work_without_a_camera(monkeypatch):
    game = playing(part=3)
    monkeypatch.setattr(game, "_keyboard_tilt", lambda: 1)
    hold(game, 0.5)
    assert game.bird.x > BIRD_X + 60


def test_wind_alternates_with_calm_and_stops_outside_the_challenge():
    seen = [wind_direction(INTRO_SECONDS + i * 0.5) for i in range(80)]
    assert set(seen) == {-1, 0, 1}
    assert wind_direction(0) == 0
    assert wind_direction(PART_SECONDS - REST_SECONDS + 1) == 0


def windy_time():
    return next(t / 2 for t in range(2 * INTRO_SECONDS, 80) if wind_direction(t / 2) != 0)


def test_wind_pushes_the_bird_when_head_control_exists():
    game = playing(HeadController(0.0), part=4, time_in_part=windy_time())
    hold(game, 0.5)
    assert game.bird.x != BIRD_X and game.wind != 0


def test_no_wind_when_the_camera_cannot_read_the_head():
    game = playing(HeadController(None), part=4, time_in_part=windy_time())
    hold(game, 0.5)
    assert game.bird.x == BIRD_X and game.wind == 0


def test_works_with_the_current_gesture_state_without_head_data():
    class Plain(HeadController):
        def poll(self):
            return SimpleNamespace(flap=False, hand_visible=True, preview=None)

    game = playing(Plain(), part=3)
    hold(game, 0.5)
    assert not game.head_available and game.bird.x == BIRD_X


# --- jefe ---

def arrived_boss():
    boss = Boss()
    for _ in range(600):
        boss.update(1 / 60, bird_y=270)
    return boss


def test_boss_gets_more_aggressive_by_phase():
    boss, phases, intervals = Boss(), [], []
    while not boss.defeated:
        phases.append(boss.phase)
        intervals.append(boss.interval)
        boss.hit()
    assert sorted(set(phases)) == [1, 2, 3] and phases == sorted(phases)
    assert intervals == sorted(intervals, reverse=True)
    assert len(phases) == BOSS_HP


def test_boss_only_attacks_after_entering():
    boss = Boss()
    assert boss.update(0.1, bird_y=270) == [] and not boss.arrived
    attacks = []
    for _ in range(900):
        attacks += boss.update(1 / 60, bird_y=270)
    assert boss.arrived and attacks


def test_last_phase_throws_two_diverging_fireballs():
    boss = arrived_boss()
    boss.hp = 1
    shots = []
    while not shots:
        shots = boss.update(1 / 60, bird_y=270)
    assert len(shots) == 2 and shots[0].vy * shots[1].vy < 0


def test_boss_appears_only_in_the_last_part_after_the_practice():
    game = playing(part=5, time_in_part=INTRO_SECONDS)
    assert game.active_boss is None
    game.session.elapsed = 4 * PART_SECONDS + BOSS_ARRIVAL_SECONDS
    game.update(1 / 60)
    assert game.active_boss is not None


def test_boss_leaves_during_the_final_rest():
    game = playing(part=5, time_in_part=PART_SECONDS - REST_SECONDS + 1)
    assert game.active_boss is None


def fight():
    game = playing(part=5, time_in_part=BOSS_ARRIVAL_SECONDS + 1)
    for _ in range(300):
        game.boss.update(1 / 60, bird_y=270)
    return game


def test_flap_shoots_at_an_aligned_boss():
    game = fight()
    game.bird.y = game.boss.y
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    game.update(1 / 60)
    assert len(game.objects.bullets) == 1 and game.inventory.ammo == START_AMMO - 1


def test_bullets_damage_the_boss_and_defeating_it_scores():
    game = fight()
    game.objects.bullets = [Bullet(game.boss.x - game.boss.radius, game.boss.y)]
    game.update(1 / 60)
    assert game.boss.hp == BOSS_HP - 1 and game.objects.bullets == []
    game.boss.hp = 1
    score = game.session.score
    game.objects.bullets = [Bullet(game.boss.x - game.boss.radius, game.boss.y)]
    game.update(1 / 60)
    assert game.boss.defeated and game.active_boss is None
    assert game.session.score >= score + BOSS_POINTS


def test_boss_keeps_its_damage_after_a_knockout():
    game = fight()
    game.boss.hit()
    game.inventory.hearts = 1
    game.invulnerable = 0
    game.bird.y = 10_000
    game.update(1 / 60)
    assert game.state is State.RESPAWN and game.boss.hp == BOSS_HP - 1
    game.start_session()
    assert game.boss.hp == BOSS_HP


def test_boss_and_wind_render():
    game = fight()
    game.render()
    game.state = State.FINISHED
    game.render()
