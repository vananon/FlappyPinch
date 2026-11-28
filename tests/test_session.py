"""Pruebas del cronómetro, los niveles y el puntaje."""
import pytest

from flappypinch.game.session import Session


def test_session_lasts_five_minutes():
    session = Session()
    assert session.clock_text == "5:00"
    session.update(299.5)
    assert not session.finished
    session.update(1)
    assert session.finished
    assert session.remaining == 0 and session.clock_text == "0:00"


@pytest.mark.parametrize("elapsed, level", [
    (0, 1), (59.9, 1), (60, 2), (120, 3), (180, 4), (240, 5), (299.9, 5), (400, 5)])
def test_one_level_per_minute(elapsed, level):
    session = Session()
    session.update(elapsed)
    assert session.level == level


def test_score_and_crashes_accumulate():
    session = Session()
    session.add_points(2)
    session.add_crash()
    session.add_points(1)
    assert session.score == 3 and session.crashes == 1
