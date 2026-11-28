from pathlib import Path

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
PROJECT_DIR = Path(__file__).resolve().parent.parent  # raíz del proyecto

# --- Visión (Desarrollador A) ---
HAND_MODEL = PROJECT_DIR / "models" / "hand_landmarker.task"
CAMERA_INDEX = 0
# Pellizco = distancia(4, 8) / distancia(0, 9). Valores iniciales: calibrar con calibrar.py.
FACE_MODEL = PROJECT_DIR / "models" / "face_landmarker.task"
HEAD_FULL_TILT_DEGREES = 20  # inclinación de la cabeza que equivale a 1.0
PINCH_ON = 0.25  # por debajo: empieza el pellizco (un aleteo)
PINCH_OFF = 0.40  # por encima: dedos abiertos, se puede volver a aletear
CAMERA_TIMEOUT_MS = 500  # sin imágenes durante este tiempo => hand_visible=False

# --- Juego (Desarrollador B) ---
# Audio
CUSTOM_AUDIO_DIR = PROJECT_DIR / "audio" / "custom"  # archivos propios (no van a Git)
MUSIC_VOLUME = 0.5
SFX_VOLUME = 0.7

# Menú: cursor controlado con la mano
POINTER_MARGIN = 0.22       # borde de la cámara que no se usa, para llegar a las esquinas
POINTER_SMOOTHING = 18      # mayor = el cursor sigue más rápido (y tiembla más)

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

# Puntería con la cabeza y disparo automático
AIM_MAX_DEGREES = 55        # ángulo máximo del pico, arriba o abajo
AIM_TURN_SPEED = 180        # grados/s al seguir la cabeza (suaviza el temblor)
AIM_KEY_SPEED = 100         # grados/s con las flechas arriba y abajo
HEAD_DEADZONE = 0.15        # inclinaciones menores se ignoran
FIRE_INTERVAL = 0.45        # segundos entre balas

# Jefe final
BOSS_HP = 26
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
SHIELD_SECONDS = 6
ITEM_RADIUS = 16
ENEMY_EXTRA_SPEED = 60     # px/s por encima de la velocidad del nivel
ENEMY_RADIUS = 18
ENEMY_POINTS = 2
BULLET_SPEED = 600         # px/s
BULLET_RADIUS = 7
