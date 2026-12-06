"""Popup windows: subject editor, lesson editor, period times."""

import tkinter as tk
from tkinter import colorchooser, ttk

from models import DAYS
from ui.theme import FONT, FONT_BOLD, FONT_H2, FONT_SMALL, SUBJECT_COLORS, subject_color
from ui.widgets import FlatButton, styled_entry


class Dialog(tk.Toplevel):
    """Base class: a modal, themed popup. Read .result after it closes."""

    def __init__(self, parent, theme, title):
        super().__init__(parent)
        self.theme = theme
        self.result = None
        self.title(title)
        self.configure(bg=theme["base"], padx=20, pady=16)
        self.resizable(False, False)
        self.transient(parent)
        self.bind("<Escape>", lambda e: self.destroy())
        self.error_label = None

    def label(self, parent, text, **kw):
        return tk.Label(parent, text=text, bg=self.theme["base"],
                        fg=self.theme["subtext"], font=FONT, **kw)

    def show_error(self, message):
        if self.error_label:
            self.error_label.config(text=message)

    def add_error_line(self):
        self.error_label = tk.Label(self, text="", bg=self.theme["base"],
                                    fg=self.theme["red"], font=FONT_SMALL,
                                    wraplength=320, justify="left")
        self.error_label.pack(fill="x", pady=(6, 0))

    def run(self):
        """Show the dialog and wait until it's closed."""
        self.update_idletasks()
        parent = self.master
        x = parent.winfo_rootx() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - self.winfo_height()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.wait_visibility()
        self.grab_set()
        self.focus_set()
        self.wait_window()
        return self.result


