"""Pruebas del pájaro y las tuberías (lógica pura, sin pantalla)."""
import random

from bird import Bird
from constants import BIRD_RADIUS, FLAP_SPEED, GROUND_Y, LEVELS
from pipe import Pipe, PipeField


def test_gravity_makes_the_bird_fall():
    bird = Bird(300)
    bird.update(0.1)
    assert bird.y > 300 and bird.speed > 0


def test_flap_pushes_the_bird_up():
    bird = Bird(300)
    bird.flap()
    assert bird.speed == FLAP_SPEED
    bird.update(0.05)
    assert bird.y < 300


def test_ceiling_stops_the_bird_without_crashing():
    bird = Bird(BIRD_RADIUS + 1)
    bird.flap()
    bird.update(0.1)
    assert bird.y == BIRD_RADIUS and bird.speed == 0
    assert not bird.on_ground


def test_bird_stops_on_the_ground():
    bird = Bird(GROUND_Y - BIRD_RADIUS - 1)
    bird.update(0.5)
    assert bird.y == GROUND_Y - BIRD_RADIUS
    assert bird.on_ground


def test_pipe_collides_outside_the_gap_only():
    pipe = Pipe(x=100, gap_y=300, gap=200)
    x = 100 + pipe.width / 2
    assert not pipe.collides(x, 300, BIRD_RADIUS)
    assert pipe.collides(x, 100, BIRD_RADIUS)   # tubería superior
    assert pipe.collides(x, 500, BIRD_RADIUS)   # tubería inferior
    assert not pipe.collides(x + 300, 100, BIRD_RADIUS)  # lejos en horizontal


def test_each_passed_pipe_scores_once():
    field = PipeField(random.Random(1))
    field.pipes = [Pipe(x=200, gap_y=300, gap=200)]
    assert field.update(0.0, LEVELS[0], bird_x=200) == 0
    assert field.update(1.0, LEVELS[0], bird_x=200) == 1
    assert field.update(0.1, LEVELS[0], bird_x=200) == 0


def test_field_spawns_spaced_pipes_inside_the_play_area_and_drops_old_ones():
    field = PipeField(random.Random(1))
    level = LEVELS[0]
    for _ in range(1200):
        field.update(1 / 60, level, bird_x=0)
        for pipe in field.pipes:
            assert pipe.gap_y - pipe.gap / 2 > 0
            assert pipe.gap_y + pipe.gap / 2 < GROUND_Y
            assert pipe.x + pipe.width > 0
        xs = [p.x for p in field.pipes]
        assert all(b - a >= level.spacing - 1e-6 for a, b in zip(xs, xs[1:]))
    assert field.pipes


def test_five_levels_get_harder():
    assert len(LEVELS) == 5
    for easy, hard in zip(LEVELS, LEVELS[1:]):
        assert hard.speed > easy.speed
        assert hard.gap < easy.gap
