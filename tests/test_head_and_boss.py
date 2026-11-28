"""Pruebas de la puntería con la cabeza, el disparo automático y el jefe final."""
import os
from types import SimpleNamespace

os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame
import pytest

from flappypinch.game.aiming import tilt_to_angle
from flappypinch.entities.boss import Boss
from flappypinch.constants import (AIM_MAX_DEGREES, BIRD_X, BOSS_ARRIVAL_SECONDS, BOSS_HP,
                                   BOSS_POINTS, FIRE_INTERVAL, INTRO_SECONDS, PART_SECONDS,
                                   READY_SECONDS, REST_SECONDS)
from flappypinch.game.game import Game, State
from flappypinch.entities.objects import Bullet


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


# --- puntería ---

def test_tilt_maps_to_beak_angle():
    assert tilt_to_angle(0) == 0
    assert tilt_to_angle(0.1) == 0 and tilt_to_angle(-0.1) == 0  # zona muerta
    assert tilt_to_angle(-1) == -AIM_MAX_DEGREES  # izquierda: pico arriba
    assert tilt_to_angle(1) == AIM_MAX_DEGREES    # derecha: pico abajo
    assert tilt_to_angle(5) == AIM_MAX_DEGREES
    assert 0 < tilt_to_angle(0.4) < tilt_to_angle(0.7) < AIM_MAX_DEGREES
    assert tilt_to_angle(0.16) < 2  # sin salto al salir de la zona muerta


@pytest.mark.parametrize("tilt", [-1.0, -0.5, 0.0, 0.5, 1.0])
def test_head_tilt_points_the_beak_without_moving_the_bird(tilt):
    game = playing(HeadController(tilt))
    hold(game, 1)
    assert game.bird.aim == pytest.approx(tilt_to_angle(tilt))
    assert game.bird.x == BIRD_X


def test_aim_turns_smoothly_to_avoid_jumps():
    game = playing(HeadController(1.0))
    game.bird.aim = 0
    game.update(1 / 60)
    assert 0 < game.bird.aim < AIM_MAX_DEGREES / 2


def test_aim_returns_to_the_front_when_the_face_is_lost():
    controller = HeadController(-1.0)
    game = playing(controller)
    hold(game, 1)
    controller.tilt = None
    hold(game, 1)
    assert game.bird.aim == 0


def test_works_with_the_current_gesture_state_without_head_data():
    class Plain(HeadController):
        def poll(self):
            return SimpleNamespace(flap=False, hand_visible=True, preview=None)

    game = playing(Plain())
    hold(game, 1)
    assert game.bird.aim == 0 and game.objects.bullets


def test_arrow_keys_adjust_the_aim_and_it_stays(monkeypatch):
    game = playing()
    monkeypatch.setattr(game, "_keyboard_aim", lambda: -1)
    hold(game, 0.3)
    angle = game.bird.aim
    assert -AIM_MAX_DEGREES < angle < 0
    monkeypatch.setattr(game, "_keyboard_aim", lambda: 0)
    hold(game, 0.5)
    assert game.bird.aim == angle
    monkeypatch.setattr(game, "_keyboard_aim", lambda: 1)
    hold(game, 3)
    assert game.bird.aim == AIM_MAX_DEGREES


# --- disparo automático ---

def count_shots(game, seconds, monkeypatch):
    shots = []
    monkeypatch.setattr(game.objects, "spawn_bullet",
                        lambda x, y, angle: shots.append((x, y, angle)))
    hold(game, seconds)
    return shots


def test_fires_automatically_at_a_steady_rate_without_flapping(monkeypatch):
    game = playing()
    shots = count_shots(game, FIRE_INTERVAL * 10, monkeypatch)
    assert 9 <= len(shots) <= 11


def test_ammo_never_runs_out(monkeypatch):
    game = playing()
    shots = count_shots(game, 30, monkeypatch)
    assert len(shots) >= 30 / FIRE_INTERVAL - 3


def test_bullets_leave_the_beak_in_the_aimed_direction():
    game = playing(HeadController(-1.0))
    hold(game, 1)
    bullet = game.objects.bullets[-1]
    x, y = bullet.x, bullet.y
    bullet.update(0.1)
    assert bullet.x > x and bullet.y < y


def test_no_shooting_before_the_game_starts():
    game = Game()
    hold(game, 2)
    assert game.state is State.START and game.objects.bullets == []
    game.start_session()
    game.update(READY_SECONDS / 2)
    assert game.objects.bullets == []


def test_practice_lets_you_try_the_aim():
    game = Game()
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    game.update(1 / 60)
    assert game.state is State.PRACTICE
    hold(game, 1)
    assert game.objects.bullets


def test_pause_stops_shooting():
    class Gone(HeadController):
        def poll(self):
            return SimpleNamespace(flap=False, hand_visible=False, preview=None,
                                   head_tilt=0.0)

    game = playing(HeadController(0.0))
    game.controller = Gone()
    game.update(1 / 60)
    game.objects.bullets.clear()
    for _ in range(120):
        game.update(1 / 60)
    assert game.paused and game.objects.bullets == []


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


@pytest.mark.parametrize("aim", [-AIM_MAX_DEGREES, 0, AIM_MAX_DEGREES])
def test_boss_and_aimed_bird_render(aim):
    game = fight()
    game.bird.aim = aim
    game.render()
    game.state = State.FINISHED
    game.render()
