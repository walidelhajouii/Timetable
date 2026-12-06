"""Colors and fonts. Dark = Catppuccin Mocha, light = Catppuccin Latte."""

DARK = {
    "name": "dark",
    "base": "#1e1e2e",
    "mantle": "#181825",
    "crust": "#11111b",
    "surface0": "#313244",
    "surface1": "#45475a",
    "surface2": "#585b70",
    "text": "#cdd6f4",
    "subtext": "#a6adc8",
    "heading": "#f9e2af",
    "accent": "#f9e2af",
    "on_accent": "#1e1e2e",
    "green": "#a6e3a1",
    "red": "#f38ba8",
    "blue": "#89b4fa",
}

LIGHT = {
    "name": "light",
    "base": "#eff1f5",
    "mantle": "#e6e9ef",
    "crust": "#dce0e8",
    "surface0": "#ccd0da",
    "surface1": "#bcc0cc",
    "surface2": "#acb0be",
    "text": "#4c4f69",
    "subtext": "#6c6f85",
    "heading": "#df8e1d",
    "accent": "#df8e1d",
    "on_accent": "#ffffff",
    "green": "#40a02b",
    "red": "#d20f39",
    "blue": "#1e66f5",
}

THEMES = {"dark": DARK, "light": LIGHT}

# Pastel subject colors. They work on both themes with dark text on top.
SUBJECT_COLORS = {
    "blue": "#89b4fa",
    "peach": "#fab387",
    "green": "#a6e3a1",
    "purple": "#cba6f7",
    "yellow": "#f9e2af",
    "pink": "#f5c2e7",
    "teal": "#94e2d5",
    "rose": "#eba0ac",
}

LESSON_TEXT = "#1e1e2e"

FAMILY = "Helvetica"
FONT = (FAMILY, 11)
FONT_SMALL = (FAMILY, 9)
FONT_BOLD = (FAMILY, 11, "bold")
FONT_TITLE = (FAMILY, 18, "bold")
FONT_H2 = (FAMILY, 13, "bold")


def subject_color(color: str) -> str:
    """Turn a palette name or a hex value into a hex color."""
    if color in SUBJECT_COLORS:
        return SUBJECT_COLORS[color]
    if isinstance(color, str) and color.startswith("#") and len(color) == 7:
        return color
    return SUBJECT_COLORS["blue"]


def text_on(hex_color: str) -> str:
    """Dark or white text, whichever is easier to read on this background."""
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    luminance = 0.299 * r + 0.587 * g + 0.114 * b
    return LESSON_TEXT if luminance > 140 else "#ffffff"


def mix(color_a: str, color_b: str, amount: float) -> str:
    """Blend color_a toward color_b (amount 0..1)."""
    a = [int(color_a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(color_b[i:i + 2], 16) for i in (1, 3, 5)]
    c = [round(x + (y - x) * amount) for x, y in zip(a, b)]
    return "#{:02x}{:02x}{:02x}".format(*c)
