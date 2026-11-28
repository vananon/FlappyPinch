"""Recorre el guion de cada parte: aviso, práctica, desafío y descanso."""
from collections import deque

from flappypinch.constants import INTRO_SECONDS, PART_SECONDS, REST_SECONDS
from flappypinch.game.parts import PARTS, Step


class Course:
    def __init__(self):
        self.number = 0  # parte actual (1 a 5); 0 = ninguna todavía

    def _load(self, steps):
        self.queue = deque(steps)
        self.travel = float(self.queue[0].dx)  # el primero aparece enseguida

    def _start_part(self, number: int):
        self.number = number
        self.resting = False
        self._load(PARTS[number - 1].practice)

    def update(self, dt: float, number: int, time_in_part: float, speed: float) -> list[Step]:
        """Devuelve los pasos que deben aparecer en este fotograma."""
        if number != self.number:
            self._start_part(number)
        if time_in_part < INTRO_SECONDS:
            return []
        part = PARTS[number - 1]
        if not self.resting and time_in_part >= PART_SECONDS - REST_SECONDS:
            self.resting = True
            self._load(part.rest)
        elif not self.queue and not self.resting:
            self.queue = deque(part.challenge)

        self.travel += speed * dt
        if self.queue and self.travel >= self.queue[0].dx:
            self.travel = 0.0
            return [self.queue.popleft()]
        return []
