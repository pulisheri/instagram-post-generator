from __future__ import annotations

from typing import List

from .models import (
    BrandTheme,
    Template,
    TextStyle,
    SectionRole,
)


def default_brand_theme() -> BrandTheme:
    # Warm editorial palette
    background = (253, 250, 245)  # off-white
    text_primary = (15, 15, 18)  # near-black
    text_secondary = (90, 90, 100)
    accent = (230, 70, 70)  # rich red
    accent_alt = (40, 110, 210)  # cool blue

    return BrandTheme(
        name="Default Editorial",
        background_color=background,
        primary_text_color=text_primary,
        secondary_text_color=text_secondary,
        accent_color=accent,
        accent_alt_color=accent_alt,
    )


def _make_text_styles(theme: BrandTheme):
    title_style = TextStyle(
        name="title",
        font_family="Georgia",  # resolved by render engine
        size=80,
        line_height=1.1,
        color=theme.primary_text_color,
    )
    body_style = TextStyle(
        name="body",
        font_family="Arial",
        size=40,
        line_height=1.3,
        color=theme.primary_text_color,
    )
    quote_style = TextStyle(
        name="quote",
        font_family="Georgia",
        size=60,
        line_height=1.2,
        color=theme.primary_text_color,
    )
    small_style = TextStyle(
        name="small",
        font_family="Arial",
        size=32,
        line_height=1.3,
        color=theme.secondary_text_color,
    )
    return title_style, body_style, quote_style, small_style


def all_templates(theme: BrandTheme | None = None) -> List[Template]:
    """Return the set of magazine-style templates."""
    if theme is None:
        theme = default_brand_theme()

    title_style, body_style, quote_style, small_style = _make_text_styles(theme)

    # Canvas: 1080x1350, with margins
    margin_x = 96
    margin_top = 120
    inner_width = 1080 - 2 * margin_x

    hook_template = Template(
        name="Hook Bold",
        supported_roles=[SectionRole.HOOK],
        background_color=theme.background_color,
        title_box=(margin_x, margin_top, inner_width, 540),
        body_box=(margin_x, margin_top + 560, inner_width, 300),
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
        title_box=(margin_x, margin_top, inner_width, 360),
        body_box=(margin_x, margin_top + 380, inner_width, 640),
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


def pick_template_for_role(role: SectionRole, theme: BrandTheme | None = None) -> Template:
    """Pick a reasonable template for a given section role."""
    for template in all_templates(theme):
        if role in template.supported_roles:
            return template
    # Fallback: first template
    return all_templates(theme)[0]

