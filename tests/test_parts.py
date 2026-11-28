"""Pruebas de las partes diseñadas a mano y de su recorrido."""
import pytest

from flappypinch.constants import GROUND_Y, INTRO_SECONDS, PART_SECONDS, REST_SECONDS
from flappypinch.game.course import Course
from flappypinch.game.parts import PARTS

SOLID = ("pillar", "saw")


def run_part(number, seconds, course=None, start=0.0):
    """Recorre una parte y devuelve [(tiempo, paso)] de todo lo que aparece."""
    course = course or Course()
    spawned, t, dt = [], start, 1 / 60
    while t < seconds:
        for step in course.update(dt, number, t, PARTS[number - 1].speed):
            spawned.append((t, step))
        t += dt
    return spawned


def test_five_parts_in_the_agreed_order():
    assert [p.name for p in PARTS] == ["ARRANQUE", "CACERÍA", "VACÍO", "INVERSIÓN", "NÚCLEO"]
    assert [p.boss for p in PARTS] == [False, False, False, False, True]


def test_no_ammo_pickups_because_bullets_are_unlimited():
    for part in PARTS:
        names = {dict(s.args)["name"] for s in part.practice + part.challenge + part.rest
                 if s.kind == "item"}
        assert names <= {"HEAL", "SHIELD"}


@pytest.mark.parametrize("number", range(1, 6))
def test_each_part_has_warning_then_content_then_clear_rest(number):
    spawned = run_part(number, PART_SECONDS)
    assert spawned
    assert min(t for t, _ in spawned) >= INTRO_SECONDS
    late = [s.kind for t, s in spawned if t >= PART_SECONDS - REST_SECONDS]
    assert "item" in late and set(late) <= {"item"}


@pytest.mark.parametrize("number", range(1, 6))
def test_a_part_always_plays_the_same(number):
    first = [(round(t, 3), s) for t, s in run_part(number, PART_SECONDS)]
    again = [(round(t, 3), s) for t, s in run_part(number, PART_SECONDS)]
    assert first == again


def test_changing_part_restarts_the_script():
    course = Course()
    run_part(1, 30, course)
    spawned = run_part(2, 20, course)
    assert min(t for t, _ in spawned) >= INTRO_SECONDS
    assert spawned[0][1] == PARTS[1].practice[0]


def test_new_mechanics_appear_in_their_part():
    kinds = [{s.kind for _, s in run_part(n, PART_SECONDS)} for n in range(1, 6)]
    assert "enemy" in kinds[1] and "enemy" not in kinds[0]
    assert "meteor" in kinds[2]
    assert {"saw", "gravity", "speed"} <= kinds[3]
    assert "meteor" not in kinds[0] and "gravity" not in kinds[0]


def sequences(part):
    """La práctica seguida del desafío repetido: así se ven también las uniones."""
    return part.practice + part.challenge + part.challenge


@pytest.mark.parametrize("part", PARTS, ids=lambda p: p.name)
def test_layout_is_fair_for_a_first_time_player(part):
    last_pillar, distance, seen_solid = None, 0, False
    for step in sequences(part):
        distance += step.dx
        if step.kind in SOLID:
            assert not seen_solid or distance >= 280, f"obstáculos demasiado juntos: {step}"
            distance, seen_solid = 0, True
        if step.kind == "pillar":
            values = dict(step.args)
            amp = values.get("amp", 0)
            assert values["gap"] >= 200
            assert values["y"] - amp - values["gap"] / 2 >= 20
            assert values["y"] + amp + values["gap"] / 2 <= GROUND_Y - 20
            if last_pillar is not None:
                assert abs(values["y"] - last_pillar) <= 160, f"salto brusco: {step}"
            last_pillar = values["y"]
        elif step.kind == "saw":
            values = dict(step.args)
            reach = 34 + values.get("amp", 0)
            assert max(values["y"] - reach, GROUND_Y - values["y"] - reach) >= 170


def test_every_gravity_challenge_returns_to_normal():
    for part in PARTS:
        values = [dict(s.args)["value"] for s in part.challenge if s.kind == "gravity"]
        if values:
            assert values[-1] == 1
