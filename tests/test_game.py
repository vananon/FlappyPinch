"""Pruebas de los estados del juego, con pantalla falsa y controlador simulado."""
import os

os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame
import pytest

from constants import (INVULNERABLE_SECONDS, PRACTICE_FLAPS, READY_SECONDS,
                       RESPAWN_SECONDS, RESTART_DELAY_SECONDS, SESSION_SECONDS)
from game import Game, State
from gesture import GestureState
from obstacles import Pillar


class FakeController:
    """Controlador simulado: cada poll() entrega el siguiente estado preparado."""

    def __init__(self):
        self.camera_available = True
        self.queue = []

    def push(self, flap=False, hand_visible=True):
        self.queue.append(GestureState(flap, hand_visible, None))

    def poll(self):
        return self.queue.pop(0) if self.queue else None


@pytest.fixture
def keyboard():
    game = Game()
    yield game
    pygame.quit()


@pytest.fixture
def camera():
    controller = FakeController()
    game = Game(controller)
    yield game, controller
    pygame.quit()


def press(game, key=pygame.K_SPACE, dt=1 / 60):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))
    game.update(dt)


def start_playing(game):
    game.start_session()
    game.update(READY_SECONDS)
    assert game.state is State.PLAYING


def crash_on_ground(game):
    """Pierde el último corazón contra el suelo."""
    game.invulnerable = 0
    game.inventory.hearts = 1
    game.bird.y = 10_000
    game.update(1 / 60)


def test_full_flow_with_space_bar(keyboard):
    game = keyboard
    assert game.state is State.START
    press(game)
    assert game.state is State.PRACTICE
    for _ in range(PRACTICE_FLAPS):
        press(game)
    assert game.state is State.READY
    game.update(READY_SECONDS)
    assert game.state is State.PLAYING


def test_enter_skips_practice(keyboard):
    press(keyboard)
    press(keyboard, pygame.K_RETURN)
    assert keyboard.state is State.READY


def test_practice_never_crashes(keyboard):
    press(keyboard)
    for _ in range(300):
        keyboard.update(1 / 60)
    assert keyboard.state is State.PRACTICE


def test_pinch_starts_the_game(camera):
    game, controller = camera
    controller.push(flap=True)
    game.update(1 / 60)
    assert game.state is State.PRACTICE


def test_clock_does_not_run_before_playing(keyboard):
    keyboard.start_session()
    keyboard.update(READY_SECONDS / 2)
    assert keyboard.session.elapsed == 0


def test_pipe_crash_respawns_and_keeps_score(keyboard):
    game = keyboard
    start_playing(game)
    game.invulnerable = 0
    game.inventory.hearts = 1
    game.session.add_points(13)
    game.obstacles = [Pillar(x=game.bird.x - 10, gap_y=100, gap=100)]
    game.bird.y = 400
    game.update(1 / 60)
    assert game.state is State.RESPAWN
    assert game.session.score == 3 and game.session.crashes == 1
    assert game.obstacles == []
    game.update(RESPAWN_SECONDS)
    assert game.state is State.PLAYING
    assert game.invulnerable == INVULNERABLE_SECONDS


def test_ground_crash_respawns(keyboard):
    start_playing(keyboard)
    crash_on_ground(keyboard)
    assert keyboard.state is State.RESPAWN


def test_invulnerability_prevents_crashes(keyboard):
    start_playing(keyboard)
    keyboard.invulnerable = INVULNERABLE_SECONDS
    keyboard.bird.y = 10_000
    keyboard.update(1 / 60)
    assert keyboard.state is State.PLAYING and keyboard.session.crashes == 0


def test_clock_runs_while_respawning(keyboard):
    start_playing(keyboard)
    crash_on_ground(keyboard)
    before = keyboard.session.elapsed
    keyboard.update(1)
    assert keyboard.session.elapsed == pytest.approx(before + 1)


def test_missing_hand_pauses_game_and_clock(camera):
    game, controller = camera
    controller.push()
    start_playing(game)
    elapsed, y = game.session.elapsed, game.bird.y
    controller.push(hand_visible=False)
    for _ in range(120):
        game.update(1 / 60)
    assert game.paused
    assert game.session.elapsed == elapsed and game.bird.y == y
    controller.push()
    game.update(1 / 60)
    assert not game.paused and game.session.elapsed > elapsed


def test_broken_camera_does_not_pause(camera):
    game, controller = camera
    controller.camera_available = False
    start_playing(game)
    game.update(1 / 60)
    assert not game.paused and game.session.elapsed > 0


def test_session_ends_and_restarts_after_a_delay(keyboard):
    game = keyboard
    start_playing(game)
    game.session.update(SESSION_SECONDS - 0.01)
    game.update(0.1)
    assert game.state is State.FINISHED
    press(game)  # un pellizco justo al terminar no borra el resumen
    assert game.state is State.FINISHED
    game.update(RESTART_DELAY_SECONDS)
    press(game)
    assert game.state is State.START
    assert game.session.score == 0 and game.session.elapsed == 0


def test_session_ending_while_respawning(keyboard):
    start_playing(keyboard)
    crash_on_ground(keyboard)
    keyboard.session.update(SESSION_SECONDS)
    keyboard.update(1 / 60)
    assert keyboard.state is State.FINISHED


def test_escape_quits(keyboard):
    press(keyboard, pygame.K_ESCAPE)
    assert not keyboard.running


@pytest.mark.parametrize("state", list(State))
def test_every_state_renders(keyboard, state):
    keyboard.state = state
    keyboard.render()
