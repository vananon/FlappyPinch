"""Pruebas del pájaro y los obstáculos (lógica pura, sin pantalla)."""
from flappypinch.entities.bird import Bird
from flappypinch.constants import BIRD_RADIUS, FLAP_SPEED, GROUND_Y
from flappypinch.entities.obstacles import Meteor, Pillar, Portal, Saw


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


def test_ceiling_stops_the_bird_without_danger():
    bird = Bird(BIRD_RADIUS + 1)
    bird.flap()
    bird.update(0.1)
    assert bird.y == BIRD_RADIUS and bird.speed == 0
    assert not bird.on_danger_edge


def test_ground_is_the_danger_edge():
    bird = Bird(GROUND_Y - BIRD_RADIUS - 1)
    bird.update(0.5)
    assert bird.y == GROUND_Y - BIRD_RADIUS
    assert bird.on_danger_edge


def test_inverted_gravity_falls_up_and_flaps_down():
    bird = Bird(300)
    bird.set_gravity(-1)
    bird.update(0.1)
    assert bird.y < 300
    bird.flap()
    assert bird.speed == -FLAP_SPEED


def test_inverted_gravity_makes_the_ceiling_dangerous():
    bird = Bird(BIRD_RADIUS + 1)
    bird.set_gravity(-1)
    bird.update(0.5)
    assert bird.on_danger_edge
    bird = Bird(GROUND_Y - BIRD_RADIUS - 1)
    bird.set_gravity(-1)
    bird.speed = 500
    bird.update(0.1)
    assert bird.y == GROUND_Y - BIRD_RADIUS and not bird.on_danger_edge


def test_pillar_collides_outside_the_gap_only():
    pillar = Pillar(x=100, gap_y=300, gap=200)
    x = 100 + pillar.width / 2
    assert not pillar.collides(x, 300, BIRD_RADIUS)
    assert pillar.collides(x, 100, BIRD_RADIUS)
    assert pillar.collides(x, 500, BIRD_RADIUS)
    assert not pillar.collides(x + 300, 100, BIRD_RADIUS)


def test_moving_pillar_oscillates_around_its_center():
    pillar = Pillar(x=700, gap_y=270, gap=220, amp=50, period=2)
    seen = []
    for _ in range(120):
        pillar.update(1 / 60, speed=100)
        seen.append(pillar.gap_y)
    assert max(seen) > 310 and min(seen) < 230
    assert all(220 <= y <= 320 for y in seen)
    assert pillar.x < 700


def test_saw_collides_as_a_circle_and_can_move():
    saw = Saw(x=300, y=270, amp=60, period=2)
    assert saw.collides(300, 270 + saw.radius, BIRD_RADIUS)
    assert not saw.collides(300 + saw.radius + BIRD_RADIUS + 1, 270, BIRD_RADIUS)
    saw.update(0.5, speed=0)
    assert saw.y != 270


def test_meteor_flies_faster_than_the_scenery():
    meteor = Meteor(x=700, y=100)
    meteor.update(1, speed=100)
    assert meteor.x < 600 and meteor.y > 100


def test_each_obstacle_scores_once_when_passed():
    pillar = Pillar(x=200, gap_y=300, gap=200)
    assert not pillar.pass_by(bird_x=200)
    pillar.x = 50
    assert pillar.pass_by(bird_x=200)
    assert not pillar.pass_by(bird_x=200)


def test_portal_triggers_once_when_it_reaches_the_bird():
    portal = Portal(x=300, kind="gravity", value=-1)
    assert not portal.trigger(bird_x=220)
    portal.x = 215
    assert portal.trigger(bird_x=220)
    assert not portal.trigger(bird_x=220)


def test_offscreen():
    assert Saw(x=-100, y=100).offscreen
    assert not Saw(x=10, y=100).offscreen
