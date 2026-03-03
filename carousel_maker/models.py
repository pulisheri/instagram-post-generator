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


Color = Tuple[int, int, int]  # RGB
Rect = Tuple[int, int, int, int]  # x, y, width, height


@dataclass
class TextStyle:
    name: str
    font_family: str  # logical name, resolved by render engine
    size: int
    line_height: float  # multiplier
    color: Color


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

