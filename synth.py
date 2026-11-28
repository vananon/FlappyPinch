"""Música y efectos originales, generados por código (sin archivos de terceros)."""
from typing import NamedTuple

import numpy as np

SAMPLE_RATE = 22050
STEPS = 16  # semicorcheas por compás
MUSIC_PEAK = 0.55
EFFECT_PEAK = 0.60
MINOR = (0, 3, 7, 12)
MAJOR = (0, 4, 7, 12)


class Track(NamedTuple):
    bpm: int
    root: int        # nota MIDI de la tónica
    chords: tuple    # (semitonos desde la tónica, acorde) por compás
    lead: tuple      # índice de la nota del acorde en cada paso; None = silencio
    kick: tuple      # pasos con bombo
    snare: tuple     # pasos con caja
    hat_every: int   # un platillo cada tantos pasos; 0 = sin platillo
    wave: str        # timbre de la melodía: square, saw o triangle


_ = None
FOUR = (0, 4, 8, 12)

TRACKS = {
    "menu": Track(92, 57, ((0, MINOR), (-4, MAJOR), (3, MAJOR), (-2, MAJOR)),
                  (0, _, _, 1, _, _, 2, _, 3, _, _, 2, _, _, 1, _), (0, 8), (), 4,
                  "triangle"),
    "part1": Track(128, 60, ((0, MAJOR), (-3, MINOR), (-7, MAJOR), (-5, MAJOR)),
                   (0, _, 2, _, 1, _, 3, _, 2, _, 1, _, 3, _, 2, _), FOUR, (4, 12), 2,
                   "square"),
    "part2": Track(136, 52, ((0, MINOR), (0, MINOR), (-4, MAJOR), (-2, MAJOR)),
                   (0, 0, _, 2, _, 0, 3, _, 0, 0, _, 1, _, 2, _, 3), (0, 4, 8, 10, 12),
                   (4, 12), 2, "saw"),
    "part3": Track(112, 55, ((0, MINOR), (-4, MAJOR), (-7, MAJOR), (-2, MAJOR)),
                   (0, _, 1, 2, _, 3, _, 2, 1, _, 2, _, 3, _, _, _), (0, 6, 8), (12,), 4,
                   "triangle"),
    "part4": Track(150, 50, ((0, MINOR), (1, MAJOR), (0, MINOR), (-2, MAJOR)),
                   (3, 2, 1, 0, 3, 2, 1, 0, 0, 1, 2, 3, 2, 3, 1, 2), FOUR, (4, 12, 15), 1,
                   "square"),
    "part5": Track(164, 48, ((0, MINOR), (-1, MAJOR), (-4, MAJOR), (-5, MAJOR)),
                   (0, 3, 0, 2, 0, 3, 0, 1, 0, 3, 0, 2, 3, 2, 1, 0), (0, 3, 4, 8, 11, 12),
                   (4, 12), 1, "saw"),
    "final": Track(100, 60, ((0, MAJOR), (-7, MAJOR), (-5, MAJOR), (0, MAJOR)),
                   (0, _, 1, _, 2, _, 3, _, _, _, 2, _, 3, _, _, _), (0, 8), (4, 12), 0,
                   "triangle"),
}


def _time(seconds):
    return np.arange(int(seconds * SAMPLE_RATE)) / SAMPLE_RATE


def _frequency(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def _wave(kind, phase):
    """phase en ciclos."""
    saw = 2 * (phase % 1) - 1
    if kind == "square":
        return np.sign(saw) * 0.6
    if kind == "triangle":
        return 2 * np.abs(saw) - 1
    return saw * 0.7


def _note(kind, midi, seconds, decay):
    t = _time(seconds)
    envelope = np.exp(-decay * t) * np.minimum(1, t / 0.005)
    envelope *= np.minimum(1, (seconds - t) / 0.005)  # evita chasquidos al cortar
    return _wave(kind, _frequency(midi) * t) * envelope


def _sweep(start, end, seconds, decay, kind="triangle"):
    t = _time(seconds)
    frequency = start + (end - start) * t / seconds
    envelope = np.exp(-decay * t) * np.minimum(1, (seconds - t) / 0.01)
    return _wave(kind, np.cumsum(frequency) / SAMPLE_RATE) * envelope


def _noise(seconds, decay, seed):
    t = _time(seconds)
    return np.random.default_rng(seed).uniform(-1, 1, len(t)) * np.exp(-decay * t)


def _add(mix, start, sound, volume):
    """Suma un sonido; lo que sobra continúa al inicio para que el bucle sea continuo."""
    index = (start + np.arange(len(sound))) % len(mix)
    np.add.at(mix, index, sound * volume)


def _to_int16(mix, peak):
    return (mix / np.abs(mix).max() * peak * 32767).astype(np.int16)


def render_track(name: str) -> np.ndarray:
    track = TRACKS[name]
    step_seconds = 60 / track.bpm / 4
    step = int(step_seconds * SAMPLE_RATE)
    mix = np.zeros(step * STEPS * len(track.chords))
    kick = _sweep(150, 45, 0.16, 18)
    snare = _noise(0.14, 28, seed=1)
    hat = np.diff(_noise(0.05, 90, seed=2), prepend=0)

    for bar, (offset, chord) in enumerate(track.chords):
        root = track.root + offset
        for i in range(STEPS):
            start = (bar * STEPS + i) * step
            if i % 2 == 0:  # bajo en corcheas, alternando octava
                bass = _note("square", root - 24 + (12 if i % 4 == 2 else 0),
                             step_seconds * 1.8, 6)
                _add(mix, start, bass, 0.30)
            if track.lead[i] is not None:
                lead = _note(track.wave, root + 12 + chord[track.lead[i]],
                             step_seconds * 1.7, 7)
                _add(mix, start, lead, 0.26)
            if i in track.kick:
                _add(mix, start, kick, 0.75)
            if i in track.snare:
                _add(mix, start, snare, 0.30)
            if track.hat_every and i % track.hat_every == 0:
                _add(mix, start, hat, 0.16)
        for interval in chord[:3]:  # colchón del acorde
            pad = _note("triangle", root + interval, step_seconds * STEPS, 0.6)
            _add(mix, bar * STEPS * step, pad, 0.08)
    return _to_int16(mix, MUSIC_PEAK)


def _arpeggio(notes, seconds):
    return np.concatenate([_note("square", n, seconds, 12) for n in notes])


EFFECTS = {
    "hit": lambda: _sweep(320, 60, 0.30, 9, "saw") + 0.6 * _noise(0.30, 16, seed=3),
    "pickup": lambda: _arpeggio((72, 76, 79, 84), 0.06),
    "portal": lambda: _sweep(180, 980, 0.40, 3),
    "defeat": lambda: _sweep(700, 160, 0.16, 12, "square"),
    "boss_down": lambda: _noise(0.95, 3.5, seed=4) + _sweep(220, 40, 0.95, 2, "saw"),
}


def render_effect(name: str) -> np.ndarray:
    return _to_int16(EFFECTS[name](), EFFECT_PEAK)
