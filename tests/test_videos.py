"""Pruebas con el modelo real de MediaPipe sobre videos grabados con grabar_video.py.

Cada tests/videos/<nombre>.mp4 tiene al lado un <nombre>.json con los aleteos
esperados. El video pasa por el mismo camino que la cámara en vivo
(GestureController._process y poll()), así que se prueba la detección real
con resultados que se repiten en cada ejecución.

Solo estas pruebas:      python -m pytest -m video -v
Todo menos estas:        python -m pytest -m "not video"
"""
import json
from pathlib import Path
from threading import Event

import cv2
import pytest

from flappypinch.vision.gesture import GestureController, create_landmarker

VIDEOS_DIR = Path(__file__).parent / "videos"
CASES = sorted(VIDEOS_DIR.glob("*.json"))

pytestmark = pytest.mark.video


class NoWebcam:
    """El video reemplaza a la cámara; el controlador no abre ninguna."""

    def __init__(self):
        self.finished = Event()

    def start(self):
        pass

    def stop(self):
        pass

    def read(self):
        return None


def run_video(video_path: Path):
    """Pasa el video por el controlador y devuelve aleteos, imágenes y estadísticas."""
    capture = cv2.VideoCapture(str(video_path))
    assert capture.isOpened(), f"No se pudo abrir {video_path.name}"
    fps = capture.get(cv2.CAP_PROP_FPS) or 30.0

    clock = {"ms": 0}
    controller = GestureController(webcam=NoWebcam(), landmarker=create_landmarker(),
                                   clock=lambda: clock["ms"])
    flaps, frames, visible, flap_frames, ratios = 0, 0, 0, [], []
    try:
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            clock["ms"] = round(frames * 1000 / fps)
            controller._process((clock["ms"], frame))
            state = controller.poll()
            if state.flap:
                flaps += 1
                flap_frames.append(frames)
            visible += state.hand_visible
            if controller.last_ratio is not None:
                ratios.append(controller.last_ratio)
            frames += 1
    finally:
        capture.release()
        controller.landmarker.close()
    return {
        "aleteos": flaps,
        "imagenes": frames,
        "con_mano": visible,
        "segundos_de_aleteo": [round(f / fps, 1) for f in flap_frames],
        "medida_min": round(min(ratios), 2) if ratios else None,
        "medida_max": round(max(ratios), 2) if ratios else None,
    }


def case_params():
    if not CASES:
        return [pytest.param(None, marks=pytest.mark.skip(
            reason="No hay videos en tests/videos: grábalos con grabar_video.py"))]
    return [pytest.param(path, id=path.stem) for path in CASES]


@pytest.mark.parametrize("case", case_params())
def test_video_counts_expected_flaps(case):
    info = json.loads(case.read_text(encoding="utf-8"))
    video = case.with_suffix(".mp4")
    assert video.exists(), f"Falta {video.name}"

    result = run_video(video)
    print(f"\n{case.stem}: {result}")
    assert result["imagenes"] > 0, "El video no tiene imágenes"
    if info["aleteos_esperados"] > 0:
        assert result["con_mano"] > 0, "No se detectó la mano en ninguna imagen"
    assert result["aleteos"] == info["aleteos_esperados"], (
        f"{case.stem}: se esperaban {info['aleteos_esperados']} aleteos y se contaron "
        f"{result['aleteos']} (en los segundos {result['segundos_de_aleteo']}; "
        f"medida entre {result['medida_min']} y {result['medida_max']})")
