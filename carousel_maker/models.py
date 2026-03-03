from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import List, Optional, Tuple, Dict


class SectionRole(Enum):
    HOOK = auto()
    CONTEXT = auto()
    IDEA = auto()
    QUOTE = auto()
    SUMMARY = auto()
    CTA = auto()


@dataclass
class Section:
    """A logical chunk of the input text."""

    role: SectionRole
    heading: Optional[str]
    body: str


@dataclass
class SlideContent:
    """Textual content for one slide before layout."""

    role: SectionRole
    title: Optional[str]
    body: str
    index: int  # 0-based index within the carousel


Color = Tuple[int, int, int, int]  # RGBA
Rect = Tuple[int, int, int, int]  # x, y, width, height


@dataclass
class TextStyle:
    name: str
    font_family: str  # logical name, resolved by render engine
    size: int
    line_height: float  # multiplier
    color: Color
    # Additional spacing between paragraphs, expressed as a multiple of the
    # base line height. A value of 0.0 means no extra gap.
    paragraph_spacing: float = 0.0


@dataclass
class Template:
    name: str
    supported_roles: List[SectionRole]
    background_color: Color
    title_box: Rect
    body_box: Rect
    title_style: TextStyle
    body_style: TextStyle


@dataclass
class BrandTheme:
    name: str
    background_color: Color
    primary_text_color: Color
    secondary_text_color: Color
    accent_color: Color
    accent_alt_color: Color


@dataclass
class SlideRenderSpec:
    """Fully specified slide ready for rendering."""

    content: SlideContent
    template: Template
    theme: BrandTheme


@dataclass
class DesignSettings:
    """Global design configuration for a carousel."""

    background_color: Color
    title_font_family: str
    body_font_family: str
    title_font_size: int
    body_font_size: int
    title_line_height: float
    body_line_height: float
    paragraph_spacing: float
    margin_x: int
    margin_top: int
    base_max_words_per_slide: int


def ensure_rgba(color: Tuple[int, int, int] | Color) -> Color:
    """
    Normalize a 3-tuple RGB or 4-tuple RGBA into a 4-tuple RGBA.

    This keeps backward compatibility with any existing RGB usages.
    """
    if len(color) == 4:
        return color  # type: ignore[return-value]
    r, g, b = color  # type: ignore[misc]
    return (r, g, b, 255)