class SubjectDialog(Dialog):
    """Create or edit a subject: name, teacher, room and color."""

    def __init__(self, parent, theme, subject=None):
        super().__init__(parent, theme, "Edit subject" if subject else "New subject")
        self.color = subject.color if subject else "blue"

        tk.Label(self, text="Edit subject" if subject else "New subject",
                 font=FONT_H2, bg=theme["base"], fg=theme["text"]).pack(anchor="w")

        form = tk.Frame(self, bg=theme["base"])
        form.pack(fill="x", pady=10)
        self.entries = {}
        for row, (key, label) in enumerate((("name", "Name"), ("teacher", "Teacher"),
                                            ("room", "Room"))):
            self.label(form, label).grid(row=row, column=0, sticky="w", pady=4)
            entry = styled_entry(form, theme, width=26)
            entry.grid(row=row, column=1, sticky="ew", padx=(10, 0), pady=4, ipady=4)
            if subject:
                entry.insert(0, getattr(subject, key))
            entry.bind("<Return>", lambda e: self.save())
            self.entries[key] = entry
        self.entries["name"].focus_set()

        self.label(self, "Color").pack(anchor="w")
        swatches = tk.Frame(self, bg=theme["base"])
        swatches.pack(fill="x", pady=(4, 0))
        self.swatch_canvas = tk.Canvas(swatches, height=34, width=8 * 34,
                                       bg=theme["base"], highlightthickness=0)
        self.swatch_canvas.pack(side="left")
        self.swatch_canvas.bind("<Button-1>", self.pick_swatch)
        FlatButton(swatches, "Custom…", self.pick_custom, theme,
                   bold=False, padx=8, pady=4).pack(side="left", padx=(8, 0))
        self.draw_swatches()

        self.add_error_line()

        buttons = tk.Frame(self, bg=theme["base"])
        buttons.pack(fill="x", pady=(12, 0))
        FlatButton(buttons, "Save", self.save, theme, bg=theme["accent"],
                   fg=theme["on_accent"]).pack(side="right")
        FlatButton(buttons, "Cancel", self.destroy, theme).pack(side="right", padx=8)
        if subject:
            FlatButton(buttons, "Delete subject", self.delete, theme,
                       fg=theme["red"]).pack(side="left")

    def draw_swatches(self):
        c = self.swatch_canvas
        c.delete("all")
        for i, (name, hex_color) in enumerate(SUBJECT_COLORS.items()):
            x = 4 + i * 34
            if name == self.color:
                c.create_oval(x - 2, 2, x + 28, 32, outline=self.theme["text"], width=2)
            c.create_oval(x + 2, 6, x + 24, 28, fill=hex_color, outline="")
        if self.color not in SUBJECT_COLORS:
            c.config(width=9 * 34)
            x = 4 + 8 * 34
            c.create_oval(x - 2, 2, x + 28, 32, outline=self.theme["text"], width=2)
            c.create_oval(x + 2, 6, x + 24, 28, fill=subject_color(self.color), outline="")

    def pick_swatch(self, event):
        index = int((event.x - 4) // 34)
        names = list(SUBJECT_COLORS)
        if 0 <= index < len(names):
            self.color = names[index]
            self.draw_swatches()

    def pick_custom(self):
        _, hex_color = colorchooser.askcolor(color=subject_color(self.color),
                                             parent=self, title="Pick a color")
        if hex_color:
            self.color = hex_color.lower()
            self.draw_swatches()

    def save(self):
        name = self.entries["name"].get().strip()
        if not name:
            self.show_error("Enter a name for the subject.")
            return
        self.result = {"action": "save", "name": name,
                       "teacher": self.entries["teacher"].get(),
                       "room": self.entries["room"].get(), "color": self.color}
        self.destroy()

    def delete(self):
        self.result = {"action": "delete"}
        self.destroy()


class LessonDialog(Dialog):
    """Pick a subject and single/double for a cell, or delete a lesson."""

    def __init__(self, parent, theme, timetable, day, period, lesson=None):
        super().__init__(parent, theme, "Edit lesson" if lesson else "Add lesson")
        self.timetable = timetable
        start, end = timetable.periods[period]

        tk.Label(self, text="Edit lesson" if lesson else "Add lesson", font=FONT_H2,
                 bg=theme["base"], fg=theme["text"]).pack(anchor="w")
        self.label(self, f"{DAYS[day]}, period {period + 1} ({start}–{end})").pack(anchor="w")

        self.subjects = sorted(timetable.subjects.values(), key=lambda s: s.name.lower())
        names = [s.name for s in self.subjects]

        self.label(self, "Subject").pack(anchor="w", pady=(12, 2))
        self.subject_var = tk.StringVar()
        combo = ttk.Combobox(self, values=names, textvariable=self.subject_var,
                             state="readonly", font=FONT, width=28)
        combo.pack(fill="x", ipady=3)
        if lesson:
            self.subject_var.set(timetable.subjects[lesson.subject_id].name)
        elif names:
            self.subject_var.set(names[0])

        self.label(self, "Length").pack(anchor="w", pady=(12, 2))
        self.length = tk.IntVar(value=lesson.length if lesson else 1)
        row = tk.Frame(self, bg=theme["base"])
        row.pack(anchor="w")
        for value, text in ((1, "Single"), (2, "Double")):
            tk.Radiobutton(row, text=text, value=value, variable=self.length,
                           bg=theme["base"], fg=theme["text"], font=FONT,
                           selectcolor=theme["surface0"], activebackground=theme["base"],
                           activeforeground=theme["text"],
                           highlightthickness=0).pack(side="left", padx=(0, 12))

        self.add_error_line()

        buttons = tk.Frame(self, bg=theme["base"])
        buttons.pack(fill="x", pady=(12, 0))
        FlatButton(buttons, "Save", self.save, theme, bg=theme["accent"],
                   fg=theme["on_accent"]).pack(side="right")
        FlatButton(buttons, "Cancel", self.destroy, theme).pack(side="right", padx=8)
        if lesson:
            FlatButton(buttons, "Delete lesson", self.delete, theme,
                       fg=theme["red"]).pack(side="left")
        self.bind("<Return>", lambda e: self.save())

    def save(self):
        name = self.subject_var.get()
        subject = next((s for s in self.subjects if s.name == name), None)
        if subject is None:
            self.show_error("Choose a subject.")
            return
        self.result = {"action": "save", "subject_id": subject.id,
                       "length": self.length.get()}
        self.destroy()

    def delete(self):
        self.result = {"action": "delete"}
        self.destroy()


class PeriodsDialog(Dialog):
    """Edit the start and end time of each period."""

    def __init__(self, parent, theme, periods):
        super().__init__(parent, theme, "Period times")
        tk.Label(self, text="Period times", font=FONT_H2, bg=theme["base"],
                 fg=theme["text"]).pack(anchor="w")
        self.label(self, "Use the 24-hour format, e.g. 08:00").pack(anchor="w")

        self.rows_frame = tk.Frame(self, bg=theme["base"])
        self.rows_frame.pack(fill="x", pady=10)
        self.rows = []
        for start, end in periods:
            self.add_row(start, end)

        edit = tk.Frame(self, bg=theme["base"])
        edit.pack(fill="x")
        FlatButton(edit, "+ Add period", self.add_empty_row, theme,
                   bold=False, padx=8, pady=4).pack(side="left")
        FlatButton(edit, "Remove last", self.remove_row, theme,
                   bold=False, padx=8, pady=4).pack(side="left", padx=8)

        self.add_error_line()

        buttons = tk.Frame(self, bg=theme["base"])
        buttons.pack(fill="x", pady=(12, 0))
        FlatButton(buttons, "Save", self.save, theme, bg=theme["accent"],
                   fg=theme["on_accent"]).pack(side="right")
        FlatButton(buttons, "Cancel", self.destroy, theme).pack(side="right", padx=8)

    def add_row(self, start="", end=""):
        index = len(self.rows)
        frame = tk.Frame(self.rows_frame, bg=self.theme["base"])
        frame.pack(fill="x", pady=2)
        tk.Label(frame, text=f"{index + 1}.", width=3, anchor="w", bg=self.theme["base"],
                 fg=self.theme["text"], font=FONT_BOLD).pack(side="left")
        start_entry = styled_entry(frame, self.theme, width=7)
        start_entry.insert(0, start)
        start_entry.pack(side="left", ipady=3)
        self.label(frame, "–").pack(side="left", padx=6)
        end_entry = styled_entry(frame, self.theme, width=7)
        end_entry.insert(0, end)
        end_entry.pack(side="left", ipady=3)
        self.rows.append((frame, start_entry, end_entry))

    def add_empty_row(self):
        if len(self.rows) >= 12:
            self.show_error("12 periods is the maximum.")
            return
        self.add_row()

    def remove_row(self):
        if len(self.rows) <= 1:
            self.show_error("You need at least one period.")
            return
        frame, _, _ = self.rows.pop()
        frame.destroy()

    def save(self):
        periods = [(s.get().strip(), e.get().strip()) for _, s, e in self.rows]
        self.result = periods
        self.destroy()
