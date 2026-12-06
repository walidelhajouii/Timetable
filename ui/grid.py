"""The timetable grid, drawn on a Canvas, with drag and drop."""

import tkinter as tk
from datetime import date

from models import DAYS_SHORT, PlacementError
from ui.theme import FONT, FONT_BOLD, FONT_SMALL, subject_color, text_on, mix
from ui.widgets import rounded_rect

TIME_COL = 86   # width of the time column
HEADER = 38     # height of the day header row
GAP = 4         # space between cells
DRAG_START = 6  # pixels the mouse must move before a drag starts


class TimetableGrid(tk.Canvas):
    def __init__(self, parent, app):
        self.app = app
        theme = app.theme
        super().__init__(parent, bg=theme["base"], highlightthickness=0)

        self.press = None        # (x, y, lesson_id or None, cell)
        self.dragging = False
        self.hover_cell = None

        self.bind("<Configure>", lambda e: self.redraw())
        self.bind("<ButtonPress-1>", self.on_press)
        self.bind("<B1-Motion>", self.on_drag)
        self.bind("<ButtonRelease-1>", self.on_release)
        self.bind("<Motion>", self.on_hover)
        self.bind("<Leave>", lambda e: self.set_hover(None))

    # ----- Geometry -----

    def geometry_info(self):
        width = max(self.winfo_width(), 300)
        height = max(self.winfo_height(), 200)
        periods = len(self.app.t.periods)
        cell_w = (width - TIME_COL - GAP) / 5
        cell_h = (height - HEADER - GAP) / max(periods, 1)
        return cell_w, cell_h, periods

    def cell_box(self, day, period, length=1):
        cell_w, cell_h, _ = self.geometry_info()
        x1 = TIME_COL + day * cell_w + GAP
        y1 = HEADER + period * cell_h + GAP
        return x1, y1, x1 + cell_w - GAP, y1 + cell_h * length - GAP

    def cell_at(self, x, y):
        cell_w, cell_h, periods = self.geometry_info()
        if x < TIME_COL or y < HEADER:
            return None
        day = int((x - TIME_COL) // cell_w)
        period = int((y - HEADER) // cell_h)
        if 0 <= day < 5 and 0 <= period < periods:
            return day, period
        return None

    # ----- Drawing -----

    def redraw(self):
        self.delete("all")
        theme, t = self.app.theme, self.app.t
        week = self.app.view_week
        cell_w, cell_h, periods = self.geometry_info()

        today = date.today()
        today_col = today.weekday() if (today.weekday() < 5 and
                                         t.week_for(today) == week) else None
        current = self.app.current_lesson_id

        # Day headers
        for day, name in enumerate(DAYS_SHORT):
            x1, _, x2, _ = self.cell_box(day, 0)
            if day == today_col:
                rounded_rect(self, x1, 6, x2, HEADER - 6, r=6, fill=theme["accent"])
                color = theme["on_accent"]
            else:
                color = theme["heading"]
            self.create_text((x1 + x2) / 2, HEADER / 2, text=name,
                             fill=color, font=FONT_BOLD)

        # Time column
        for p, (start, end) in enumerate(t.periods):
            _, y1, _, y2 = self.cell_box(0, p)
            mid = (y1 + y2) / 2
            self.create_text(10, mid - 8, text=str(p + 1), anchor="w",
                             fill=theme["text"], font=FONT_BOLD)
            self.create_text(10, mid + 9, text=f"{start}–{end}", anchor="w",
                             fill=theme["subtext"], font=FONT_SMALL)

        # Empty cells (today's column slightly highlighted)
        for day in range(5):
            for p in range(periods):
                x1, y1, x2, y2 = self.cell_box(day, p)
                fill = theme["surface0"]
                if day == today_col:
                    fill = mix(theme["surface0"], theme["accent"], 0.08)
                rounded_rect(self, x1, y1, x2, y2, r=6, fill=fill, outline="")

        # Lessons
        for lesson in t.lessons_for(week):
            subject = t.subjects[lesson.subject_id]
            bg = subject_color(subject.color)
            fg = text_on(bg)
            x1, y1, x2, y2 = self.cell_box(lesson.day, lesson.period, lesson.length)
            is_now = lesson.id == current
            rounded_rect(self, x1, y1, x2, y2, r=6, fill=bg,
                         outline=theme["green"] if is_now else "",
                         width=3 if is_now else 0)
            details = " · ".join(x for x in (subject.room, subject.teacher) if x)
            self.create_text(x1 + 8, y1 + 7, text=subject.name, anchor="nw",
                             fill=fg, font=FONT_BOLD, width=x2 - x1 - 14)
            if details and (y2 - y1) > 40:
                self.create_text(x1 + 8, y1 + 25, text=details, anchor="nw",
                                 fill=mix(fg, bg, 0.3), font=FONT_SMALL,
                                 width=x2 - x1 - 14)
            if lesson.length > 1:
                self.create_text(x2 - 8, y2 - 6, text="double", anchor="se",
                                 fill=mix(fg, bg, 0.35), font=FONT_SMALL)

        self.set_hover(self.hover_cell, force=True)

    def set_hover(self, cell, force=False):
        """Show a '+' on the empty cell under the mouse."""
        if cell == self.hover_cell and not force:
            return
        self.hover_cell = cell
        self.delete("hover")
        if cell is None or self.dragging:
            return
        day, period = cell
        if self.app.t.lesson_at(self.app.view_week, day, period):
            return
        theme = self.app.theme
        x1, y1, x2, y2 = self.cell_box(day, period)
        brush = self.app.brush_subject()
        if brush:
            color = subject_color(brush.color)
            rounded_rect(self, x1, y1, x2, y2, r=6, fill=mix(theme["surface0"], color, 0.35),
                         outline=color, width=2, tags="hover")
            self.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=f"+ {brush.name}",
                             fill=theme["text"], font=FONT_BOLD, tags="hover")
        else:
            rounded_rect(self, x1, y1, x2, y2, r=6, fill=theme["surface1"],
                         outline="", tags="hover")
            self.create_text((x1 + x2) / 2, (y1 + y2) / 2, text="+",
                             fill=theme["text"], font=(FONT[0], 16, "bold"), tags="hover")

    # ----- Mouse -----

    def on_hover(self, event):
        self.config(cursor="hand2" if self.cell_at(event.x, event.y) else "")
        self.set_hover(self.cell_at(event.x, event.y))

    def on_press(self, event):
        cell = self.cell_at(event.x, event.y)
        lesson = self.app.t.lesson_at(self.app.view_week, *cell) if cell else None
        self.press = (event.x, event.y, lesson.id if lesson else None, cell)
        self.dragging = False

    def on_drag(self, event):
        if not self.press or not self.press[2]:
            return
        x0, y0, lesson_id, _ = self.press
        if not self.dragging and abs(event.x - x0) + abs(event.y - y0) < DRAG_START:
            return
        self.dragging = True
        self.delete("hover")
        self.config(cursor="fleur")
        self.draw_ghost(lesson_id, event)

    def draw_ghost(self, lesson_id, event):
        self.delete("ghost")
        t, theme = self.app.t, self.app.theme
        lesson = t.get_lesson(lesson_id)
        cell = self.cell_at(event.x, event.y)
        copy_it = bool(event.state & 0x0001)  # Shift held
        if cell:
            day, period = cell
            try:
                t.check_placement(lesson.week, day, period, lesson.length,
                                  ignore_id=None if copy_it else lesson_id)
                color = theme["green"]
            except PlacementError:
                color = theme["red"]
            x1, y1, x2, y2 = self.cell_box(day, period, lesson.length)
            rounded_rect(self, x1, y1, x2, y2, r=6, fill="", outline=color,
                         width=3, dash=(6, 3), tags="ghost")
        subject = t.subjects[lesson.subject_id]
        bg = subject_color(subject.color)
        label = f"{'Copy' if copy_it else 'Move'}: {subject.name}"
        rounded_rect(self, event.x + 12, event.y + 8, event.x + 30 + 7 * len(label),
                     event.y + 34, r=6, fill=bg, outline="", tags="ghost")
        self.create_text(event.x + 20, event.y + 21, text=label, anchor="w",
                         fill=text_on(bg), font=FONT_BOLD, tags="ghost")

    def on_release(self, event):
        if not self.press:
            return
        _, _, lesson_id, start_cell = self.press
        self.press = None
        self.delete("ghost")
        self.config(cursor="")
        if self.dragging:
            self.dragging = False
            cell = self.cell_at(event.x, event.y)
            if cell:
                self.app.drop_lesson(lesson_id, *cell, copy_it=bool(event.state & 0x0001))
            return
        cell = self.cell_at(event.x, event.y)
        if cell is None or cell != start_cell:
            return
        if lesson_id:
            self.app.edit_lesson(lesson_id)
        else:
            self.app.cell_clicked(*cell)
