"""Statistics window: hours per subject as a bar chart."""

import tkinter as tk

from models import to_minutes
from ui.theme import FONT, FONT_BOLD, FONT_H2, FONT_SMALL, subject_color
from ui.widgets import FlatButton, rounded_rect


def minutes_per_subject(timetable, week):
    """Real teaching minutes per subject, based on the period times."""
    result = {}
    for lesson in timetable.lessons_for(week):
        name = timetable.subjects[lesson.subject_id].name
        for p in range(lesson.period, lesson.period + lesson.length):
            start, end = timetable.periods[p]
            result[name] = result.get(name, 0) + to_minutes(end) - to_minutes(start)
    return result


def format_minutes(minutes):
    hours, mins = divmod(minutes, 60)
    return f"{hours}h {mins:02d}m" if hours else f"{mins}m"


class StatsWindow(tk.Toplevel):
    def __init__(self, parent, theme, timetable, week, show_week):
        super().__init__(parent)
        self.title("Statistics")
        self.configure(bg=theme["base"], padx=20, pady=16)
        self.transient(parent)
        self.bind("<Escape>", lambda e: self.destroy())

        counts = timetable.hours_per_subject(week)
        minutes = minutes_per_subject(timetable, week)
        colors = {s.name: subject_color(s.color) for s in timetable.subjects.values()}

        title = f"Week {week}" if show_week else "This week"
        tk.Label(self, text=f"Statistics · {title}", font=FONT_H2, bg=theme["base"],
                 fg=theme["text"]).pack(anchor="w")

        total_periods = sum(counts.values())
        total_minutes = sum(minutes.values())
        summary = tk.Frame(self, bg=theme["base"])
        summary.pack(fill="x", pady=10)
        for value, label in ((str(total_periods), "periods"),
                             (format_minutes(total_minutes), "of lessons"),
                             (str(len(counts)), "subjects")):
            card = tk.Frame(summary, bg=theme["surface0"], padx=14, pady=8)
            card.pack(side="left", padx=(0, 8))
            tk.Label(card, text=value, font=(FONT[0], 16, "bold"), bg=theme["surface0"],
                     fg=theme["text"]).pack(anchor="w")
            tk.Label(card, text=label, font=FONT_SMALL, bg=theme["surface0"],
                     fg=theme["subtext"]).pack(anchor="w")

        if not counts:
            tk.Label(self, text="No lessons yet. Add some to see statistics.",
                     font=FONT, bg=theme["base"], fg=theme["subtext"]).pack(pady=20)
        else:
            bar_h, gap, label_w, width = 26, 8, 120, 460
            height = len(counts) * (bar_h + gap)
            canvas = tk.Canvas(self, width=width, height=height, bg=theme["base"],
                               highlightthickness=0)
            canvas.pack(pady=(4, 0))
            biggest = max(counts.values())
            bar_space = width - label_w - 90
            for i, (name, periods) in enumerate(counts.items()):
                y = i * (bar_h + gap)
                canvas.create_text(label_w - 10, y + bar_h / 2, text=name, anchor="e",
                                   fill=theme["text"], font=FONT_BOLD)
                bar_w = max(8, bar_space * periods / biggest)
                rounded_rect(canvas, label_w, y, label_w + bar_w, y + bar_h, r=5,
                             fill=colors.get(name, theme["blue"]), outline="")
                canvas.create_text(label_w + bar_w + 8, y + bar_h / 2, anchor="w",
                                   text=f"{periods} · {format_minutes(minutes[name])}",
                                   fill=theme["subtext"], font=FONT_SMALL)

        FlatButton(self, "Close", self.destroy, theme).pack(anchor="e", pady=(14, 0))
