"""Recorta un fragmento de cada canción para cada parte del juego.

Uso:  python -m tools.cortar_audio "C:\\ruta\\a\\tus\\canciones"

Guarda partN.wav en audio/custom/, que Git ignora: las canciones y los
recortes no se publican. Usa solo canciones que tengas permiso de usar.
Para cambiar un fragmento, edita SEGMENTS (archivo y segundo inicial).
"""
import argparse
import os
import wave
from pathlib import Path

import numpy as np
import pygame

from flappypinch.constants import CUSTOM_AUDIO_DIR, PART_SECONDS
from flappypinch.sound.synth import SAMPLE_RATE

FADE_IN = 0.05   # segundos
FADE_OUT = 1.0

SEGMENTS = {
    "part1": ("DJVI_-_Back_On_Track.ogg", 38),
    "part2": ("DJVI_-_Back_On_Track.ogg", 108),
    "part3": ("ToE.ogg", 18),
    "part4": ("ToE.ogg", 168),
    # La subida fuerte (2:08) coincide con la llegada del jefe a los 12 s.
    "part5": ("Deadlocked.ogg", 116),
}


def cut(samples: np.ndarray, start: float, seconds: float, rate: int) -> np.ndarray:
    """Devuelve `seconds` segundos desde `start`, con entrada y salida suaves."""
    first, length = int(start * rate), int(seconds * rate)
    if first + length > len(samples):
        raise ValueError(f"El fragmento {start}-{start + seconds} s supera la canción")
    clip = samples[first:first + length].astype(np.float64)
    gain = np.ones(length)
    fade_in, fade_out = int(FADE_IN * rate), int(FADE_OUT * rate)
    gain[:fade_in] = np.linspace(0, 1, fade_in)
    gain[-fade_out:] = np.linspace(1, 0, fade_out)
    if clip.ndim == 2:
        gain = gain[:, None]
    return (clip * gain).astype(np.int16)


def export_segments(source: Path, target: Path, segments=SEGMENTS):
    """Crea los recortes y devuelve (partes creadas, canciones que faltan)."""
    if not pygame.mixer.get_init():
        pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=2, allowedchanges=0)
    rate, _, channels = pygame.mixer.get_init()
    target.mkdir(parents=True, exist_ok=True)
    loaded, done, missing = {}, [], []
    for name, (song, start) in segments.items():
        path = source / song
        if not path.is_file():
            missing.append(song)
            continue
        if song not in loaded:
            loaded[song] = pygame.sndarray.array(pygame.mixer.Sound(str(path)))
        clip = cut(loaded[song], start, PART_SECONDS, rate)
        with wave.open(str(target / f"{name}.wav"), "wb") as file:
            file.setnchannels(channels)
            file.setsampwidth(2)
            file.setframerate(rate)
            file.writeframes(np.ascontiguousarray(clip).tobytes())
        done.append(name)
    return done, missing


def main():
    parser = argparse.ArgumentParser(description="Recorta la música de cada parte.")
    parser.add_argument("carpeta", type=Path, help="Carpeta con tus canciones")
    args = parser.parse_args()
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")  # recortar no necesita sonido
    done, missing = export_segments(args.carpeta, CUSTOM_AUDIO_DIR)
    print(f"Creados en {CUSTOM_AUDIO_DIR}: {', '.join(done) or 'ninguno'}")
    if missing:
        print(f"No se encontraron: {', '.join(sorted(set(missing)))}")


if __name__ == "__main__":
    main()
