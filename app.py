"""
Timetable - a weekly school timetable app with a Tkinter GUI.

Run:  python3 app.py
"""

import tkinter as tk

from ui.main_window import TimetableApp


def main():
    root = tk.Tk()
    TimetableApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
