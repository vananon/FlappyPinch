from pathlib import Path
from typing import NamedTuple

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
PROJECT_DIR = Path(__file__).resolve().parent

# --- Visión (Desarrollador A) ---
HAND_MODEL = PROJECT_DIR / "models" / "hand_landmarker.task"
CAMERA_INDEX = 0
# Pellizco = distancia(4, 8) / distancia(0, 9). Valores iniciales: calibrar con calibrar.py.
PINCH_ON = 0.25   # por debajo: empieza el pellizco (un aleteo)
PINCH_OFF = 0.40  # por encima: dedos abiertos, se puede volver a aletear
CAMERA_TIMEOUT_MS = 500  # sin imágenes durante este tiempo => hand_visible=False

# --- Juego (Desarrollador B) ---
# Valores iniciales: ajustar jugando con la cámara real.
GROUND_Y = 540            # px: borde superior del suelo
BIRD_X = 220
BIRD_RADIUS = 18
GRAVITY = 1100            # px/s²
FLAP_SPEED = -380         # px/s
PIPE_WIDTH = 80
PIPE_MARGIN = 50          # alto mínimo de cada tramo de tubería


class Level(NamedTuple):
    speed: float    # px/s
    gap: int        # hueco vertical entre tuberías
    spacing: int    # distancia horizontal entre tuberías


LEVELS = (
    Level(160, 230, 360),
    Level(185, 215, 345),
    Level(210, 200, 330),
    Level(235, 185, 320),
    Level(260, 170, 310),
)

SESSION_SECONDS = 300
LEVEL_SECONDS = 60
PRACTICE_FLAPS = 5
READY_SECONDS = 3
RESPAWN_SECONDS = 2
INVULNERABLE_SECONDS = 1.5
RESTART_DELAY_SECONDS = 3  # evita que un pellizco borre el resumen final
PREVIEW_SIZE = (160, 120)

# Corazones, objetos y enemigos
MAX_HEARTS = 5
HIT_INVULNERABLE_SECONDS = 1.5
KNOCKOUT_PENALTY = 10      # puntos que se pierden al quedarse sin corazones
START_AMMO = 3
AMMO_PICKUP = 3
MAX_AMMO = 9
SHIELD_SECONDS = 6
ITEM_CHANCE = 0.45         # probabilidad de un objeto por cada tubería nueva
ITEM_WEIGHTS = {"AMMO": 50, "HEAL": 25, "SHIELD": 25}
ITEM_RADIUS = 16
ENEMY_INTERVALS = (9.0, 8.0, 7.0, 6.0, 5.0)  # segundos entre enemigos, por nivel
ENEMY_EXTRA_SPEED = 60     # px/s por encima de la velocidad del nivel
ENEMY_RADIUS = 18
ENEMY_POINTS = 2
BULLET_SPEED = 600         # px/s
BULLET_RADIUS = 7
AIM_TOLERANCE = 60         # px de diferencia de altura para que el aleteo dispare
