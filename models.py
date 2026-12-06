"""
Data models for the Timetable app.

This file has no GUI code, so the logic can be tested on its own.
"""

from __future__ import annotations

import copy
import uuid
from dataclasses import dataclass, field, asdict
from datetime import date, datetime, timedelta

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
DAYS_SHORT = ["Mon", "Tue", "Wed", "Thu", "Fri"]

DEFAULT_PERIODS = [
    ("08:00", "08:45"),
    ("08:50", "09:35"),
    ("09:50", "10:35"),
    ("10:40", "11:25"),
    ("11:40", "12:25"),
    ("12:30", "13:15"),
    ("14:00", "14:45"),
    ("14:50", "15:35"),
]


def new_id() -> str:
    return uuid.uuid4().hex[:8]


def parse_time(text: str) -> tuple[int, int]:
    """'08:05' -> (8, 5). Raises ValueError for invalid times."""
    hours, minutes = text.strip().split(":")
    h, m = int(hours), int(minutes)
    if not (0 <= h <= 23 and 0 <= m <= 59):
        raise ValueError(f"Invalid time: {text}")
    return h, m


def to_minutes(text: str) -> int:
    h, m = parse_time(text)
    return h * 60 + m


def monday_of(day: date) -> date:
    return day - timedelta(days=day.weekday())


@dataclass
class Subject:
    name: str
    teacher: str = ""
    room: str = ""
    color: str = "blue"  # a palette name like "blue", or a hex color like "#ff8800"
    id: str = field(default_factory=new_id)


@dataclass
class Lesson:
    subject_id: str
    day: int        # 0 = Monday ... 4 = Friday
    period: int     # 0 = first period
    length: int = 1  # 1 = single lesson, 2 = double lesson
    week: str = "A"  # "A" or "B"
    id: str = field(default_factory=new_id)

    def covers(self, period: int) -> bool:
        return self.period <= period < self.period + self.length


class PlacementError(Exception):
    """Raised when a lesson can't be placed (overlap or outside the grid)."""


