"""Herramienta para calibrar el pellizco y probar la cámara, sin el juego.

    .venv\\Scripts\\python.exe -m tools.calibrar --camara 0
    .venv\\Scripts\\python.exe -m tools.calibrar --camara 1 --on 0.22 --off 0.38

Muestra la cámara con los puntos de la mano, la medida del pellizco en vivo,
los dos umbrales y un contador de aleteos (prueba de los 30 pellizcos).
Teclas: R reinicia el contador, Q o Esc sale.

Para registrar una prueba manual en resultados_pruebas.csv (para el informe):

    .venv\\Scripts\\python.exe -m tools.calibrar --prueba "30 pellizcos" --esperados 30 --luz Aula

Al salir con Q se añade una fila con los aleteos contados y si coincide.
"""
import argparse
import csv
from datetime import datetime
from pathlib import Path
from time import monotonic

import cv2
import numpy as np

from flappypinch.constants import CAMERA_INDEX, PINCH_OFF, PINCH_ON, PROJECT_DIR
from flappypinch.vision.gesture import GestureController, PinchDetector

BAR_HEIGHT = 90
BAR_MAX = 1.0  # valor de la medida que llena la barra
RESULTS_CSV = PROJECT_DIR / "resultados_pruebas.csv"
CSV_FIELDS = ["fecha", "prueba", "dispositivo", "indice_camara", "luz", "umbral_on",
              "umbral_off", "esperados", "contados", "resultado", "fps_promedio"]


def save_result(path, args, flaps, fps):
    if args.esperados is None:
        result = ""
    else:
        result = "OK" if flaps == args.esperados else "FALLA"
    row = {
        "fecha": datetime.now().isoformat(sep=" ", timespec="seconds"),
        "prueba": args.prueba, "dispositivo": args.dispositivo,
        "indice_camara": args.camara, "luz": args.luz,
        "umbral_on": args.on, "umbral_off": args.off,
        "esperados": "" if args.esperados is None else args.esperados,
        "contados": flaps, "resultado": result, "fps_promedio": round(fps, 1),
    }
    new_file = not path.exists()
    # utf-8-sig para que Excel muestre bien las tildes.
    with path.open("a", newline="", encoding="utf-8-sig" if new_file else "utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
        if new_file:
            writer.writeheader()
        writer.writerow(row)
    print(f"Registrado en {path.name}: {args.prueba} -> {flaps} aleteos {result}")


def draw_panel(width, ratio, on, off, armed, flaps, hand_visible, fps):
    panel = np.full((BAR_HEIGHT, width, 3), 30, np.uint8)
    left, right, top, bottom = 10, width - 10, 40, 70

    def x_of(value):
        return int(left + min(value, BAR_MAX) / BAR_MAX * (right - left))

    cv2.rectangle(panel, (left, top), (right, bottom), (80, 80, 80), 1)
    if ratio is not None:
        color = (60, 60, 255) if not armed else (0, 220, 255)  # BGR
        cv2.rectangle(panel, (left, top), (x_of(ratio), bottom), color, -1)
    for value, label in ((on, "on"), (off, "off")):
        x = x_of(value)
        cv2.line(panel, (x, top - 5), (x, bottom + 5), (255, 255, 255), 2)
        cv2.putText(panel, f"{label} {value:.2f}", (x - 25, bottom + 18),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)

    if not hand_visible:
        text = "Mano no detectada"
    else:
        estado = "listo para aletear" if armed else "abre los dedos"
        text = f"Medida {ratio:.2f} - {estado}"
    cv2.putText(panel, text, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    cv2.putText(panel, f"Aleteos: {flaps}   {fps:4.1f} FPS", (width - 230, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (120, 255, 120), 1)
    return panel


def main():
    parser = argparse.ArgumentParser(description="Calibra el pellizco con la cámara.")
    parser.add_argument("--camara", type=int, default=CAMERA_INDEX, help="Índice de cámara")
    parser.add_argument("--on", type=float, default=PINCH_ON, help="Umbral de pellizco")
    parser.add_argument("--off", type=float, default=PINCH_OFF, help="Umbral de rearme")
    parser.add_argument("--prueba", help="Nombre de la prueba: al salir se registra en el CSV")
    parser.add_argument("--esperados", type=int, help="Aleteos que deberían contarse")
    parser.add_argument("--dispositivo", default="Webcam", help="Webcam, Camo USB, Camo WiFi...")
    parser.add_argument("--luz", default="", help="Condición de luz: Aula, Poca luz, Ventana...")
    parser.add_argument("--csv", default=str(RESULTS_CSV), help="Archivo de resultados")
    args = parser.parse_args()

    controller = GestureController(args.camara, detector=PinchDetector(args.on, args.off))
    flaps, frames, fps, fps_start = 0, 0, 0.0, monotonic()
    total_frames, session_start = 0, monotonic()
    preview, hand_visible = None, False
    window = "Calibrar pellizco (R reinicia, Q sale)"

    with controller:
        while True:
            state = controller.poll()
            if state is not None:
                hand_visible = state.hand_visible
                if state.preview is not None:
                    preview = state.preview
                    frames += 1
                    total_frames += 1
                if state.flap:
                    flaps += 1
                    print(f"Aleteo {flaps}")

            elapsed = monotonic() - fps_start
            if elapsed >= 1.0:
                fps, frames, fps_start = frames / elapsed, 0, monotonic()

            if not controller.camera_available:
                image = np.zeros((360, 640, 3), np.uint8)
                cv2.putText(image, f"Camara {args.camara} no disponible", (20, 180),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            elif preview is None:
                image = np.zeros((360, 640, 3), np.uint8)
                cv2.putText(image, "Esperando imagen de la camara...", (20, 180),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
            else:
                image = cv2.cvtColor(preview, cv2.COLOR_RGB2BGR)

            ratio = controller.last_ratio if hand_visible else None
            panel = draw_panel(image.shape[1], ratio, args.on, args.off,
                               controller.detector.armed, flaps, ratio is not None, fps)
            cv2.imshow(window, np.vstack([image, panel]))

            key = cv2.waitKey(15) & 0xFF
            if key in (ord("q"), 27):
                break
            if key == ord("r"):
                flaps = 0
            if cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1:
                break
    cv2.destroyAllWindows()

    if args.prueba:
        save_result(Path(args.csv), args, flaps, total_frames / (monotonic() - session_start))


if __name__ == "__main__":
    main()
