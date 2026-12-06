"""The main window: header, toolbar, subject library, grid and status bar."""

import tkinter as tk
from datetime import date, datetime
from tkinter import filedialog, messagebox, ttk

import storage
from models import DAYS, History, PlacementError, to_minutes
from ui.dialogs import LessonDialog, PeriodsDialog, SubjectDialog
from ui.export import export_html, export_png
from ui.grid import TimetableGrid
from ui.stats import StatsWindow, format_minutes
from ui.theme import (FONT, FONT_BOLD, FONT_SMALL, FONT_TITLE, THEMES,
                      mix, subject_color)
from ui.widgets import FlatButton, ScrollFrame

REFRESH_MS = 30_000  # update the "now" bar every 30 seconds


class TimetableApp:
    def __init__(self, root):
        self.root = root
        self.t, self.settings = storage.load()
        self.theme = THEMES.get(self.settings.get("theme"), THEMES["dark"])
        self.history = History()
        self.view_week = self.t.week_for(date.today())
        self.brush_id = None           # subject selected for quick placing
        self.current_lesson_id = None  # lesson happening right now

        root.title("Timetable")
        root.geometry("1180x720")
        root.minsize(980, 620)
        for mod in ("Control", "Command"):
            root.bind(f"<{mod}-z>", lambda e: self.undo())
            root.bind(f"<{mod}-y>", lambda e: self.redo())
            root.bind(f"<{mod}-Shift-Z>", lambda e: self.redo())
        root.bind("<Escape>", lambda e: self.set_brush(None))

        self.build_ui()
        self.tick()

    # ================= Building the window =================

    def build_ui(self):
        """(Re)build every widget. Called at start and when the theme changes."""
        for child in self.root.winfo_children():
            child.destroy()
        th = self.theme
        self.root.configure(bg=th["base"])
        self.style_ttk()

        # Header
        header = tk.Frame(self.root, bg=th["base"])
        header.pack(fill="x", padx=20, pady=(14, 6))
        tk.Label(header, text="Timetable", font=FONT_TITLE, bg=th["base"],
                 fg=th["text"]).pack(side="left")
        self.now_label = tk.Label(header, text="", font=FONT_BOLD, bg=th["mantle"],
                                  fg=th["green"], padx=12, pady=6)
        self.now_label.pack(side="right")

        # Toolbar
        toolbar = tk.Frame(self.root, bg=th["base"])
        toolbar.pack(fill="x", padx=20, pady=(4, 10))
        self.week_bar = tk.Frame(toolbar, bg=th["base"])
        self.week_bar.pack(side="left")

        right = tk.Frame(toolbar, bg=th["base"])
        right.pack(side="right")
        theme_text = "Light mode" if th["name"] == "dark" else "Dark mode"
        for text, command in (("Undo", self.undo), ("Redo", self.redo),
                              ("Statistics", self.show_stats),
                              ("Export", self.show_export_menu),
                              ("Period times", self.edit_periods),
                              ("Clear week", self.clear_week),
                              (theme_text, self.toggle_theme)):
            button = FlatButton(right, text, command, th, bold=False, padx=10)
            button.pack(side="left", padx=(6, 0))
            if text == "Export":
                self.export_button = button

        # Status bar (packed before the body so it always stays visible)
        self.status_label = tk.Label(self.root, text="", font=FONT_SMALL, anchor="w",
                                     bg=th["mantle"], fg=th["subtext"], padx=20, pady=6)
        self.status_label.pack(fill="x", side="bottom")

        # Body: subject library + grid
        body = tk.Frame(self.root, bg=th["base"])
        body.pack(fill="both", expand=True, padx=20, pady=(0, 12))

        sidebar = tk.Frame(body, bg=th["mantle"], padx=12, pady=12, width=250)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        tk.Label(sidebar, text="Subjects", font=FONT_BOLD, bg=th["mantle"],
                 fg=th["heading"]).pack(anchor="w")
        FlatButton(sidebar, "+ Add subject", self.add_subject, th, bg=th["accent"],
                   fg=th["on_accent"]).pack(fill="x", pady=(8, 10))
        tk.Label(sidebar, text="Tip: select a subject, then click empty cells "
                               "to place it. Drag lessons to move them. Hold Shift "
                               "while dragging to copy.",
                 font=FONT_SMALL, bg=th["mantle"], fg=th["subtext"], justify="left",
                 wraplength=220).pack(side="bottom", anchor="w", pady=(10, 0))
        scroller = ScrollFrame(sidebar, th["mantle"], th["surface2"])
        scroller.pack(fill="both", expand=True)
        self.subject_list = scroller.inner

        self.grid = TimetableGrid(body, self)
        self.grid.pack(side="left", fill="both", expand=True, padx=(14, 0))

        self.refresh()

    def style_ttk(self):
        th = self.theme
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TCombobox", fieldbackground=th["surface0"], background=th["surface1"],
                        foreground=th["text"], arrowcolor=th["text"],
                        bordercolor=th["surface1"], lightcolor=th["surface0"],
                        darkcolor=th["surface0"])
        style.map("TCombobox", fieldbackground=[("readonly", th["surface0"])],
                  foreground=[("readonly", th["text"])],
                  selectbackground=[("readonly", th["surface0"])],
                  selectforeground=[("readonly", th["text"])])
        self.root.option_add("*TCombobox*Listbox.background", th["surface0"])
        self.root.option_add("*TCombobox*Listbox.foreground", th["text"])
        self.root.option_add("*TCombobox*Listbox.selectBackground", th["blue"])

    # ================= Refreshing =================

    def refresh(self):
        self.build_week_bar()
        self.build_subject_list()
        self.update_now(redraw=False)
        self.grid.redraw()

    def build_week_bar(self):
        th = self.theme
        for child in self.week_bar.winfo_children():
            child.destroy()
        if self.t.ab_weeks:
            this_week = self.t.week_for(date.today())
            for week in ("A", "B"):
                label = f"Week {week}" + (" (this week)" if week == this_week else "")
                active = week == self.view_week
                FlatButton(self.week_bar, label, lambda w=week: self.set_view_week(w), th,
                           bg=th["blue"] if active else th["surface0"],
                           fg=th["base"] if active else th["text"],
                           bold=active).pack(side="left", padx=(0, 6))
        FlatButton(self.week_bar, f"A/B weeks: {'On' if self.t.ab_weeks else 'Off'}",
                   self.toggle_ab, th, bold=False).pack(side="left", padx=(6, 0))

    def build_subject_list(self):
        th = self.theme
        for child in self.subject_list.winfo_children():
            child.destroy()
        subjects = sorted(self.t.subjects.values(), key=lambda s: s.name.lower())
        if not subjects:
            tk.Label(self.subject_list, text="No subjects yet.\nAdd your first one above.",
                     font=FONT, bg=th["mantle"], fg=th["subtext"],
                     justify="left").pack(anchor="w", pady=6)
            return
        counts = self.t.hours_per_subject(self.view_week)
        for subject in subjects:
            selected = subject.id == self.brush_id
            color = subject_color(subject.color)
            bg = mix(th["surface0"], color, 0.25) if selected else th["surface0"]
            row = tk.Frame(self.subject_list, bg=bg, padx=8, pady=4, cursor="hand2",
                           highlightthickness=2 if selected else 0,
                           highlightbackground=color)
            row.pack(fill="x", pady=2)

            dot = tk.Canvas(row, width=14, height=14, bg=bg, highlightthickness=0)
            dot.create_oval(1, 1, 13, 13, fill=color, outline="")
            dot.pack(side="left", padx=(0, 8))

            edit = tk.Label(row, text="Edit", font=FONT_SMALL, bg=bg, fg=th["blue"],
                            cursor="hand2")
            edit.pack(side="right")
            edit.bind("<Button-1>", lambda e, sid=subject.id: self.edit_subject(sid))

            text = tk.Frame(row, bg=bg)
            text.pack(side="left", fill="x", expand=True)
            tk.Label(text, text=subject.name, font=FONT_BOLD, bg=bg, fg=th["text"],
                     anchor="w").pack(fill="x")
            details = " · ".join(x for x in (subject.room, subject.teacher) if x)
            periods = counts.get(subject.name, 0)
            extra = f"{periods} period{'s' if periods != 1 else ''}/week"
            for line in (details, extra):
                if line:
                    tk.Label(text, text=line, font=FONT_SMALL, bg=bg, fg=th["subtext"],
                             anchor="w").pack(fill="x")


            for widget in (row, dot, text, *text.winfo_children()):
                widget.bind("<Button-1>", lambda e, sid=subject.id: self.toggle_brush(sid))

    # ================= The "now" bar =================

    def tick(self):
        self.update_now(redraw=True)
        self.root.after(REFRESH_MS, self.tick)

    def update_now(self, redraw=True):
        if not hasattr(self, "now_label") or not self.now_label.winfo_exists():
            return
        now = datetime.now()
        current, nxt, minutes = self.t.now_status(now)
        new_id = current.id if current else None
        changed = new_id != self.current_lesson_id
        self.current_lesson_id = new_id

        def name(lesson):
            return self.t.subjects[lesson.subject_id].name

        parts = []
        if current:
            end = self.t.periods[current.period + current.length - 1][1]
            left = to_minutes(end) - (now.hour * 60 + now.minute)
            parts.append(f"Now: {name(current)} ({format_minutes(left)} left)")
        if nxt:
            parts.append(f"Next: {name(nxt)} in {format_minutes(minutes)}")
        if not parts:
            parts.append("Weekend, no lessons" if now.weekday() > 4
                         else "No more lessons today")
        week = f"Week {self.t.week_for(now.date())}  ·  " if self.t.ab_weeks else ""
        self.now_label.config(text=week + "  ·  ".join(parts))
        if changed and redraw:
            self.grid.redraw()

    # ================= Making changes =================

    def change(self, action, message):
        """Run a change with undo support, save it, and refresh the screen."""
        self.history.record(self.t)
        try:
            action()
        except (PlacementError, ValueError) as error:
            self.history.discard_last()
            self.status(str(error), error=True)
            return False
        self.save()
        self.refresh()
        self.status(message)
        return True

    def save(self):
        try:
            storage.save(self.t, self.settings)
        except OSError as error:
            self.status(f"Couldn't save: {error}", error=True)

    def status(self, message, error=False):
        th = self.theme
        self.status_label.config(text=message, fg=th["red"] if error else th["subtext"])
        if error:
            self.root.bell()

    def undo(self):
        restored = self.history.undo(self.t)
        if restored is None:
            self.status("Nothing to undo.")
            return
        self.t = restored
        self.after_history("Undone.")

    def redo(self):
        restored = self.history.redo(self.t)
        if restored is None:
            self.status("Nothing to redo.")
            return
        self.t = restored
        self.after_history("Redone.")

    def after_history(self, message):
        if self.brush_id not in self.t.subjects:
            self.brush_id = None
        if not self.t.ab_weeks:
            self.view_week = "A"
        self.save()
        self.refresh()
        self.status(message)

    # ----- Subjects -----

    def brush_subject(self):
        return self.t.subjects.get(self.brush_id)

    def set_brush(self, subject_id):
        self.brush_id = subject_id
        self.build_subject_list()
        self.grid.set_hover(self.grid.hover_cell, force=True)
        if subject_id:
            self.status(f"Placing {self.t.subjects[subject_id].name}: click empty cells. "
                        "Press Esc or click the subject again to stop.")
        else:
            self.status("")

    def toggle_brush(self, subject_id):
        self.set_brush(None if self.brush_id == subject_id else subject_id)

    def add_subject(self):
        result = SubjectDialog(self.root, self.theme).run()
        if result:
            self.change(lambda: self.t.add_subject(result["name"], result["teacher"],
                                                   result["room"], result["color"]),
                        f"Added {result['name']}.")

    def edit_subject(self, subject_id):
        subject = self.t.subjects[subject_id]
        result = SubjectDialog(self.root, self.theme, subject).run()
        if not result:
            return
        if result["action"] == "delete":
            used = sum(1 for l in self.t.lessons if l.subject_id == subject_id)
            if used and not messagebox.askyesno(
                    "Delete subject",
                    f"Delete {subject.name} and its {used} lesson(s)?", parent=self.root):
                return
            if self.brush_id == subject_id:
                self.brush_id = None
            self.change(lambda: self.t.delete_subject(subject_id), f"Deleted {subject.name}.")
        else:
            self.change(lambda: self.t.update_subject(subject_id, result["name"],
                                                      result["teacher"], result["room"],
                                                      result["color"]),
                        f"Updated {result['name']}.")

    # ----- Lessons -----

    def where(self, day, period):
        return f"{DAYS[day]}, period {period + 1}"

    def cell_clicked(self, day, period):
        brush = self.brush_subject()
        if brush:
            self.change(lambda: self.t.add_lesson(brush.id, day, period, 1, self.view_week),
                        f"Added {brush.name} on {self.where(day, period)}.")
            return
        if not self.t.subjects:
            self.status("Add a subject first.")
            self.add_subject()
            if not self.t.subjects:
                return
        result = LessonDialog(self.root, self.theme, self.t, day, period).run()
        if result:
            name = self.t.subjects[result["subject_id"]].name
            self.change(lambda: self.t.add_lesson(result["subject_id"], day, period,
                                                  result["length"], self.view_week),
                        f"Added {name} on {self.where(day, period)}.")

    def edit_lesson(self, lesson_id):
        lesson = self.t.get_lesson(lesson_id)
        result = LessonDialog(self.root, self.theme, self.t, lesson.day, lesson.period,
                              lesson).run()
        if not result:
            return
        if result["action"] == "delete":
            self.change(lambda: self.t.remove_lesson(lesson_id), "Lesson deleted.")
        else:
            self.change(lambda: self.t.update_lesson(lesson_id, result["subject_id"],
                                                     result["length"]), "Lesson updated.")

    def drop_lesson(self, lesson_id, day, period, copy_it=False):
        lesson = self.t.get_lesson(lesson_id)
        if not copy_it and (lesson.day, lesson.period) == (day, period):
            return
        name = self.t.subjects[lesson.subject_id].name
        verb = "Copied" if copy_it else "Moved"
        self.change(lambda: self.t.move_lesson(lesson_id, day, period, copy_it),
                    f"{verb} {name} to {self.where(day, period)}.")

    # ----- Weeks -----

    def set_view_week(self, week):
        self.view_week = week
        self.refresh()

    def toggle_ab(self):
        turning_on = not self.t.ab_weeks
        if not turning_on and self.t.lessons_for("B") and not messagebox.askyesno(
                "Turn off A/B weeks",
                "Week B lessons will be hidden (not deleted). Continue?", parent=self.root):
            return

        def apply():
            self.t.ab_weeks = turning_on

        if self.change(apply, "A/B weeks turned " + ("on." if turning_on else "off.")):
            self.view_week = self.t.week_for(date.today())
            self.refresh()

    def clear_week(self):
        label = f"week {self.view_week}" if self.t.ab_weeks else "the timetable"
        if not self.t.lessons_for(self.view_week):
            self.status("There's nothing to clear.")
            return
        if messagebox.askyesno("Clear week", f"Remove all lessons from {label}?\n"
                               "You can undo this with Ctrl+Z.", parent=self.root):
            self.change(lambda: self.t.clear_week(self.view_week), "Cleared.")

    def edit_periods(self):
        result = PeriodsDialog(self.root, self.theme, self.t.periods).run()
        if result is not None:
            self.change(lambda: self.t.set_periods(result), "Period times updated.")

    # ----- Other windows -----

    def show_stats(self):
        StatsWindow(self.root, self.theme, self.t, self.view_week, self.t.ab_weeks)

    def show_export_menu(self):
        th = self.theme
        menu = tk.Menu(self.root, tearoff=0, bg=th["surface0"], fg=th["text"],
                       activebackground=th["blue"], activeforeground=th["base"])
        menu.add_command(label="Image (PNG)…", command=lambda: self.export("png"))
        menu.add_command(label="Printable page (HTML, for PDF)…",
                         command=lambda: self.export("html"))
        b = self.export_button
        menu.tk_popup(b.winfo_rootx(), b.winfo_rooty() + b.winfo_height())

    def export(self, kind):
        suffix = f" week {self.view_week}" if self.t.ab_weeks else ""
        path = filedialog.asksaveasfilename(
            parent=self.root, defaultextension=f".{kind}",
            initialfile=f"timetable{suffix.replace(' ', '-')}.{kind}",
            filetypes=[("PNG image", "*.png")] if kind == "png"
            else [("Web page", "*.html")])
        if not path:
            return
        try:
            if kind == "png":
                export_png(self.t, self.view_week, path)
            else:
                export_html(self.t, self.view_week, path, f"Timetable{suffix.title()}")
        except ImportError:
            self.status("PNG export needs Pillow: run 'pip install pillow', "
                        "or export as HTML instead.", error=True)
            return
        except OSError as error:
            self.status(f"Couldn't export: {error}", error=True)
            return
        tip = " Open it in a browser and print or save as PDF." if kind == "html" else ""
        self.status(f"Exported to {path}.{tip}")

    def toggle_theme(self):
        name = "light" if self.theme["name"] == "dark" else "dark"
        self.theme = THEMES[name]
        self.settings["theme"] = name
        self.save()
        self.build_ui()
