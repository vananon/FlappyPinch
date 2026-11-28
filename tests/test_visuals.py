"""Pruebas de los efectos y del dibujo de cada parte."""
import os

os.environ["SDL_VIDEODRIVER"] = "dummy"

import pygame
import pytest

from flappypinch.constants import PART_SECONDS, READY_SECONDS
from flappypinch.ui.effects import FLASH_MAX_ALPHA, Effects
from flappypinch.game.game import Game


def test_flash_and_particles_expire():
    effects = Effects()
    effects.flash((255, 0, 0))
    effects.burst(100, 100, (0, 255, 0))
    assert effects.active
    for _ in range(120):
        effects.update(1 / 60)
    assert not effects.active


def test_flash_is_gentle_on_the_eyes():
    assert FLASH_MAX_ALPHA <= 110


@pytest.fixture
def game():
    game = Game()
    game.start_session()
    game.update(READY_SECONDS)
    yield game
    pygame.quit()


@pytest.mark.parametrize("number", range(1, 6))
def test_each_part_has_its_own_sky(game, number):
    game.session.elapsed = (number - 1) * PART_SECONDS + 10
    game.update(1 / 60)
    for _ in range(90):
        game.effects.update(1 / 60)
    game.render()
    seen = tuple(game.screen.get_at((400, 2)))[:3]
    from flappypinch.game.parts import PARTS
    assert all(abs(a - b) <= 40 for a, b in zip(seen, PARTS[number - 1].sky))


def test_part_change_and_damage_trigger_effects(game):
    game.session.elapsed = PART_SECONDS - 0.001
    game.update(1 / 30)
    assert game.effects.active
    for _ in range(120):
        game.effects.update(1 / 60)
    game.invulnerable = 0
    game.bird.y = 10_000
    game.update(1 / 60)
    assert game.effects.active


def test_inverted_gravity_renders(game):
    game.bird.set_gravity(-1)
    game.render()
