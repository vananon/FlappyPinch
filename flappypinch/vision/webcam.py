from threading import Event, Lock, Thread
from time import monotonic_ns

import cv2


class Webcam:
    """Publica el fotograma más reciente sin bloquear el bucle de pygame."""

    def __init__(self, index=0):
        self.index = index
        self.finished = Event()
        self.stop_requested = Event()
        self.lock = Lock()
        self.latest = None
        self.thread = Thread(target=self._capture, daemon=True)

    def start(self):
        self.thread.start()

    def _capture(self):
        stream = None
        try:
            stream = cv2.VideoCapture(self.index)
            while stream.isOpened() and not self.stop_requested.is_set():
                ok, frame = stream.read()
                if not ok:
                    break
                with self.lock:
                    self.latest = (monotonic_ns() // 1_000_000, frame)
        finally:
            if stream is not None:
                stream.release()
            self.finished.set()

    def read(self):
        with self.lock:
            latest, self.latest = self.latest, None
        return latest

    def stop(self):
        self.stop_requested.set()
        self.thread.join(timeout=2)
