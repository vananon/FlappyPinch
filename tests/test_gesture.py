"""Pruebas de la lógica del pellizco y del controlador, sin cámara ni modelo."""
from threading import Event
from types import SimpleNamespace

import numpy as np
import pytest

from flappypinch.vision.gesture import GestureController, PinchDetector, pinch_ratio

WIDTH, HEIGHT = 640, 480


def make_hand(ratio, palm=0.3, cx=0.5, cy=0.5):
    """21 puntos normalizados cuya medida de pellizco es `ratio`.

    La palma (0 -> 9) es vertical y mide `palm` del alto de la imagen;
    el pulgar (4) y el índice (8) se separan en horizontal.
    """
    points = [SimpleNamespace(x=cx, y=cy) for _ in range(21)]
    palm_px = palm * HEIGHT
    points[0] = SimpleNamespace(x=cx, y=cy + palm)
    points[9] = SimpleNamespace(x=cx, y=cy)
    half_gap = ratio * palm_px / 2 / WIDTH
    points[4] = SimpleNamespace(x=cx - half_gap, y=cy - 0.1)
    points[8] = SimpleNamespace(x=cx + half_gap, y=cy - 0.1)
    return points


# --- medida del pellizco ---

@pytest.mark.parametrize("ratio", [0.05, 0.25, 0.4, 1.2])
def test_ratio_matches_construction(ratio):
    assert pinch_ratio(make_hand(ratio), WIDTH, HEIGHT) == pytest.approx(ratio)


def test_ratio_does_not_depend_on_distance_to_camera():
    near = pinch_ratio(make_hand(0.3, palm=0.45), WIDTH, HEIGHT)
    far = pinch_ratio(make_hand(0.3, palm=0.12), WIDTH, HEIGHT)
    assert near == pytest.approx(far)


def test_ratio_uses_pixels_not_normalized_units():
    # Misma separación normalizada en x y en y da distancias distintas en píxeles.
    hand = make_hand(0.0)
    hand[4] = SimpleNamespace(x=0.5, y=0.5)
    hand[8] = SimpleNamespace(x=0.6, y=0.5)  # 0.1 * 640 = 64 px
    palm_px = 0.3 * HEIGHT
    assert pinch_ratio(hand, WIDTH, HEIGHT) == pytest.approx(64 / palm_px)


def test_degenerate_palm_returns_none():
    hand = make_hand(0.3)
    hand[0] = SimpleNamespace(x=hand[9].x, y=hand[9].y)
    assert pinch_ratio(hand, WIDTH, HEIGHT) is None


# --- detector con histéresis ---

def feed(detector, ratios):
    return sum(detector.update(r) for r in ratios)


def test_one_pinch_gives_one_flap():
    d = PinchDetector(0.25, 0.40)
    assert feed(d, [0.8, 0.6, 0.3, 0.1]) == 1


def test_holding_fingers_together_gives_only_one_flap():
    d = PinchDetector(0.25, 0.40)
    assert feed(d, [0.8] + [0.1] * 200) == 1


def test_thirty_pinches_give_thirty_flaps():
    d = PinchDetector(0.25, 0.40)
    pinch = [0.7, 0.5, 0.3, 0.15, 0.1, 0.15, 0.3, 0.5]
    assert feed(d, pinch * 30) == 30


def test_noise_between_thresholds_does_not_flap():
    d = PinchDetector(0.25, 0.40)
    d.update(0.8)
    assert d.update(0.2) is True
    # Oscila entre los umbrales sin abrir del todo: no hay segundo aleteo.
    assert feed(d, [0.26, 0.39, 0.24, 0.38, 0.2, 0.39] * 10) == 0
    # Al abrir de verdad y volver a cerrar, sí.
    assert feed(d, [0.45, 0.2]) == 1


def test_needs_open_hand_before_first_flap():
    d = PinchDetector(0.25, 0.40)
    assert feed(d, [0.1, 0.1, 0.3]) == 0
    assert feed(d, [0.5, 0.1]) == 1


