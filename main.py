import argparse

from game import Game


def main():
    parser = argparse.ArgumentParser(description="Controla el cohete inclinando la cabeza.")
    parser.add_argument("--camara", type=int, default=0, help="Índice de cámara (0 por defecto)")
    args = parser.parse_args()
    Game(camera_index=args.camara).loop()


if __name__ == "__main__":
    main()
