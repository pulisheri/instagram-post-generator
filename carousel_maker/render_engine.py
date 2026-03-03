from __future__ import annotations

from typing import List

from PIL import Image, ImageDraw, ImageFont
from PIL.Image import Image as PILImage

from .models import SlideRenderSpec, TextStyle

CANVAS_WIDTH = 1080
CANVAS_HEIGHT = 1350

WIDOW_MIN_LAST_LINE_WORDS = 2
WIDOW_MIN_PREV_LINE_WORDS = 2
WIDOW_MAX_ADJUSTMENT_STEPS = 5
LINE_HEIGHT_MIN_FACTOR = 0.9
LINE_HEIGHT_MAX_FACTOR = 1.6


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

    # Widow/orphan handling: avoid a single-word last line when possible.
    if len(lines) >= 2:
        for _ in range(WIDOW_MAX_ADJUSTMENT_STEPS):
            last_words = lines[-1].split()
            prev_words = lines[-2].split()
            if len(last_words) >= WIDOW_MIN_LAST_LINE_WORDS:
                break
            if len(prev_words) <= WIDOW_MIN_PREV_LINE_WORDS:
                break

            # Move one word from previous line to last line.
            move_word = prev_words[-1]
            prev_words = prev_words[:-1]
            candidate_prev = " ".join(prev_words)
            candidate_last = " ".join([move_word] + last_words)

            # Ensure we still fit within max_width for both lines.
            prev_bbox = draw.textbbox((0, 0), candidate_prev, font=font)
            last_bbox = draw.textbbox((0, 0), candidate_last, font=font)
            prev_width = prev_bbox[2] - prev_bbox[0]
            last_width = last_bbox[2] - last_bbox[0]

            if prev_width <= max_width and last_width <= max_width:
                lines[-2] = candidate_prev
                lines[-1] = candidate_last
            else:
                break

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

    # Split text into paragraphs separated by blank lines.
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    if not paragraphs:
        return

    paragraphs_wrapped: list[list[str]] = []
    for para in paragraphs:
        para_lines = _wrap_text(draw, para, font, max_width)
        if para_lines:
            paragraphs_wrapped.append(para_lines)

    total_lines = sum(len(p) for p in paragraphs_wrapped)
    if total_lines == 0:
        return

    ascent, descent = font.getmetrics()
    base_line_height_px = int((ascent + descent) * style.line_height)

    # Adjust vertical spacing to better fill the box.
    required_height = total_lines * base_line_height_px
    line_height_px = base_line_height_px

    if required_height + base_line_height_px < h and total_lines >= 2:
        target = h / float(total_lines)
        minimum = base_line_height_px * LINE_HEIGHT_MIN_FACTOR
        maximum = base_line_height_px * LINE_HEIGHT_MAX_FACTOR
        line_height_px = int(max(minimum, min(maximum, target)))

    paragraph_gap_px = int(base_line_height_px * style.paragraph_spacing)

    current_y = y
    for idx_p, para_lines in enumerate(paragraphs_wrapped):
        for line in para_lines:
            if current_y + line_height_px > y + h:
                return
            draw.text((x, current_y), line, font=font, fill=style.color)
            current_y += line_height_px
        if idx_p < len(paragraphs_wrapped) - 1:
            current_y += paragraph_gap_px


def render_slide(spec: SlideRenderSpec) -> PILImage:
    img = Image.new(
        "RGBA",
        (CANVAS_WIDTH, CANVAS_HEIGHT),
        color=spec.template.background_color,
    )
    draw = ImageDraw.Draw(img, "RGBA")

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

