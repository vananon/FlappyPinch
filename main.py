import argparse
from contextlib import nullcontext

from flappypinch.sound.audio import AudioManager, SilentAudio
from flappypinch.constants import CAMERA_INDEX
from flappypinch.game.game import Game
from flappypinch.vision.gesture import GestureController


def main():
    parser = argparse.ArgumentParser(description="Flappy Bird controlado con un pellizco.")
    parser.add_argument("--camara", type=int, default=CAMERA_INDEX,
                        help="Índice de cámara (0 por defecto)")
    parser.add_argument("--sin-camara", action="store_true",
                        help="Jugar solo con la barra espaciadora")
    parser.add_argument("--sin-sonido", action="store_true",
                        help="Jugar sin música ni efectos (la tecla M silencia en juego)")
    args = parser.parse_args()

    controller = None if args.sin_camara else GestureController(args.camara)
    with controller if controller is not None else nullcontext():
        audio = SilentAudio() if args.sin_sonido else AudioManager()
        Game(controller, audio=audio).loop()


if __name__ == "__main__":
    main()
