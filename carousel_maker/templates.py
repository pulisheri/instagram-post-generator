from __future__ import annotations

from typing import List

from .models import (
    BrandTheme,
    Template,
    TextStyle,
    SectionRole,
    DesignSettings,
    Color,
    ensure_rgba,
)
from .render_engine import CANVAS_WIDTH


def default_brand_theme() -> BrandTheme:
    """Baseline theme matching the existing warm editorial look."""
    background: Color = (253, 250, 245, 255)  # off-white
    text_primary: Color = (15, 15, 18, 255)  # near-black
    text_secondary: Color = (90, 90, 100, 255)
    accent: Color = (230, 70, 70, 255)  # rich red
    accent_alt: Color = (40, 110, 210, 255)  # cool blue

    return BrandTheme(
        name="Default Editorial",
        background_color=background,
        primary_text_color=text_primary,
        secondary_text_color=text_secondary,
        accent_color=accent,
        accent_alt_color=accent_alt,
    )


def build_theme_from_design(design: DesignSettings) -> BrandTheme:
    """
    Build a BrandTheme from global design settings.

    Text colors are derived from background luminance to keep contrast readable.
    """
    bg = ensure_rgba(design.background_color)
    r, g, b, a = bg

    # Relative luminance approximation
    luminance = 0.2126 * (r / 255.0) + 0.7152 * (g / 255.0) + 0.0722 * (b / 255.0)
    if luminance > 0.6:
        # Light background -> dark text
        primary: Color = (15, 15, 18, a)
        secondary: Color = (90, 90, 100, a)
    else:
        # Dark background -> light text
        primary = (245, 245, 248, a)
        secondary = (200, 200, 210, a)

    # Simple accent colors that work on both light and dark backgrounds.
    # Keep them opaque for clarity.
    accent: Color = (230, 70, 70, 255)
    accent_alt: Color = (40, 110, 210, 255)

    return BrandTheme(
        name="Custom From UI",
        background_color=bg,
        primary_text_color=primary,
        secondary_text_color=secondary,
        accent_color=accent,
        accent_alt_color=accent_alt,
    )


def _make_text_styles(theme: BrandTheme, design: DesignSettings):
    title_style = TextStyle(
        name="title",
        font_family=design.title_font_family,  # resolved by render engine
        size=design.title_font_size,
        line_height=design.title_line_height,
        color=theme.primary_text_color,
        paragraph_spacing=0.0,
    )
    body_style = TextStyle(
        name="body",
        font_family=design.body_font_family,
        size=design.body_font_size,
        line_height=design.body_line_height,
        color=theme.primary_text_color,
        paragraph_spacing=design.paragraph_spacing,
    )
    quote_style = TextStyle(
        name="quote",
        font_family=design.title_font_family,
        size=int(design.title_font_size * 0.8),
        line_height=max(design.title_line_height, 1.1),
        color=theme.primary_text_color,
        paragraph_spacing=design.paragraph_spacing,
    )
    small_style = TextStyle(
        name="small",
        font_family=design.body_font_family,
        size=max(int(design.body_font_size * 0.8), 16),
        line_height=design.body_line_height,
        color=theme.secondary_text_color,
        paragraph_spacing=design.paragraph_spacing,
    )
    return title_style, body_style, quote_style, small_style


def all_templates(theme: BrandTheme, design: DesignSettings) -> List[Template]:
    """Return the set of magazine-style templates based on the given design."""
    title_style, body_style, quote_style, small_style = _make_text_styles(theme, design)

    # Canvas: 1080x1350, with configurable margins
    margin_x = design.margin_x
    margin_top = design.margin_top
    inner_width = CANVAS_WIDTH - 2 * margin_x

    hook_template = Template(
        name="Hook Bold",
        supported_roles=[SectionRole.HOOK],
        background_color=theme.background_color,
        # Give the hook title more vertical space so longer headlines fit.
        title_box=(margin_x, margin_top, inner_width, 720),
        body_box=(margin_x, margin_top + 740, inner_width, 260),
        title_style=TextStyle(
            **{**title_style.__dict__, "size": 96}
        ),
        body_style=small_style,
    )

    context_template = Template(
        name="Context Column",
        supported_roles=[SectionRole.CONTEXT],
        background_color=theme.background_color,
        title_box=(margin_x, margin_top, inner_width, 200),
        body_box=(margin_x, margin_top + 220, inner_width, 760),
        title_style=title_style,
        body_style=body_style,
    )

    idea_template = Template(
        name="Idea Blocks",
        supported_roles=[SectionRole.IDEA],
        background_color=theme.background_color,
        title_box=(margin_x, margin_top, inner_width, 220),
        body_box=(margin_x, margin_top + 240, inner_width, 740),
        title_style=TextStyle(
            **{**title_style.__dict__, "size": 72}
        ),
        body_style=body_style,
    )

    quote_template = Template(
        name="Quote Centered",
        supported_roles=[SectionRole.QUOTE],
        background_color=theme.background_color,
        title_box=(margin_x, margin_top + 80, inner_width, 760),
        body_box=(margin_x, margin_top + 880, inner_width, 200),
        title_style=quote_style,
        body_style=small_style,
    )

    summary_template = Template(
        name="Summary CTA",
        supported_roles=[SectionRole.SUMMARY, SectionRole.CTA],
        background_color=theme.background_color,
        title_box=(margin_x, margin_top, inner_width, 420),
        body_box=(margin_x, margin_top + 440, inner_width, 640),
        title_style=title_style,
        body_style=body_style,
    )

    return [
        hook_template,
        context_template,
        idea_template,
        quote_template,
        summary_template,
    ]


def pick_template_for_role(
    role: SectionRole,
    theme: BrandTheme,
    design: DesignSettings,
) -> Template:
    """Pick a reasonable template for a given section role."""
    for template in all_templates(theme, design):
        if role in template.supported_roles:
            return template
    # Fallback: first template
    return all_templates(theme, design)[0]

