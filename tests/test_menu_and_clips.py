"""Pruebas del menú con cursor y del recorte de canciones."""
import os
import wave

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import numpy as np
import pygame
import pytest

from flappypinch.constants import PART_SECONDS, POINTER_MARGIN, SCREEN_HEIGHT, SCREEN_WIDTH
from tools.cortar_audio import SEGMENTS, cut, export_segments
from flappypinch.game.game import Game, State
from flappypinch.vision.gesture import INDEX_MCP, GestureState
from flappypinch.ui.menu import BUTTON, pointer_to_screen


class Hand:
    camera_available = True

    def __init__(self):
        self.next = None

    def push(self, cursor, flap=False):
        self.next = GestureState(flap, cursor is not None, None, None, cursor)

    def poll(self):
        state, self.next = self.next, None
        return state


def camera_point(x, y):
    """Punto de la cámara (0..1) que corresponde a un punto de la pantalla."""
    span = 1 - 2 * POINTER_MARGIN
    return (POINTER_MARGIN + span * x / SCREEN_WIDTH,
            POINTER_MARGIN + span * y / SCREEN_HEIGHT)


@pytest.fixture
def menu():
    hand = Hand()
    game = Game(hand)
    yield game, hand
    pygame.quit()


def aim_at(game, hand, point, frames=40):
    for _ in range(frames):
        hand.push(camera_point(*point))
        game.update(1 / 60)


def test_pointer_reaches_the_whole_screen_without_leaving_the_camera_view():
    assert pointer_to_screen((POINTER_MARGIN, POINTER_MARGIN)) == (0, 0)
    assert pointer_to_screen((1 - POINTER_MARGIN, 1 - POINTER_MARGIN)) == (
        SCREEN_WIDTH, SCREEN_HEIGHT)
    assert pointer_to_screen((0.5, 0.5)) == (SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)
    assert pointer_to_screen((0.0, 1.0)) == (0, SCREEN_HEIGHT)


def test_the_cursor_follows_the_hand_smoothly(menu):
    game, hand = menu
    aim_at(game, hand, (100, 100))
    hand.push(camera_point(500, 400))
    game.update(1 / 60)
    assert 100 < game.cursor[0] < 500  # no salta de golpe
    aim_at(game, hand, (500, 400))
    assert game.cursor == pytest.approx((500, 400), abs=2)


def test_pinch_on_the_button_starts(menu):
    game, hand = menu
    aim_at(game, hand, BUTTON.center)
    hand.push(camera_point(*BUTTON.center), flap=True)
    game.update(1 / 60)
    assert game.state is State.PRACTICE


def test_pinch_outside_the_button_does_nothing(menu):
    game, hand = menu
    aim_at(game, hand, (60, 500))
    hand.push(camera_point(60, 500), flap=True)
    game.update(1 / 60)
    assert game.state is State.START


def test_space_bar_does_not_skip_the_menu_with_a_working_camera(menu):
    game, _ = menu
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    game.update(1 / 60)
    assert game.state is State.START


def test_cursor_disappears_when_the_hand_is_lost(menu):
    game, hand = menu
    aim_at(game, hand, BUTTON.center)
    hand.push(None)
    game.update(1 / 60)
    assert game.cursor is None


@pytest.mark.parametrize("position, expected", [
    (BUTTON.center, State.PRACTICE), ((30, 30), State.START)])
def test_mouse_click_also_works(position, expected):
    game = Game()
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=position, button=1))
    game.update(1 / 60)
    assert game.state is expected
    pygame.quit()


def test_menu_renders_with_and_without_hover(menu):
    game, hand = menu
    game.render()
    aim_at(game, hand, BUTTON.center)
    game.render()


def test_the_vision_reports_a_stable_pointer():
    assert INDEX_MCP == 5  # base del índice: casi no se mueve al pellizcar


# --- recortes de canciones ---

def test_one_segment_per_part_with_the_chosen_songs():
    assert list(SEGMENTS) == [f"part{n}" for n in range(1, 6)]
    assert [song for song, _ in SEGMENTS.values()] == [
        "DJVI_-_Back_On_Track.ogg"] * 2 + ["ToE.ogg"] * 2 + ["Deadlocked.ogg"]


def test_cut_takes_the_window_and_fades_both_ends():
    rate = 100
    samples = np.full((rate * 200, 2), 1000, np.int16)
    samples[rate * 50:] = 2000
    clip = cut(samples, start=40, seconds=60, rate=rate)
    assert clip.shape == (rate * 60, 2) and clip.dtype == np.int16
    assert clip[0, 0] == 0 and clip[-1, 0] == 0
    assert clip[rate * 5, 0] == 1000 and clip[rate * 30, 0] == 2000


def test_cut_rejects_a_window_past_the_end():
    with pytest.raises(ValueError):
        cut(np.zeros((1000, 2), np.int16), start=5, seconds=60, rate=100)


def write_wav(path, seconds):
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(8000)
        file.writeframes(np.full(int(8000 * seconds), 500, np.int16).tobytes())


def test_export_writes_each_part_and_reports_missing_songs(tmp_path):
    source, target = tmp_path / "in", tmp_path / "out"
    source.mkdir()
    write_wav(source / "song.wav", 70)
    done, missing = export_segments(source, target, {
        "part1": ("song.wav", 5), "part2": ("nope.ogg", 0)})
    assert done == ["part1"] and missing == ["nope.ogg"]
    with wave.open(str(target / "part1.wav")) as file:
        assert file.getnframes() / file.getframerate() == pytest.approx(PART_SECONDS, abs=0.1)
