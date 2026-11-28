from pathlib import Path

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
PROJECT_DIR = Path(__file__).resolve().parent
SPRITES = PROJECT_DIR / "sprites"
FACE_MODEL = PROJECT_DIR / "models" / "face_landmarker.task"

# --- Visión (Desarrollador A) ---
HAND_MODEL = PROJECT_DIR / "models" / "hand_landmarker.task"
CAMERA_INDEX = 0
# Pellizco = distancia(4, 8) / distancia(0, 9). Valores iniciales: calibrar con calibrar.py.
PINCH_ON = 0.25   # por debajo: empieza el pellizco (un aleteo)
PINCH_OFF = 0.40  # por encima: dedos abiertos, se puede volver a aletear
CAMERA_TIMEOUT_MS = 500  # sin imágenes durante este tiempo => hand_visible=False
