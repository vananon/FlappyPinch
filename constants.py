from pathlib import Path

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

# Obstáculos
PILLAR_WIDTH = 80
SAW_RADIUS = 34
METEOR_RADIUS = 22
METEOR_EXTRA_SPEED = 90
METEOR_FALL_SPEED = 25
PORTAL_GRACE_SECONDS = 1.0  # inmunidad para adaptarse tras un portal de gravedad

# Cabeza y viento
BIRD_MIN_X = 110
BIRD_MAX_X = 430
HEAD_SPEED = 240            # px/s con la cabeza totalmente inclinada
HEAD_DEADZONE = 0.15        # inclinaciones menores se ignoran
BIRD_RETURN_SPEED = 160     # px/s para volver al centro sin control de cabeza
WIND_PUSH = 90              # px/s
WIND_CALM_SECONDS = 3
WIND_GUST_SECONDS = 3

# Jefe final
BOSS_HP = 10
BOSS_RADIUS = 55
BOSS_X = 680
BOSS_ARRIVAL_SECONDS = 12   # dentro de la parte 5, tras recoger munición
BOSS_INTERVALS = (2.6, 2.2, 1.9)  # segundos entre ataques, por fase
BOSS_POINTS = 50

# Partes
SESSION_SECONDS = 300
PART_SECONDS = 60
PART_COUNT = 5
INTRO_SECONDS = 5           # aviso al entrar, sin obstáculos
REST_SECONDS = 9            # final de parte: solo objetos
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
ITEM_RADIUS = 16
ENEMY_EXTRA_SPEED = 60     # px/s por encima de la velocidad del nivel
ENEMY_RADIUS = 18
ENEMY_POINTS = 2
BULLET_SPEED = 600         # px/s
BULLET_RADIUS = 7
AIM_TOLERANCE = 60         # px de diferencia de altura para que el aleteo dispare
