"""Graba un video de prueba con un número conocido de pellizcos.

    .venv\\Scripts\\python.exe -m tools.grabar_video pellizcos_10 --aleteos 10
    .venv\\Scripts\\python.exe -m tools.grabar_video mantener --aleteos 1 --nota "dedos juntos 5 s"

Guarda tests/videos/<nombre>.mp4 y tests/videos/<nombre>.json con los aleteos
esperados. tests/test_videos.py pasa cada video por el modelo real de MediaPipe
y comprueba que se cuenten exactamente esos aleteos.

Hay 3 segundos de cuenta regresiva antes de grabar. Q o Esc cancela y no guarda nada.
"""
import argparse
import json
import re
import time
from datetime import datetime

import cv2

from flappypinch.constants import CAMERA_INDEX, PROJECT_DIR

VIDEOS_DIR = PROJECT_DIR / "tests" / "videos"
COUNTDOWN_S = 3


def put_text(image, message, y, color=(255, 255, 255)):
    # Las fuentes de OpenCV no tienen tildes: los mensajes van sin ellas.
    for thickness, c in ((5, (0, 0, 0)), (2, color)):
        cv2.putText(image, message, (20, y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, c, thickness)


def cancelled():
    return cv2.waitKey(1) & 0xFF in (ord("q"), 27)


def main():
    parser = argparse.ArgumentParser(description="Graba un video de prueba del pellizco.")
    parser.add_argument("nombre", help="Nombre del caso, por ejemplo pellizcos_10")
    parser.add_argument("--aleteos", type=int, required=True,
                        help="Aleteos que deberían contarse en el video")
    parser.add_argument("--segundos", type=float, default=20, help="Duración (20 s por defecto)")
    parser.add_argument("--camara", type=int, default=CAMERA_INDEX, help="Índice de cámara")
    parser.add_argument("--nota", default="", help="Descripción de lo que se hace en el video")
    parser.add_argument("--sobrescribir", action="store_true", help="Reemplazar si ya existe")
    args = parser.parse_args()

    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.nombre):
        parser.error("El nombre solo puede tener letras sin tilde, números, _ y -")
    if args.aleteos < 0:
        parser.error("--aleteos no puede ser negativo")
    VIDEOS_DIR.mkdir(parents=True, exist_ok=True)
    video_path = VIDEOS_DIR / f"{args.nombre}.mp4"
    json_path = VIDEOS_DIR / f"{args.nombre}.json"
    if video_path.exists() and not args.sobrescribir:
        parser.error(f"{video_path.name} ya existe; usa --sobrescribir para reemplazarlo")

    capture = cv2.VideoCapture(args.camara)
    if not capture.isOpened():
        raise SystemExit(f"Cámara {args.camara} no disponible")
    window = "Grabar video de prueba (Q cancela)"
    instruction = f"Haz {args.aleteos} pellizcos" if args.aleteos != 1 else "Haz 1 pellizco"
    writer = None
    completed = False
    try:
        # Cuenta regresiva; de paso mide los FPS reales de la cámara.
        frames, start = 0, time.monotonic()
        while (elapsed := time.monotonic() - start) < COUNTDOWN_S:
            ok, frame = capture.read()
            if not ok:
                raise SystemExit("La cámara dejó de enviar imágenes")
            frames += 1
            view = cv2.flip(frame, 1)
            put_text(view, f"Preparate: {COUNTDOWN_S - int(elapsed)}", 40)
            put_text(view, instruction, 80)
            cv2.imshow(window, view)
            if cancelled():
                return
        fps = frames / elapsed

        height, width = frame.shape[:2]
        writer = cv2.VideoWriter(str(video_path), cv2.VideoWriter_fourcc(*"mp4v"),
                                 fps, (width, height))
        if not writer.isOpened():
            raise SystemExit("No se pudo crear el archivo de video")

        written, start = 0, time.monotonic()
        while (elapsed := time.monotonic() - start) < args.segundos:
            ok, frame = capture.read()
            if not ok:
                raise SystemExit("La cámara dejó de enviar imágenes")
            writer.write(frame)  # se guarda sin espejo, tal como llega de la cámara
            written += 1
            view = cv2.flip(frame, 1)
            put_text(view, f"GRABANDO {args.segundos - elapsed:4.1f} s", 40, (60, 60, 255))
            put_text(view, instruction, 80)
            cv2.imshow(window, view)
            if cancelled():
                return
        completed = True
    finally:
        if writer is not None:
            writer.release()
        capture.release()
        cv2.destroyAllWindows()
        if not completed and video_path.exists() and writer is not None:
            video_path.unlink()
            print("Grabación cancelada: no se guardó nada.")

    info = {
        "aleteos_esperados": args.aleteos,
        "nota": args.nota,
        "camara": args.camara,
        "segundos": round(elapsed, 1),
        "imagenes": written,
        "fps": round(written / elapsed, 1),
        "fecha": datetime.now().isoformat(timespec="seconds"),
    }
    json_path.write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Guardado {video_path.name} ({written} imágenes, {info['fps']} FPS).")
    print(f"Si hiciste un número distinto de pellizcos, corrige aleteos_esperados en {json_path.name}.")


if __name__ == "__main__":
    main()