def test_hand_reappearing_closed_does_not_flap():
    d = PinchDetector(0.25, 0.40)
    feed(d, [0.8])
    assert feed(d, [None, None, 0.1, 0.1]) == 0
    assert feed(d, [0.6, 0.1]) == 1


def test_lost_hand_does_not_flap():
    d = PinchDetector(0.25, 0.40)
    assert feed(d, [0.8, None, None]) == 0


@pytest.mark.parametrize("on, off", [(0.4, 0.25), (0.3, 0.3), (0, 0.4)])
def test_invalid_thresholds_rejected(on, off):
    with pytest.raises(ValueError):
        PinchDetector(on, off)


# --- controlador con cámara y modelo simulados ---

class FakeWebcam:
    def __init__(self):
        self.finished = Event()

    def start(self):
        pass

    def stop(self):
        pass

    def read(self):
        return None


class FakeLandmarker:
    def __init__(self):
        self.hands = []
        self.timestamps = []

    def detect_for_video(self, image, timestamp_ms):
        self.timestamps.append(timestamp_ms)
        hand = self.hands.pop(0)
        return SimpleNamespace(hand_landmarks=[hand] if hand is not None else [])


class FakeClock:
    def __init__(self):
        self.ms = 1000

    def __call__(self):
        return self.ms


@pytest.fixture
def setup():
    clock = FakeClock()
    landmarker = FakeLandmarker()
    webcam = FakeWebcam()
    controller = GestureController(webcam=webcam, landmarker=landmarker, clock=clock,
                                   detector=PinchDetector(0.25, 0.40), timeout_ms=500)
    frame = np.zeros((HEIGHT, WIDTH, 3), np.uint8)

    def push(hand, capture_ms=None):
        landmarker.hands.append(hand)
        controller._process((clock.ms if capture_ms is None else capture_ms, frame))

    return controller, clock, push, webcam, landmarker


def test_poll_returns_none_without_new_frame(setup):
    controller, *_ = setup
    assert controller.poll() is None


def test_poll_reports_flap_once(setup):
    controller, clock, push, *_ = setup
    push(make_hand(0.8))
    state = controller.poll()
    assert state.hand_visible and not state.flap
    assert state.preview.shape == (HEIGHT, WIDTH, 3)

    push(make_hand(0.1))
    assert controller.poll().flap is True
    assert controller.poll() is None  # sin imagen nueva: no repite el aleteo
    push(make_hand(0.1))
    assert controller.poll().flap is False


def test_flap_not_lost_when_game_polls_late(setup):
    controller, clock, push, *_ = setup
    push(make_hand(0.8))
    push(make_hand(0.1))   # aleteo
    push(make_hand(0.1))   # otra imagen antes de que el juego llame a poll()
    assert controller.poll().flap is True


def test_no_hand_reports_not_visible(setup):
    controller, clock, push, *_ = setup
    push(None)
    state = controller.poll()
    assert state.hand_visible is False and state.flap is False
    assert state.preview is not None  # la imagen se sigue mostrando


def test_timeout_without_frames_reports_hand_not_visible(setup):
    controller, clock, push, *_ = setup
    push(make_hand(0.8))
    controller.poll()
    clock.ms += 400
    assert controller.poll() is None
    clock.ms += 200  # 600 ms sin imágenes
    state = controller.poll()
    assert state.hand_visible is False and state.flap is False and state.preview is None


def test_timeout_also_applies_before_first_frame(setup):
    controller, clock, *_ = setup
    clock.ms += 501
    assert controller.poll().hand_visible is False


def test_camera_failure_reports_hand_not_visible(setup):
    controller, clock, push, webcam, _ = setup
    webcam.finished.set()
    assert controller.camera_available is False
    assert controller.poll().hand_visible is False


def test_timestamps_strictly_increasing(setup):
    controller, clock, push, _, landmarker = setup
    for capture_ms in (100, 100, 99, 150):
        push(make_hand(0.8), capture_ms=capture_ms)
    ts = landmarker.timestamps
    assert all(b > a for a, b in zip(ts, ts[1:]))
