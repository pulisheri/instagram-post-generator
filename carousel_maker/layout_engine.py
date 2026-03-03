from __future__ import annotations

from dataclasses import dataclass
from typing import List, Dict

from .models import Section, SectionRole, SlideContent


@dataclass
class RoleLayoutConfig:
    max_chars_per_slide: int
    max_words_per_slide: int | None = None


ROLE_LAYOUT_CONFIG: Dict[SectionRole, RoleLayoutConfig] = {
    # More generous defaults so a slide can comfortably hold multiple lines.
    SectionRole.HOOK: RoleLayoutConfig(max_chars_per_slide=1200, max_words_per_slide=80),
    SectionRole.CONTEXT: RoleLayoutConfig(max_chars_per_slide=1200, max_words_per_slide=90),
    SectionRole.IDEA: RoleLayoutConfig(max_chars_per_slide=1200, max_words_per_slide=80),
    SectionRole.QUOTE: RoleLayoutConfig(max_chars_per_slide=800, max_words_per_slide=60),
    SectionRole.SUMMARY: RoleLayoutConfig(max_chars_per_slide=1200, max_words_per_slide=80),
    SectionRole.CTA: RoleLayoutConfig(max_chars_per_slide=800, max_words_per_slide=60),
}


def _split_body_into_chunks(
    body: str,
    max_chars: int,
    max_words: int | None = None,
) -> List[str]:
    """
    Split a body string into chunks that fit within max_chars.

    Preference order:
    - paragraphs (split by blank lines)
    - then sentences
    - finally hard character splits if something is still too long
    """
    if not body:
        return [""]

    chunks: List[str] = []

    paragraphs = [p.strip() for p in body.split("\n\n") if p.strip()]
    current = ""

    def word_count(text: str) -> int:
        return len(text.split())

    def flush_current():
        nonlocal current
        if current:
            chunks.append(current.strip())
            current = ""

    for para in paragraphs:
        para = para.strip()
        if len(para) <= max_chars:
            candidate = para if not current else current + "\n\n" + para
            if len(candidate) <= max_chars and (
                max_words is None or word_count(candidate) <= max_words
            ):
                current = candidate
            else:
                flush_current()
                current = para
        else:
            # Paragraph itself is too big; split by sentences
            sentences = [s.strip() for s in _split_into_sentences(para) if s.strip()]
            for sent in sentences:
                if len(sent) <= max_chars:
                    candidate = (current + " " + sent).strip() if current else sent
                    if len(candidate) <= max_chars and (
                        max_words is None or word_count(candidate) <= max_words
                    ):
                        current = candidate
                    else:
                        flush_current()
                        current = sent
                else:
                    # Sentence still too long; hard split
                    flush_current()
                    for i in range(0, len(sent), max_chars):
                        chunks.append(sent[i : i + max_chars].strip())
                    current = ""

    flush_current()

    if not chunks:
        chunks.append(body.strip())

    return chunks


def _split_into_sentences(text: str) -> List[str]:
    # Very simple sentence splitter based on punctuation.
    import re

    parts = re.split(r"(?<=[.!?])\s+", text)
    return parts


def sections_to_slide_contents(
    sections: List[Section],
    base_max_words_per_slide: int | None = None,
) -> List[SlideContent]:
    """
    Convert logical sections into slide-sized chunks of text.

    Each section may become one or more SlideContent items if it is long.
    """
    slide_contents: List[SlideContent] = []
    index = 0

    for section in sections:
        config = ROLE_LAYOUT_CONFIG.get(
            section.role,
            ROLE_LAYOUT_CONFIG[SectionRole.IDEA],
        )
        max_chars = config.max_chars_per_slide
        max_words = config.max_words_per_slide

        if base_max_words_per_slide is not None:
            if max_words is None:
                max_words = base_max_words_per_slide
            else:
                # Scale per-role word limit relative to a 40-word baseline.
                baseline = 40
                factor = max_words / baseline
                max_words = max(5, int(base_max_words_per_slide * factor))

        heading = section.heading or ""
        body = section.body or ""

        # Compose combined text for splitting, but keep heading conceptually separate.
        combined = ""
        if heading:
            combined += heading.strip()
        if body:
            if combined:
                combined += "\n\n" + body.strip()
            else:
                combined = body.strip()

        if not combined:
            continue

        chunks = _split_body_into_chunks(
            combined,
            max_chars=max_chars,
            max_words=max_words,
        )

        for i, chunk in enumerate(chunks):
            # For multi-slide sections, repeat heading on each slide for clarity.
            # Title/body separation is approximated: first line as title when helpful.
            lines = chunk.split("\n", 1)
            title = lines[0].strip()
            body_for_slide = ""
            if len(lines) > 1:
                body_for_slide = lines[1].strip()

            slide_contents.append(
                SlideContent(
                    role=section.role,
                    title=title or None,
                    body=body_for_slide,
                    index=index,
                )
            )
            index += 1

    return slide_contents

