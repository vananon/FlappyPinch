import argparse
from contextlib import nullcontext

from constants import CAMERA_INDEX
from game import Game
from gesture import GestureController


def main():
    parser = argparse.ArgumentParser(description="Flappy Bird controlado con un pellizco.")
    parser.add_argument("--camara", type=int, default=CAMERA_INDEX,
                        help="Índice de cámara (0 por defecto)")
    parser.add_argument("--sin-camara", action="store_true",
                        help="Jugar solo con la barra espaciadora")
    args = parser.parse_args()

    controller = None if args.sin_camara else GestureController(args.camara)
    with controller if controller is not None else nullcontext():
        Game(controller).loop()


if __name__ == "__main__":
    main()
