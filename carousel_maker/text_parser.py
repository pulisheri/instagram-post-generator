from __future__ import annotations

import re
from typing import List

from .models import Section, SectionRole


def _split_blocks(raw_text: str) -> List[str]:
    """Split text into blocks separated by one or more blank lines."""
    # Normalize newlines
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    blocks: List[str] = []
    current: List[str] = []

    for line in text.split("\n"):
        if line.strip() == "":
            if current:
                blocks.append("\n".join(current).strip())
                current = []
        else:
            current.append(line.rstrip())

    if current:
        blocks.append("\n".join(current).strip())

    return [b for b in blocks if b]


def _classify_block(block: str, index: int, total: int) -> SectionRole:
    """Heuristic mapping from block to role."""
    first_line = block.split("\n", 1)[0].strip()
    lower = first_line.lower()

    if index == 0:
        return SectionRole.HOOK
    if index == 1:
        return SectionRole.CONTEXT

    if lower.startswith("cta:") or lower.startswith("call to action"):
        return SectionRole.CTA

    if first_line.startswith(">"):
        return SectionRole.QUOTE

    # Last block tends to be summary or CTA if not explicitly marked
    if index == total - 1:
        return SectionRole.SUMMARY

    return SectionRole.IDEA


def parse_text_to_sections(raw_text: str) -> List[Section]:
    """
    Parse raw pasted text into logical sections with roles.

    Heuristics:
    - Blank lines break sections.
    - First non-empty block -> HOOK.
    - Second block -> CONTEXT.
    - Blocks starting with 'CTA:' or 'Call to action' -> CTA.
    - Blocks starting with '>' -> QUOTE.
    - Last block (if not CTA) -> SUMMARY.
    - All others -> IDEA.
    """
    blocks = _split_blocks(raw_text)
    if not blocks:
        return []

    sections: List[Section] = []
    total = len(blocks)
    for idx, block in enumerate(blocks):
        role = _classify_block(block, idx, total)

        lines = block.split("\n")
        heading = None
        body_lines = lines

        # Use first line as heading when helpful
        if len(lines) > 1:
            heading = lines[0].strip("> ").strip()
            body_lines = lines[1:]
        else:
            # Single line section – treat it as heading for HOOK/QUOTE/CTA, body otherwise
            if role in (SectionRole.HOOK, SectionRole.QUOTE, SectionRole.CTA):
                heading = lines[0].strip("> ").strip()
                body_lines = []

        # Clean up body text and normalise multiple blank lines
        body_text = "\n".join(body_lines).strip()
        body_text = re.sub(r"\n{3,}", "\n\n", body_text)

        sections.append(
            Section(
                role=role,
                heading=heading,
                body=body_text,
            )
        )

    return sections

