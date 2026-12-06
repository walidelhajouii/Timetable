# Timetable

A weekly school timetable app with a dark-themed desktop GUI, written in Python with Tkinter.

Create your subjects once, place them on the grid with a click, and rearrange them with drag and drop. A live bar tells you which lesson is happening now and what's next.

![Timetable in dark mode](screenshots/dark.png)

## Features

- **Subject library:** create each subject once (name, teacher, room and color), then reuse it everywhere. Edit it once and every lesson updates.
- **Quick placing:** select a subject, then click empty cells to place it.
- **Drag and drop:** move lessons with the mouse, or hold **Shift** to copy them.
- **Double lessons** that span two periods
- **Live "now" bar:** highlights today and the current lesson, with a countdown to the next one
- **A/B weeks:** two timetables that alternate every week, with the current week detected automatically
- **Conflict protection:** a lesson can't be placed on top of another one, and the target cell turns red while you drag
- **Statistics:** periods and real hours per subject, shown as a bar chart
- **Undo / Redo** with Ctrl+Z and Ctrl+Y (Cmd on macOS)
- **Export** as a PNG image, or as a printable HTML page you can save as a PDF
- **Editable period times:** set your own lesson times and number of periods
- **Dark and light mode** (Catppuccin Mocha and Latte)
- **Automatic saving** to `timetable.json`

| Light mode | Statistics |
| --- | --- |
| ![Light mode](screenshots/light.png) | ![Statistics](screenshots/statistics.png) |

## Requirements

- Python 3.8 or newer
- Tkinter (comes with Python on Windows and macOS)
- On Linux, if you get `No module named 'tkinter'`, run `sudo apt-get install python3-tk`
- Optional: [Pillow](https://pypi.org/project/pillow/) for PNG export (`pip install pillow`)

## How to run

```bash
git clone https://github.com/walidelhajouii/timetable.git
cd timetable
python3 app.py
```

## How to use

| Action | How |
| --- | --- |
| Add a subject | Click **+ Add subject** |
| Edit or delete a subject | Click **Edit** next to it |
| Add a lesson | Click an empty cell, choose the subject and single or double |
| Place a subject quickly | Click a subject in the list, then click empty cells (Esc to stop) |
| Edit or delete a lesson | Click the lesson |
| Move a lesson | Drag it |
| Copy a lesson | Hold Shift while dragging |
| Undo / Redo | Ctrl+Z / Ctrl+Y |

## Project structure

```
timetable/
├── app.py              # starts the app
├── models.py           # Subject, Lesson, Timetable and History classes (no GUI code)
├── storage.py          # saving and loading JSON
├── ui/
│   ├── main_window.py  # main window: toolbar, subject library, status bar
│   ├── grid.py         # the timetable grid with drag and drop
│   ├── dialogs.py      # popups for subjects, lessons and period times
│   ├── stats.py        # statistics window
│   ├── export.py       # PNG and HTML export
│   ├── theme.py        # colors and fonts
│   └── widgets.py      # reusable buttons and a scrollable list
└── tests/
    └── test_models.py  # pytest tests for the logic
```

The logic in `models.py` has no GUI code at all, so it can be tested on its own. Every change goes through one `change()` method in the main window, which takes an undo snapshot, applies the change, saves and redraws.

## Running the tests

```bash
pip install pytest
python3 -m pytest
```

## What I learned

- Object-oriented programming with classes and dataclasses
- Separating logic (models) from the user interface
- Drawing a custom, interactive grid on a Tkinter `Canvas`
- Drag and drop with mouse events
- Popup windows (`Toplevel`) and modal dialogs
- Working with dates and times (`datetime`)
- Undo / redo with snapshots
- Writing unit tests with pytest

## License

Released under the MIT License. See [LICENSE](LICENSE).
