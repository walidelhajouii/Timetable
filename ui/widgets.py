"""Small reusable widgets."""

import tkinter as tk

from ui.theme import FONT, FONT_BOLD, mix


class FlatButton(tk.Label):
    """A colored button built from a Label.

    tk.Button ignores background colors on macOS; a Label doesn't,
    so buttons look the same on every operating system.
    """

    def __init__(self, parent, text, command, theme, bg=None, fg=None,
                 bold=True, padx=12, pady=6, **kwargs):
        bg = bg or theme["surface0"]
        fg = fg or theme["text"]
        super().__init__(parent, text=text, bg=bg, fg=fg,
                         font=FONT_BOLD if bold else FONT,
                         padx=padx, pady=pady, cursor="hand2", **kwargs)
        self.command = command
        self.normal_bg = bg
        self.hover_bg = mix(bg, theme["text"], 0.15)
        self.bind("<Button-1>", lambda e: self.command())
        self.bind("<Enter>", lambda e: self.config(bg=self.hover_bg))
        self.bind("<Leave>", lambda e: self.config(bg=self.normal_bg))

    def set_colors(self, bg, fg, theme):
        self.normal_bg = bg
        self.hover_bg = mix(bg, theme["text"], 0.15)
        self.config(bg=bg, fg=fg)


def styled_entry(parent, theme, width=20, textvariable=None):
    return tk.Entry(parent, font=FONT, bg=theme["surface0"], fg=theme["text"],
                    insertbackground=theme["text"], relief="flat", width=width,
                    highlightthickness=1, highlightbackground=theme["surface1"],
                    highlightcolor=theme["blue"], textvariable=textvariable)


def rounded_rect(canvas, x1, y1, x2, y2, r=8, **kwargs):
    """Draw a rounded rectangle on a canvas (a smoothed polygon)."""
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    points = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
              x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
              x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(points, smooth=True, **kwargs)


class ScrollFrame(tk.Frame):
    """A frame with a vertical scrollbar that only shows when needed.

    Put widgets inside `self.inner`.
    """

    def __init__(self, parent, bg, scrollbar_color):
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self.window = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.bar = tk.Canvas(self, width=6, bg=bg, highlightthickness=0)
        self.bar_color = scrollbar_color
        self.canvas.pack(side="left", fill="both", expand=True)
        self.bar.pack(side="right", fill="y", padx=(4, 0))

        self.inner.bind("<Configure>", lambda e: self.update_scroll())
        self.canvas.bind("<Configure>", self.on_resize)
        self.bar.bind("<Configure>", lambda e: self.draw_bar())
        for widget in (self, self.canvas, self.inner):
            widget.bind("<Enter>", lambda e: self.bind_wheel(True))
            widget.bind("<Leave>", lambda e: self.bind_wheel(False))

    def on_resize(self, event):
        self.canvas.itemconfigure(self.window, width=event.width)
        self.update_scroll()

    def bind_wheel(self, on):
        if on:
            self.bind_all("<MouseWheel>", self.on_wheel)
            self.bind_all("<Button-4>", lambda e: self.scroll(-1))
            self.bind_all("<Button-5>", lambda e: self.scroll(1))
        else:
            self.unbind_all("<MouseWheel>")
            self.unbind_all("<Button-4>")
            self.unbind_all("<Button-5>")

    def on_wheel(self, event):
        self.scroll(-1 if event.delta > 0 else 1)

    def scroll(self, step):
        if self.inner.winfo_reqheight() > self.canvas.winfo_height():
            self.canvas.yview_scroll(step, "units")
            self.draw_bar()

    def update_scroll(self):
        self.canvas.configure(scrollregion=(0, 0, self.inner.winfo_reqwidth(),
                                            self.inner.winfo_reqheight()))
        self.draw_bar()

    def draw_bar(self):
        self.bar.delete("all")
        total = self.inner.winfo_reqheight()
        visible = self.canvas.winfo_height()
        if total <= visible or visible <= 1:
            return
        top, bottom = self.canvas.yview()
        h = self.bar.winfo_height()
        self.bar.create_rectangle(1, top * h, 5, bottom * h,
                                  fill=self.bar_color, outline="")
