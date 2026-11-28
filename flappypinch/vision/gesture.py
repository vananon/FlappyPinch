"""Detección del pellizco (Hand Landmarker) y de la inclinación de la cabeza
(Face Landmarker) con MediaPipe.

Interfaz acordada con el juego:

    controller = GestureController(camera_index)
    controller.start()
    state = controller.poll()   # GestureState o None si no hay imagen nueva
    controller.stop()

La detección corre en un hilo aparte, así que poll() nunca espera a la cámara
ni al modelo y el juego mantiene sus 60 FPS.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from threading import Event, Lock, Thread
from time import monotonic_ns
from typing import Callable, Protocol, Sequence

import cv2
import mediapipe as mp
import numpy as np

from flappypinch.constants import (CAMERA_TIMEOUT_MS, FACE_MODEL, HAND_MODEL,
                                   HEAD_FULL_TILT_DEGREES, PINCH_OFF, PINCH_ON)
from flappypinch.vision.webcam import Webcam

# Índices de los puntos del rostro: frente y mentón (como en la demo del profesor).
FOREHEAD = 10
CHIN = 152

# Índices de los puntos de la mano en MediaPipe.
WRIST = 0
THUMB_TIP = 4
INDEX_TIP = 8
MIDDLE_MCP = 9
INDEX_MCP = 5   # puntero del menú: casi no se mueve al pellizcar

HAND_CONNECTIONS = (
    (0, 1), (1, 2), (2, 3), (3, 4),          # pulgar
    (0, 5), (5, 6), (6, 7), (7, 8),          # índice
    (5, 9), (9, 10), (10, 11), (11, 12),     # medio
    (9, 13), (13, 14), (14, 15), (15, 16),   # anular
    (13, 17), (0, 17), (17, 18), (18, 19), (19, 20),  # meñique y palma
)


class Landmark(Protocol):
    x: float
    y: float


@dataclass
class GestureState:
    flap: bool                  # True solo en la imagen donde empieza el pellizco
    hand_visible: bool
    preview: np.ndarray | None  # imagen RGB de la cámara (en espejo) con los puntos
    # -1.0 (izquierda) a 1.0 (derecha) en la vista en espejo; None = sin rostro.
    head_tilt: float | None = None
    # Puntero de la mano en la imagen en espejo (0..1); None = sin mano.
    cursor: tuple[float, float] | None = None


def now_ms() -> int:
    return monotonic_ns() // 1_000_000


def pinch_ratio(landmarks: Sequence[Landmark], width: int, height: int) -> float | None:
    """Distancia pulgar-índice dividida entre el tamaño de la palma, en píxeles.

    Los puntos vienen normalizados (0..1); se pasan a píxeles para que la
    relación de aspecto de la cámara no deforme las distancias. Dividir entre
    la palma (muñeca a base del dedo medio) hace que la medida no dependa de
    lo cerca que esté la mano. Devuelve None si la palma es demasiado pequeña.
    """
    def distance(a: int, b: int) -> float:
        pa, pb = landmarks[a], landmarks[b]
        return math.hypot((pa.x - pb.x) * width, (pa.y - pb.y) * height)

    palm = distance(WRIST, MIDDLE_MCP)
    if palm < 1.0:  # menos de un píxel: detección degenerada
        return None
    return distance(THUMB_TIP, INDEX_TIP) / palm


class PinchDetector:
    """Convierte la medida del pellizco en aleteos, con dos umbrales (histéresis).

    - Armado y medida < on  -> un aleteo y se desarma.
    - Desarmado y medida > off -> se vuelve a armar.
    - Entre on y off no cambia nada, así el ruido no produce aleteos.
    Empieza desarmado y se desarma al perder la mano: hay que mostrar los dedos
    abiertos antes del primer aleteo, y una mano que reaparece cerrada no aletea.
    """

    def __init__(self, on: float = PINCH_ON, off: float = PINCH_OFF):
        if not 0 < on < off:
            raise ValueError(f"Se requiere 0 < on < off (on={on}, off={off})")
        self.on = on
        self.off = off
        self.armed = False

    def update(self, ratio: float | None) -> bool:
        if ratio is None:
            self.armed = False
            return False
        if self.armed and ratio < self.on:
            self.armed = False
            return True
        if not self.armed and ratio > self.off:
            self.armed = True
        return False


def draw_hand(rgb: np.ndarray, landmarks: Sequence[Landmark], pinched: bool) -> None:
    height, width = rgb.shape[:2]
    points = [(round(p.x * width), round(p.y * height)) for p in landmarks]
    for a, b in HAND_CONNECTIONS:
        cv2.line(rgb, points[a], points[b], (0, 200, 0), 2)
    for point in points:
        cv2.circle(rgb, point, 3, (255, 255, 255), -1)
    # Línea pulgar-índice: roja si está pellizcando, amarilla si está abierta.
    color = (255, 60, 60) if pinched else (255, 220, 0)
    cv2.line(rgb, points[THUMB_TIP], points[INDEX_TIP], color, 3)
    for i in (THUMB_TIP, INDEX_TIP):
        cv2.circle(rgb, points[i], 7, color, -1)


def head_tilt(landmarks: Sequence[Landmark], width: int, height: int) -> float | None:
    """Inclinación de la cabeza a partir de la línea frente-mentón, en píxeles."""
    top, chin = landmarks[FOREHEAD], landmarks[CHIN]
    dx = (chin.x - top.x) * width
    dy = (chin.y - top.y) * height
    if math.hypot(dx, dy) < 1.0:  # detección degenerada
        return None
    # En espejo, inclinar la frente a la derecha produce un ángulo mayor de 90°.
    angle = math.degrees(math.atan2(dy, dx))
    return max(-1.0, min(1.0, (angle - 90) / HEAD_FULL_TILT_DEGREES))


def draw_head(rgb: np.ndarray, landmarks: Sequence[Landmark]) -> None:
    height, width = rgb.shape[:2]
    top, chin = [(round(landmarks[i].x * width), round(landmarks[i].y * height))
                 for i in (FOREHEAD, CHIN)]
    cv2.line(rgb, top, chin, (0, 200, 255), 3)
    for point in (top, chin):
        cv2.circle(rgb, point, 6, (0, 200, 255), -1)


def create_face_landmarker(model_path=FACE_MODEL):
    if not model_path.exists():
        raise FileNotFoundError(
            f"No se encontró el modelo {model_path}. Descárgalo según el README.")
    vision = mp.tasks.vision
    options = vision.FaceLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_buffer=model_path.read_bytes()),
        running_mode=vision.RunningMode.VIDEO,
        num_faces=1,
    )
    return vision.FaceLandmarker.create_from_options(options)


def create_landmarker(model_path=HAND_MODEL):
    if not model_path.exists():
        raise FileNotFoundError(
            f"No se encontró el modelo {model_path}. Descárgalo según el README.")
    vision = mp.tasks.vision
    options = vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_buffer=model_path.read_bytes()),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=1,
        min_hand_detection_confidence=0.5,
        min_hand_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )
    return vision.HandLandmarker.create_from_options(options)


class GestureController:
    """Lee la cámara, detecta la mano y publica el último estado para poll()."""

    def __init__(self, camera_index: int = 0, *, webcam=None, landmarker=None,
                 face_landmarker=None, detector: PinchDetector | None = None,
                 clock: Callable[[], int] = now_ms,
                 timeout_ms: int = CAMERA_TIMEOUT_MS):
        self.webcam = webcam if webcam is not None else Webcam(camera_index)
        self.landmarker = landmarker
        self.face_landmarker = face_landmarker
        self._head_tilt: float | None = None
        self._cursor: tuple[float, float] | None = None
        self.detector = detector or PinchDetector()
        self.clock = clock
        self.timeout_ms = timeout_ms

        self._lock = Lock()
        self._stop = Event()
        self._thread: Thread | None = None
        self._last_timestamp_ms = -1

        # Estado publicado por el hilo de detección y consumido por poll().
        self._new_frame = False
        self._pending_flap = False
        self._hand_visible = False
        self._preview: np.ndarray | None = None
        self._last_frame_ms = clock()
        self.last_ratio: float | None = None  # para calibrar.py y depuración

    # --- ciclo de vida ---
    def start(self) -> None:
        if self.landmarker is None:
            self.landmarker = create_landmarker()
        if self.face_landmarker is None:
            self.face_landmarker = create_face_landmarker()
        self._last_frame_ms = self.clock()
        self.webcam.start()
        self._thread = Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2)
        self.webcam.stop()
        if self.landmarker is not None and hasattr(self.landmarker, "close"):
            self.landmarker.close()
        self.stop_face()

    def stop_face(self) -> None:
        if self.face_landmarker is not None and hasattr(self.face_landmarker, "close"):
            self.face_landmarker.close()

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *exc):
        self.stop()

    @property
    def camera_available(self) -> bool:
        """False cuando la cámara no abrió o dejó de enviar imágenes por completo."""
        return not self.webcam.finished.is_set()

    # --- interfaz acordada ---
    def poll(self) -> GestureState | None:
        with self._lock:
            if self._new_frame:
                state = GestureState(self._pending_flap, self._hand_visible, self._preview,
                                     self._head_tilt, self._cursor)
                self._new_frame = False
                self._pending_flap = False
                return state
            stale = self.clock() - self._last_frame_ms > self.timeout_ms
        if stale or not self.camera_available:
            return GestureState(flap=False, hand_visible=False, preview=None)
        return None

    # --- hilo de detección ---
    def _run(self) -> None:
        while not self._stop.is_set():
            sample = self.webcam.read()
            if sample is None:
                if self.webcam.finished.is_set():
                    return
                self._stop.wait(0.003)
                continue
            self._process(sample)

    def _process(self, sample) -> None:
        capture_ms, frame = sample
        # MediaPipe exige marcas de tiempo estrictamente crecientes.
        timestamp_ms = max(int(capture_ms), self._last_timestamp_ms + 1)
        self._last_timestamp_ms = timestamp_ms

        rgb = cv2.cvtColor(cv2.flip(frame, 1), cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self.landmarker.detect_for_video(image, timestamp_ms)

        ratio = None
        hand = result.hand_landmarks[0] if result.hand_landmarks else None
        if hand is not None:
            height, width = rgb.shape[:2]
            ratio = pinch_ratio(hand, width, height)
        flap = self.detector.update(ratio)
        cursor = None
        if ratio is not None:
            cursor = (hand[INDEX_MCP].x, hand[INDEX_MCP].y)

        # El rostro se analiza antes de dibujar sobre la imagen compartida.
        face = None
        if self.face_landmarker is not None:
            faces = self.face_landmarker.detect_for_video(image, timestamp_ms).face_landmarks
            face = faces[0] if faces else None
        tilt = None
        if face is not None:
            height, width = rgb.shape[:2]
            tilt = head_tilt(face, width, height)

        if hand is not None:
            draw_hand(rgb, hand, pinched=not self.detector.armed)
        if face is not None:
            draw_head(rgb, face)

        with self._lock:
            self._head_tilt = tilt
            self._cursor = cursor
            self.last_ratio = ratio
            self._new_frame = True
            # Si el juego no llamó a poll() desde el último aleteo, no se pierde.
            self._pending_flap = self._pending_flap or flap
            self._hand_visible = ratio is not None
            self._preview = rgb
            self._last_frame_ms = self.clock()
