import os
import sys
from datetime import date, datetime

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import storage  # noqa: E402
from models import History, PlacementError, Timetable  # noqa: E402


@pytest.fixture
def tt():
    t = Timetable()
    t.add_subject("Math", "Mr. Smith", "101", "blue")
    t.add_subject("English", "Ms. Lee", "204", "peach")
    return t


def sid(t, name):
    return next(s.id for s in t.subjects.values() if s.name == name)


def test_subject_names_must_be_unique(tt):
    with pytest.raises(ValueError):
        tt.add_subject("math")


def test_subject_needs_a_name(tt):
    with pytest.raises(ValueError):
        tt.add_subject("   ")


def test_add_and_find_lesson(tt):
    lesson = tt.add_lesson(sid(tt, "Math"), day=0, period=2)
    assert tt.lesson_at("A", 0, 2) is lesson
    assert tt.lesson_at("A", 0, 3) is None


def test_double_lesson_covers_two_periods(tt):
    lesson = tt.add_lesson(sid(tt, "Math"), 1, 0, length=2)
    assert tt.lesson_at("A", 1, 0) is lesson
    assert tt.lesson_at("A", 1, 1) is lesson


def test_overlap_is_a_conflict(tt):
    tt.add_lesson(sid(tt, "Math"), 0, 1)
    with pytest.raises(PlacementError):
        tt.add_lesson(sid(tt, "English"), 0, 0, length=2)


def test_double_lesson_cannot_go_past_last_period(tt):
    last = len(tt.periods) - 1
    with pytest.raises(PlacementError):
        tt.add_lesson(sid(tt, "Math"), 0, last, length=2)


def test_move_and_copy(tt):
    lesson = tt.add_lesson(sid(tt, "Math"), 0, 0)
    tt.move_lesson(lesson.id, 2, 3)
    assert tt.lesson_at("A", 2, 3) is lesson
    tt.move_lesson(lesson.id, 4, 4, copy_it=True)
    assert tt.lesson_at("A", 2, 3) is lesson
    assert tt.lesson_at("A", 4, 4) is not None
    assert len(tt.lessons) == 2


def test_move_double_lesson_down_by_one_is_allowed(tt):
    lesson = tt.add_lesson(sid(tt, "Math"), 0, 0, length=2)
    tt.move_lesson(lesson.id, 0, 1)  # overlaps only itself
    assert lesson.period == 1


def test_deleting_subject_removes_its_lessons(tt):
    tt.add_lesson(sid(tt, "Math"), 0, 0)
    tt.add_lesson(sid(tt, "English"), 0, 1)
    tt.delete_subject(sid(tt, "Math"))
    assert len(tt.lessons) == 1


def test_weeks_a_and_b_are_separate(tt):
    tt.ab_weeks = True
    tt.add_lesson(sid(tt, "Math"), 0, 0, week="A")
    tt.add_lesson(sid(tt, "English"), 0, 0, week="B")  # same cell, other week
    assert len(tt.lessons) == 2


def test_week_alternates(tt):
    tt.ab_weeks = True
    tt.week_a_start = "2026-11-16"  # a Monday
    assert tt.week_for(date(2026, 11, 18)) == "A"
    assert tt.week_for(date(2026, 11, 25)) == "B"
    assert tt.week_for(date(2026, 12, 2)) == "A"
    assert tt.week_for(date(2026, 11, 11)) == "B"  # the week before


def test_without_ab_weeks_it_is_always_a(tt):
    assert tt.week_for(date(2026, 11, 25)) == "A"


def test_now_status(tt):
    math = tt.add_lesson(sid(tt, "Math"), 1, 0, length=2)   # Tue 08:00-09:35
    eng = tt.add_lesson(sid(tt, "English"), 1, 3)           # Tue 10:40
    current, nxt, minutes = tt.now_status(datetime(2026, 11, 17, 9, 0))
    assert current is math and nxt is eng and minutes == 100


def test_now_status_weekend(tt):
    assert tt.now_status(datetime(2026, 11, 21, 10, 0)) == (None, None, None)


def test_hours_per_subject(tt):
    tt.add_lesson(sid(tt, "Math"), 0, 0, length=2)
    tt.add_lesson(sid(tt, "Math"), 1, 0)
    tt.add_lesson(sid(tt, "English"), 2, 0)
    assert tt.hours_per_subject("A") == {"Math": 3, "English": 1}


def test_set_periods_validates(tt):
    with pytest.raises(ValueError):
        tt.set_periods([("09:00", "08:00")])
    with pytest.raises(ValueError):
        tt.set_periods([("08:00", "09:00"), ("08:30", "09:30")])


def test_cannot_remove_periods_that_are_in_use(tt):
    tt.add_lesson(sid(tt, "Math"), 0, 7)
    with pytest.raises(ValueError):
        tt.set_periods(tt.periods[:6])


def test_undo_redo(tt):
    history = History()
    history.record(tt)
    tt.add_lesson(sid(tt, "Math"), 0, 0)
    tt = history.undo(tt)
    assert tt.lessons == []
    tt = history.redo(tt)
    assert len(tt.lessons) == 1


def test_save_and_load_roundtrip(tt, tmp_path):
    tt.add_lesson(sid(tt, "Math"), 3, 4, length=2)
    path = tmp_path / "data.json"
    storage.save(tt, {"theme": "light"}, path=str(path))
    loaded, settings = storage.load(path=str(path))
    assert settings == {"theme": "light"}
    assert loaded.to_dict() == tt.to_dict()


def test_broken_file_starts_fresh(tmp_path):
    path = tmp_path / "data.json"
    path.write_text("{not json")
    loaded, settings = storage.load(path=str(path))
    assert loaded.subjects == {} and settings == {}