class Timetable:
    def __init__(self):
        self.subjects: dict[str, Subject] = {}
        self.lessons: list[Lesson] = []
        self.periods: list[tuple[str, str]] = list(DEFAULT_PERIODS)
        self.ab_weeks: bool = False
        # A Monday that counts as week A. Weeks alternate from there.
        self.week_a_start: str = monday_of(date.today()).isoformat()

    # ----- Subjects -----

    def add_subject(self, name, teacher="", room="", color="blue") -> Subject:
        name = name.strip()
        if not name:
            raise ValueError("The subject needs a name.")
        if any(s.name.lower() == name.lower() for s in self.subjects.values()):
            raise ValueError(f"'{name}' already exists.")
        subject = Subject(name, teacher.strip(), room.strip(), color)
        self.subjects[subject.id] = subject
        return subject

    def update_subject(self, subject_id, name, teacher, room, color):
        name = name.strip()
        if not name:
            raise ValueError("The subject needs a name.")
        for s in self.subjects.values():
            if s.id != subject_id and s.name.lower() == name.lower():
                raise ValueError(f"'{name}' already exists.")
        s = self.subjects[subject_id]
        s.name, s.teacher, s.room, s.color = name, teacher.strip(), room.strip(), color

    def delete_subject(self, subject_id):
        """Delete a subject and every lesson that uses it."""
        self.subjects.pop(subject_id, None)
        self.lessons = [l for l in self.lessons if l.subject_id != subject_id]

    # ----- Lessons -----

    def lesson_at(self, week, day, period) -> Lesson | None:
        for lesson in self.lessons:
            if lesson.week == week and lesson.day == day and lesson.covers(period):
                return lesson
        return None

    def get_lesson(self, lesson_id) -> Lesson | None:
        return next((l for l in self.lessons if l.id == lesson_id), None)

    def check_placement(self, week, day, period, length, ignore_id=None):
        """Raise PlacementError if the lesson doesn't fit."""
        if not 0 <= day < len(DAYS):
            raise PlacementError("That day is outside the timetable.")
        if period < 0 or period + length > len(self.periods):
            raise PlacementError("A double lesson needs two free periods "
                                 "and doesn't fit at the end of the day."
                                 if length > 1 else
                                 "That period is outside the timetable.")
        for p in range(period, period + length):
            other = self.lesson_at(week, day, p)
            if other and other.id != ignore_id:
                name = self.subjects[other.subject_id].name
                raise PlacementError(
                    f"Conflict: period {p + 1} on {DAYS[day]} is already taken by {name}.")

    def add_lesson(self, subject_id, day, period, length=1, week="A") -> Lesson:
        if subject_id not in self.subjects:
            raise ValueError("Unknown subject.")
        self.check_placement(week, day, period, length)
        lesson = Lesson(subject_id, day, period, length, week)
        self.lessons.append(lesson)
        return lesson

    def update_lesson(self, lesson_id, subject_id, length):
        lesson = self.get_lesson(lesson_id)
        self.check_placement(lesson.week, lesson.day, lesson.period, length, ignore_id=lesson_id)
        lesson.subject_id, lesson.length = subject_id, length

    def move_lesson(self, lesson_id, day, period, copy_it=False) -> Lesson:
        """Move a lesson to a new cell (or copy it when copy_it is True)."""
        lesson = self.get_lesson(lesson_id)
        ignore = None if copy_it else lesson_id
        self.check_placement(lesson.week, day, period, lesson.length, ignore_id=ignore)
        if copy_it:
            return self.add_lesson(lesson.subject_id, day, period, lesson.length, lesson.week)
        lesson.day, lesson.period = day, period
        return lesson

    def remove_lesson(self, lesson_id):
        self.lessons = [l for l in self.lessons if l.id != lesson_id]

    def clear_week(self, week):
        self.lessons = [l for l in self.lessons if l.week != week]

    def lessons_for(self, week) -> list[Lesson]:
        return [l for l in self.lessons if l.week == week]

    # ----- Period times -----

    def set_periods(self, periods):
        """Replace the period times. Each must end after it starts, in order."""
        last_end = -1
        for start, end in periods:
            s, e = to_minutes(start), to_minutes(end)
            if e <= s:
                raise ValueError(f"{start}–{end}: the end must be after the start.")
            if s < last_end:
                raise ValueError(f"{start}–{end} overlaps the period before it.")
            last_end = e
        if len(periods) < len(self.periods):
            removed = len(periods)
            if any(l.period + l.length > removed for l in self.lessons):
                raise ValueError("Some lessons use the periods you're removing. "
                                 "Move or delete them first.")
        self.periods = [(s.strip(), e.strip()) for s, e in periods]

    # ----- Weeks -----

    def week_for(self, day: date) -> str:
        """Which week (A or B) a date belongs to."""
        if not self.ab_weeks:
            return "A"
        start = date.fromisoformat(self.week_a_start)
        weeks_between = (monday_of(day) - monday_of(start)).days // 7
        return "A" if weeks_between % 2 == 0 else "B"

    # ----- Live status -----

    def now_status(self, now: datetime):
        """Return (current_lesson, next_lesson, minutes_until_next) for this moment."""
        day = now.weekday()
        if day > 4:
            return None, None, None
        week = self.week_for(now.date())
        minutes_now = now.hour * 60 + now.minute
        todays = sorted((l for l in self.lessons if l.week == week and l.day == day),
                        key=lambda l: l.period)
        current = next_lesson = None
        for lesson in todays:
            start = to_minutes(self.periods[lesson.period][0])
            end = to_minutes(self.periods[lesson.period + lesson.length - 1][1])
            if start <= minutes_now < end:
                current = lesson
            elif start > minutes_now and next_lesson is None:
                next_lesson = lesson
        minutes = None
        if next_lesson:
            minutes = to_minutes(self.periods[next_lesson.period][0]) - minutes_now
        return current, next_lesson, minutes

    # ----- Statistics -----

    def hours_per_subject(self, week) -> dict[str, int]:
        """Number of periods per subject name in a week, most first."""
        counts: dict[str, int] = {}
        for lesson in self.lessons_for(week):
            name = self.subjects[lesson.subject_id].name
            counts[name] = counts.get(name, 0) + lesson.length
        return dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))

    # ----- Saving / loading -----

    def to_dict(self) -> dict:
        return {
            "subjects": [asdict(s) for s in self.subjects.values()],
            "lessons": [asdict(l) for l in self.lessons],
            "periods": [list(p) for p in self.periods],
            "ab_weeks": self.ab_weeks,
            "week_a_start": self.week_a_start,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Timetable":
        t = cls()
        for s in data.get("subjects", []):
            subject = Subject(**s)
            t.subjects[subject.id] = subject
        t.lessons = [Lesson(**l) for l in data.get("lessons", [])
                     if l.get("subject_id") in t.subjects]
        if data.get("periods"):
            t.periods = [tuple(p) for p in data["periods"]]
        t.ab_weeks = bool(data.get("ab_weeks", False))
        t.week_a_start = data.get("week_a_start", t.week_a_start)
        return t


class History:
    """Undo / redo using snapshots of the timetable."""

    def __init__(self, limit=100):
        self.undo_stack: list[dict] = []
        self.redo_stack: list[dict] = []
        self.limit = limit

    def record(self, timetable: Timetable):
        """Call this BEFORE changing the timetable."""
        self.undo_stack.append(copy.deepcopy(timetable.to_dict()))
        if len(self.undo_stack) > self.limit:
            self.undo_stack.pop(0)
        self.redo_stack.clear()

    def discard_last(self):
        """Drop the last snapshot (used when a change failed)."""
        if self.undo_stack:
            self.undo_stack.pop()

    def undo(self, timetable: Timetable) -> Timetable | None:
        if not self.undo_stack:
            return None
        self.redo_stack.append(copy.deepcopy(timetable.to_dict()))
        return Timetable.from_dict(self.undo_stack.pop())

    def redo(self, timetable: Timetable) -> Timetable | None:
        if not self.redo_stack:
            return None
        self.undo_stack.append(copy.deepcopy(timetable.to_dict()))
        return Timetable.from_dict(self.redo_stack.pop())
