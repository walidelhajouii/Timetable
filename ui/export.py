"""Export the timetable as a printable HTML page or a PNG image."""

import html

from models import DAYS
from ui.theme import subject_color, text_on


def export_html(timetable, week, path, title="Timetable"):
    """A clean, light, printable page. Open it in a browser and print or save as PDF."""
    rows = []
    skip = set()  # cells covered by a double lesson above
    for p, (start, end) in enumerate(timetable.periods):
        cells = [f'<th class="time">{p + 1}<br><small>{start}–{end}</small></th>']
        for day in range(5):
            if (day, p) in skip:
                continue
            lesson = timetable.lesson_at(week, day, p)
            if lesson is None:
                cells.append("<td></td>")
                continue
            if lesson.period != p:
                continue
            subject = timetable.subjects[lesson.subject_id]
            bg = subject_color(subject.color)
            details = " · ".join(html.escape(x) for x in (subject.room, subject.teacher) if x)
            span = ""
            if lesson.length > 1:
                span = f' rowspan="{lesson.length}"'
                for extra in range(1, lesson.length):
                    skip.add((day, p + extra))
            cells.append(
                f'<td{span} style="background:{bg};color:{text_on(bg)}">'
                f"<b>{html.escape(subject.name)}</b><br><small>{details}</small></td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")

    head = "".join(f"<th>{d}</th>" for d in DAYS)
    page = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>{html.escape(title)}</title>
<style>
body {{ font-family: Helvetica, Arial, sans-serif; margin: 24px; color: #4c4f69; }}
h1 {{ font-size: 22px; }}
table {{ border-collapse: separate; border-spacing: 4px; width: 100%; table-layout: fixed; }}
th {{ font-size: 13px; padding: 6px; }}
th.time {{ width: 90px; text-align: left; }}
td {{ background: #eff1f5; border-radius: 6px; padding: 8px; height: 44px;
      vertical-align: top; font-size: 13px; -webkit-print-color-adjust: exact;
      print-color-adjust: exact; }}
small {{ opacity: .75; }}
</style></head><body>
<h1>{html.escape(title)}</h1>
<table><tr><th class="time"></th>{head}</tr>
{"".join(rows)}
</table></body></html>"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(page)


def export_png(timetable, week, path):
    """Draw the timetable as an image. Needs Pillow: pip install pillow"""
    from PIL import Image, ImageDraw, ImageFont  # imported here so Pillow stays optional

    cell_w, cell_h, time_w, head_h, gap = 190, 64, 110, 44, 6
    periods = len(timetable.periods)
    width = time_w + 5 * cell_w + gap * 2
    height = head_h + periods * cell_h + gap * 2
    image = Image.new("RGB", (width, height), "#ffffff")
    draw = ImageDraw.Draw(image)

    def font(size, bold=False):
        names = (["DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"] if bold
                 else ["DejaVuSans.ttf", "Arial.ttf", "arial.ttf"])
        for name in names:
            try:
                return ImageFont.truetype(name, size)
            except OSError:
                continue
        return ImageFont.load_default()

    bold, small = font(15, True), font(12)

    for day, name in enumerate(DAYS):
        x = time_w + day * cell_w
        draw.text((x + cell_w / 2, head_h / 2), name, fill="#4c4f69", font=bold, anchor="mm")

    for p, (start, end) in enumerate(timetable.periods):
        y = head_h + p * cell_h
        draw.text((12, y + 14), str(p + 1), fill="#4c4f69", font=bold)
        draw.text((12, y + 36), f"{start}-{end}", fill="#6c6f85", font=small)
        for day in range(5):
            x = time_w + day * cell_w
            draw.rounded_rectangle((x, y, x + cell_w - gap, y + cell_h - gap),
                                   radius=8, fill="#eff1f5")

    for lesson in timetable.lessons_for(week):
        subject = timetable.subjects[lesson.subject_id]
        bg = subject_color(subject.color)
        fg = text_on(bg)
        x = time_w + lesson.day * cell_w
        y = head_h + lesson.period * cell_h
        draw.rounded_rectangle((x, y, x + cell_w - gap, y + cell_h * lesson.length - gap),
                               radius=8, fill=bg)
        draw.text((x + 10, y + 10), subject.name, fill=fg, font=bold)
        details = " · ".join(v for v in (subject.room, subject.teacher) if v)
        if details:
            draw.text((x + 10, y + 32), details, fill=fg, font=small)

    image.save(path)
