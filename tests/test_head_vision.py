"""Pruebas de la detección de la inclinación de la cabeza, sin cámara."""
import math
from threading import Event
from types import SimpleNamespace

import numpy as np
import pytest

from flappypinch.constants import FACE_MODEL
from flappypinch.vision.gesture import (CHIN, FOREHEAD, GestureController, PinchDetector,
                                        create_face_landmarker, head_tilt)

WIDTH, HEIGHT = 640, 480


def make_face(degrees):
    """Cara en espejo inclinada `degrees`: positivo = hacia la derecha de la pantalla."""
    points = [SimpleNamespace(x=0.5, y=0.5) for _ in range(478)]
    half = 100  # px entre el centro y cada punto
    dx = half * math.sin(math.radians(degrees))
    dy = half * math.cos(math.radians(degrees))
    points[FOREHEAD] = SimpleNamespace(x=(320 + dx) / WIDTH, y=(240 - dy) / HEIGHT)
    points[CHIN] = SimpleNamespace(x=(320 - dx) / WIDTH, y=(240 + dy) / HEIGHT)
    return points


@pytest.mark.parametrize("degrees, expected", [
    (0, 0.0), (10, 0.5), (-10, -0.5), (20, 1.0), (-20, -1.0), (45, 1.0), (-45, -1.0)])
def test_head_tilt_follows_the_mirrored_view(degrees, expected):
    assert head_tilt(make_face(degrees), WIDTH, HEIGHT) == pytest.approx(expected)


def test_degenerate_face_gives_no_tilt():
    face = make_face(0)
    face[CHIN] = face[FOREHEAD]
    assert head_tilt(face, WIDTH, HEIGHT) is None


class FakeWebcam:
    def __init__(self):
        self.finished = Event()

    def start(self):
        pass

    def stop(self):
        pass

    def read(self):
        return None


class FakeHand:
    def detect_for_video(self, image, timestamp_ms):
        return SimpleNamespace(hand_landmarks=[])


class FakeFace:
    def __init__(self):
        self.faces = []
        self.timestamps = []
        self.closed = False

    def detect_for_video(self, image, timestamp_ms):
        self.timestamps.append(timestamp_ms)
        face = self.faces.pop(0)
        return SimpleNamespace(face_landmarks=[face] if face is not None else [])

    def close(self):
        self.closed = True


@pytest.fixture
def setup():
    face = FakeFace()
    clock = {"ms": 1000}
    controller = GestureController(webcam=FakeWebcam(), landmarker=FakeHand(),
                                   face_landmarker=face, clock=lambda: clock["ms"],
                                   detector=PinchDetector(0.25, 0.40), timeout_ms=500)

    def push(landmarks):
        face.faces.append(landmarks)
        controller._process((clock["ms"], np.zeros((HEIGHT, WIDTH, 3), np.uint8)))

    return controller, face, clock, push


def test_poll_reports_head_tilt_even_without_a_hand(setup):
    controller, _, _, push = setup
    push(make_face(-20))
    state = controller.poll()
    assert state.head_tilt == pytest.approx(-1.0)
    assert state.hand_visible is False  # la pausa sigue dependiendo de la mano


def test_lost_face_reports_none(setup):
    controller, _, _, push = setup
    push(make_face(10))
    controller.poll()
    push(None)
    assert controller.poll().head_tilt is None


def test_stale_camera_reports_no_tilt(setup):
    controller, _, clock, push = setup
    push(make_face(10))
    controller.poll()
    clock["ms"] += 600
    assert controller.poll().head_tilt is None


def test_face_is_drawn_on_the_preview(setup):
    controller, _, _, push = setup
    push(make_face(0))
    assert controller.poll().preview.any()


def test_face_gets_increasing_timestamps_and_is_closed(setup):
    controller, face, _, push = setup
    push(make_face(0))
    push(make_face(0))
    assert face.timestamps[1] > face.timestamps[0]
    controller.stop_face()
    assert face.closed


def test_real_face_model_loads_and_finds_nothing_in_a_black_image():
    import mediapipe as mp

    assert FACE_MODEL.exists()
    with create_face_landmarker() as landmarker:
        image = mp.Image(image_format=mp.ImageFormat.SRGB,
                         data=np.zeros((HEIGHT, WIDTH, 3), np.uint8))
        assert not landmarker.detect_for_video(image, 1).face_landmarks
