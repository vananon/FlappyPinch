"""Música por etapa y efectos de sonido.

Cada sonido se genera con synth.py, salvo que exista un archivo propio con el
mismo nombre en audio/custom/ (por ejemplo audio/custom/part1.mp3).
"""
from pathlib import Path

import numpy as np
import pygame

from flappypinch.constants import CUSTOM_AUDIO_DIR, MUSIC_VOLUME, SFX_VOLUME
from flappypinch.sound.synth import EFFECTS, SAMPLE_RATE, TRACKS, render_effect, render_track

EXTENSIONS = (".ogg", ".mp3", ".wav")


def custom_file(name: str, folder: Path = CUSTOM_AUDIO_DIR) -> Path | None:
    for extension in EXTENSIONS:
        path = folder / f"{name}{extension}"
        if path.is_file():
            return path
    return None


class SilentAudio:
    """Sin sonido: para las pruebas, --sin-sonido o si no hay dispositivo de audio."""

    def __init__(self):
        self.muted = False

    def play_music(self, name: str):
        pass

    def set_paused(self, paused: bool):
        pass

    def sfx(self, name: str):
        pass

    def toggle_mute(self):
        self.muted = not self.muted

    def stop(self):
        pass


class AudioManager(SilentAudio):
    def __init__(self, custom_dir: Path = CUSTOM_AUDIO_DIR):
        super().__init__()
        self.custom_dir = custom_dir
        self.sounds = {}
        self.current = None
        self.music = None
        self.paused = False
        try:
            pygame.mixer.quit()
            pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=2, buffer=1024)
            pygame.mixer.set_reserved(1)  # el canal 0 es solo para la música
            self.channel = pygame.mixer.Channel(0)
            self.channel.set_volume(MUSIC_VOLUME)
            self.enabled = True
        except pygame.error as error:
            print(f"Audio no disponible: {error}")
            self.enabled = False
            return
        # Cargar todo antes de jugar evita tirones al cambiar de parte.
        for name in (*TRACKS, *EFFECTS):
            self.load(name)

    def load(self, name: str):
        if name not in self.sounds:
            self.sounds[name] = self._load_custom(name) or self._generate(name)
        return self.sounds[name]

    def _load_custom(self, name):
        path = custom_file(name, self.custom_dir)
        if path is None:
            return None
        try:
            return pygame.mixer.Sound(str(path))
        except pygame.error as error:
            print(f"No se pudo leer {path.name} ({error}); se usa el sonido generado.")
            return None

    def _generate(self, name):
        samples = render_track(name) if name in TRACKS else render_effect(name)
        channels = pygame.mixer.get_init()[2]
        if channels > 1:
            samples = np.repeat(samples, channels)
        return pygame.mixer.Sound(buffer=samples.tobytes())

    def play_music(self, name: str):
        if not self.enabled or name == self.current:
            return
        self.current = name
        self.music = self.load(name)
        self.channel.play(self.music, loops=-1)
        if self.paused:
            self.channel.pause()

    def set_paused(self, paused: bool):
        if not self.enabled or paused == self.paused:
            return
        self.paused = paused
        if paused:
            self.channel.pause()
        else:
            self.channel.unpause()

    def sfx(self, name: str):
        if not self.enabled or self.muted:
            return
        channel = self.load(name).play()
        if channel is not None:
            channel.set_volume(SFX_VOLUME)

    def toggle_mute(self):
        super().toggle_mute()
        if self.enabled:
            self.channel.set_volume(0.0 if self.muted else MUSIC_VOLUME)

    def stop(self):
        if self.enabled and pygame.mixer.get_init():
            pygame.mixer.stop()
