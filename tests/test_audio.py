"""Pruebas de la música por etapa y los efectos de sonido."""
import os
import wave

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import numpy as np
import pygame
import pytest

from flappypinch.sound.audio import AudioManager, SilentAudio, custom_file
from flappypinch.constants import PART_SECONDS, READY_SECONDS, SESSION_SECONDS
from flappypinch.game.game import Game, State
from flappypinch.vision.gesture import GestureState
from flappypinch.entities.objects import Item, ItemKind
from flappypinch.entities.obstacles import Portal
from flappypinch.sound.synth import EFFECTS, SAMPLE_RATE, TRACKS, render_effect, render_track

STAGES = ["menu", "part1", "part2", "part3", "part4", "part5", "final"]


# --- sonidos generados ---

def test_there_is_a_track_for_every_stage():
    assert list(TRACKS) == STAGES


@pytest.mark.parametrize("name", STAGES)
def test_tracks_are_audible_loops_without_clipping(name):
    samples = render_track(name)
    assert samples.dtype == np.int16
    assert 3 * SAMPLE_RATE < len(samples) < 20 * SAMPLE_RATE
    assert 4000 < np.abs(samples).max() < 32767


def test_every_stage_sounds_different():
    rendered = [render_track(name).tobytes() for name in STAGES]
    assert len(set(rendered)) == len(STAGES)


@pytest.mark.parametrize("name", list(EFFECTS))
def test_effects_are_short_and_audible(name):
    samples = render_effect(name)
    assert 0 < len(samples) <= SAMPLE_RATE
    assert 2000 < np.abs(samples).max() < 32767


# --- archivos propios ---

def test_custom_file_replaces_a_generated_sound(tmp_path):
    assert custom_file("part1", tmp_path) is None
    (tmp_path / "part1.ogg").write_bytes(b"x")
    assert custom_file("part1", tmp_path).name == "part1.ogg"


def test_manager_plays_each_stage_once_and_can_mute(tmp_path):
    audio = AudioManager(custom_dir=tmp_path)
    assert audio.enabled
    audio.play_music("part1")
    first = audio.music
    audio.play_music("part1")
    assert audio.current == "part1" and audio.music is first
    audio.play_music("part2")
    assert audio.current == "part2" and audio.music is not first
    audio.set_paused(True)
    audio.set_paused(False)
    audio.sfx("hit")
    audio.toggle_mute()
    assert audio.muted
    audio.stop()


def test_manager_loads_a_user_file(tmp_path):
    with wave.open(str(tmp_path / "menu.wav"), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(SAMPLE_RATE)
        file.writeframes(np.zeros(SAMPLE_RATE // 2, np.int16).tobytes())
    audio = AudioManager(custom_dir=tmp_path)
    assert audio.load("menu").get_length() == pytest.approx(0.5, abs=0.05)
    audio.stop()


def test_broken_user_file_falls_back_to_the_generated_sound(tmp_path):
    (tmp_path / "menu.ogg").write_bytes(b"not audio")
    audio = AudioManager(custom_dir=tmp_path)
    assert audio.load("menu").get_length() > 3
    audio.stop()


def test_game_still_works_without_an_audio_device(monkeypatch):
    def fail(*args, **kwargs):
        raise pygame.error("no audio device")

    monkeypatch.setattr(pygame.mixer, "init", fail)
    audio = AudioManager()
    assert not audio.enabled
    audio.play_music("part1")
    audio.sfx("hit")
    audio.set_paused(True)
    audio.toggle_mute()
    audio.stop()


# --- el juego pide el sonido correcto ---

class Recorder(SilentAudio):
    def __init__(self):
        super().__init__()
        self.tracks, self.effects, self.paused = [], [], False

    def play_music(self, name):
        if not self.tracks or self.tracks[-1] != name:
            self.tracks.append(name)

    def set_paused(self, paused):
        self.paused = paused

    def sfx(self, name):
        self.effects.append(name)


@pytest.fixture
def recorded():
    audio = Recorder()
    game = Game(audio=audio)
    yield game, audio
    pygame.quit()


def press(game, key):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))
    game.update(1 / 60)


def playing(game):
    game.start_session()
    game.update(READY_SECONDS)
    game.invulnerable = 0


def test_music_follows_every_stage(recorded):
    game, audio = recorded
    game.update(1 / 60)
    playing(game)
    for part in range(1, 6):
        game.session.elapsed = (part - 1) * PART_SECONDS + 1
        game.invulnerable = 99
        game.update(1 / 60)
    game.session.elapsed = SESSION_SECONDS - 0.001
    game.update(1 / 30)
    assert game.state is State.FINISHED
    assert audio.tracks == STAGES


def test_hit_pickup_and_portal_have_effects(recorded):
    game, audio = recorded
    playing(game)
    game.bird.y = 10_000
    game.update(1 / 60)
    game.bird.y = 270
    game.objects.items = [Item(ItemKind.HEAL, game.bird.x, game.bird.y)]
    game.update(1 / 60)
    game.obstacles = [Portal(game.bird.x + 1, "gravity", -1)]
    game.update(1 / 60)
    assert {"hit", "pickup", "portal"} <= set(audio.effects)


def test_music_pauses_when_the_hand_is_lost():
    class NoHand:
        camera_available = True

        def poll(self):
            return GestureState(flap=False, hand_visible=False, preview=None)

    audio = Recorder()
    game = Game(NoHand(), audio=audio)
    playing(game)
    game.update(1 / 60)
    assert game.paused and audio.paused
    pygame.quit()


def test_m_key_toggles_sound(recorded):
    game, audio = recorded
    press(game, pygame.K_m)
    assert audio.muted
    press(game, pygame.K_m)
    assert not audio.muted
