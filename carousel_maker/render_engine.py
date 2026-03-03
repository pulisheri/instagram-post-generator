from __future__ import annotations

from typing import List, Dict, Tuple

from dataclasses import dataclass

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


@dataclass
class StyledWord:
    text: str
    bold: bool = False
    italic: bool = False


_FONT_CACHE: Dict[Tuple[str, int, bool, bool], ImageFont.ImageFont] = {}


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


def _load_font_variant(
    style: TextStyle,
    *,
    bold: bool = False,
    italic: bool = False,
) -> ImageFont.ImageFont:
    """Load a font variant (bold/italic) when available, falling back gracefully."""
    cache_key = (style.font_family, style.size, bold, italic)
    if cache_key in _FONT_CACHE:
        return _FONT_CACHE[cache_key]

    # Derive candidate file names from the logical family.
    family = style.font_family
    candidates: list[str] = []
    if bold and italic:
        candidates.extend(
            [
                f"{family}-BoldItalic.ttf",
                f"{family}-Bold-Italic.ttf",
                f"{family} Bold Italic.ttf",
            ]
        )
    elif bold:
        candidates.extend(
            [
                f"{family}-Bold.ttf",
                f"{family} Bold.ttf",
            ]
        )
    elif italic:
        candidates.extend(
            [
                f"{family}-Italic.ttf",
                f"{family} Italic.ttf",
            ]
        )

    # Always consider the base style as a fallback.
    base_candidates = [
        family,
        "arial.ttf",
        "Arial.ttf",
        "Georgia.ttf",
        "Times New Roman.ttf",
    ]
    candidates.extend(base_candidates)

    for name in candidates:
        try:
            font = ImageFont.truetype(name, style.size)
            _FONT_CACHE[cache_key] = font
            return font
        except OSError:
            continue

    font = ImageFont.load_default()
    _FONT_CACHE[cache_key] = font
    return font


def _parse_styled_words(text: str) -> List[StyledWord]:
    """
    Parse a markdown-like string into styled words.

    Supports:
    - *italic*
    - **bold**
    - **_bold+italic_** style via nested markers (treated as bold+italic when both toggles are on).
    """
    words: List[StyledWord] = []
    current = []
    bold = False
    italic = False

    i = 0
    length = len(text)
    while i < length:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < length else ""

        if ch == "*" and nxt == "*":
            # Toggle bold
            if current:
                words.append(StyledWord("".join(current), bold=bold, italic=italic))
                current = []
            bold = not bold
            i += 2
            continue
        if ch == "*":
            # Toggle italic
            if current:
                words.append(StyledWord("".join(current), bold=bold, italic=italic))
                current = []
            italic = not italic
            i += 1
            continue

        if ch.isspace():
            if current:
                words.append(StyledWord("".join(current), bold=bold, italic=italic))
                current = []
            i += 1
            continue

        current.append(ch)
        i += 1

    if current:
        words.append(StyledWord("".join(current), bold=bold, italic=italic))

    return words


def _measure_line_width(
    draw: ImageDraw.ImageDraw,
    words: List[StyledWord],
    style: TextStyle,
) -> int:
    """
    Measure line width approximately using the base font.

    For wrapping we can safely ignore bold/italic width differences.
    """
    if not words:
        return 0

    base_font = _load_font(style)
    text = " ".join(w.text for w in words)
    bbox = draw.textbbox((0, 0), text, font=base_font)
    return bbox[2] - bbox[0]


def _wrap_words(
    draw: ImageDraw.ImageDraw,
    words: List[StyledWord],
    style: TextStyle,
    max_width: int,
    *,
    style_for_metrics: TextStyle,
) -> List[List[StyledWord]]:
    """Word-wrap styled words into lines within max_width."""
    if not words:
        return []

    lines: List[List[StyledWord]] = []
    current: List[StyledWord] = []

    for word in words:
        candidate = current + [word]
        width = _measure_line_width(draw, candidate, style_for_metrics)
        if width <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = [word]

    if current:
        lines.append(current)

    # Simple widow/orphan fix: avoid a single-word last line when reasonable.
    if len(lines) >= 2:
        for _ in range(WIDOW_MAX_ADJUSTMENT_STEPS):
            last = lines[-1]
            prev = lines[-2]
            if len(last) >= WIDOW_MIN_LAST_LINE_WORDS:
                break
            if len(prev) <= WIDOW_MIN_PREV_LINE_WORDS:
                break

            move_word = prev[-1]
            candidate_prev = prev[:-1]
            candidate_last = [move_word] + last

            if (
                _measure_line_width(draw, candidate_prev, style_for_metrics)
                <= max_width
                and _measure_line_width(draw, candidate_last, style_for_metrics)
                <= max_width
            ):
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

    paragraphs_wrapped: list[List[List[StyledWord]]] = []
    for para in paragraphs:
        words = _parse_styled_words(para)
        para_lines = _wrap_words(
            draw,
            words,
            style,
            max_width,
            style_for_metrics=style,
        )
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
            current_x = x
            for i, word in enumerate(line):
                is_last = i == len(line) - 1
                font_variant = _load_font_variant(
                    style,
                    bold=word.bold,
                    italic=word.italic,
                )
                text = word.text if is_last else word.text + " "
                draw.text((current_x, current_y), text, font=font_variant, fill=style.color)
                bbox = draw.textbbox((0, 0), text, font=font_variant)
                word_width = bbox[2] - bbox[0]
                current_x += word_width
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

