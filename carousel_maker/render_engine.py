from __future__ import annotations

from typing import List

from PIL import Image, ImageDraw, ImageFont
from PIL.Image import Image as PILImage

from .models import SlideRenderSpec, TextStyle

CANVAS_WIDTH = 1080
CANVAS_HEIGHT = 1350


def _load_font(style: TextStyle) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        style.font_family,
        "arial.ttf",
        "Arial.ttf",
        "Georgia.ttf",
        "Times New Roman.ttf",
    ]
    for name in candidates:
        try:
            return ImageFont.truetype(name, style.size)
        except OSError:
            continue
    return ImageFont.load_default()


def _wrap_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.ImageFont,
    max_width: int,
) -> list[str]:
    if not text:
        return []

    words = text.split()
    lines: list[str] = []
    current = ""

    for word in words:
        candidate = word if not current else current + " " + word
        bbox = draw.textbbox((0, 0), candidate, font=font)
        width = bbox[2] - bbox[0]
        if width <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word

    if current:
        lines.append(current)

    return lines


def _draw_text_block(
    draw: ImageDraw.ImageDraw,
    text: str,
    style: TextStyle,
    box: tuple[int, int, int, int],
) -> None:
    x, y, w, h = box
    font = _load_font(style)
    max_width = w

    lines = _wrap_text(draw, text, font, max_width)
    if not lines:
        return

    # Estimate vertical spacing
    ascent, descent = font.getmetrics()
    line_height_px = int((ascent + descent) * style.line_height)

    current_y = y
    for line in lines:
        if current_y + line_height_px > y + h:
            break
        draw.text((x, current_y), line, font=font, fill=style.color)
        current_y += line_height_px


def render_slide(spec: SlideRenderSpec) -> PILImage:
    img = Image.new("RGB", (CANVAS_WIDTH, CANVAS_HEIGHT), color=spec.template.background_color)
    draw = ImageDraw.Draw(img)

    # Title
    if spec.content.title:
        _draw_text_block(
            draw=draw,
            text=spec.content.title,
            style=spec.template.title_style,
            box=spec.template.title_box,
        )

    # Body
    if spec.content.body:
        _draw_text_block(
            draw=draw,
            text=spec.content.body,
            style=spec.template.body_style,
            box=spec.template.body_box,
        )

    # Simple accent underline for HOOK / SUMMARY / CTA roles
    from .models import SectionRole

    if spec.content.role in (SectionRole.HOOK, SectionRole.SUMMARY, SectionRole.CTA):
        x, y, w, _ = spec.template.title_box
        underline_y = y + 10
        accent_color = spec.theme.accent_color
        draw.rectangle(
            (x, underline_y, x + w * 0.25, underline_y + 10),
            fill=accent_color,
        )

    return img


def render_carousel(specs: list[SlideRenderSpec]) -> List[PILImage]:
    return [render_slide(spec) for spec in specs]

