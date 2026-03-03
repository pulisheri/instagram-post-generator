# Instagram Carousel Maker (Desktop)

This is a small **desktop application** that helps you turn long-form writing into **magazine-style Instagram carousels** (1080x1350px).

You paste or import your text, the app parses it into sections (hook, context, ideas, quotes, summary/CTA), then auto-generates a sequence of slides with clean editorial layouts that you can tweak and export as images.

## Tech stack

- **Language**: Python 3.10+ (recommended: 3.11)
- **GUI**: PySide6 (Qt for Python)
- **Rendering**: Pillow (PIL) for slide image generation

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the app:

```bash
python main.py
```

This will open a desktop window with:

- A text editor area where you can paste your feature or essay.
- Buttons to generate a carousel from the text and export the slides as PNG images.
- A preview area to step through the generated slides.

## Design system (high level)

- **Canvas**: 1080x1350px portrait (Instagram-friendly).
- **Style**: Magazine/editorial typography with strong hierarchy.
- **Fonts**:
  - Display/headlines: serif-style display mapped to a system font (for example, `Georgia` or `Times New Roman`).
  - Body: clean sans-serif mapped to a system font (for example, `Arial`).
  - If a configured font can’t be loaded, the app falls back to Pillow’s default font.
- **Colors**:
  - Background: warm off-white.
  - Primary text: near-black for high contrast.
  - Accent: a bold red and a cool blue, used for blocks, underlines, and highlights.
  - Neutral gray for secondary text.

The concrete palette and templates are defined in the Python modules so you can adjust them over time.

## Core modules

- `carousel_maker/models.py`: Data models for sections, slides, templates, and basic enums.
- `carousel_maker/text_parser.py`: Heuristics to turn raw text into structured sections (hook, context, ideas, quotes, summary/CTA).
- `carousel_maker/templates.py`: Magazine-style layout templates and the design system (colors, text styles, and grids).
- `carousel_maker/layout_engine.py`: Logic for mapping sections to one or more slides and splitting long sections across slides.
- `carousel_maker/render_engine.py`: Uses Pillow to render each slide image from a slide description and template.
- `carousel_maker/ui_main.py`: PySide6 UI with text input, slide generation, preview, and export.
- `main.py`: Simple entry point that launches the desktop app.

## Usage workflow

1. Paste or open your long-form text into the editor.
2. Click **Generate Slides**.
   - The app will:
     - Infer a hook slide from the opening lines.
     - Create a context slide.
     - Turn remaining sections into idea, quote, summary, or CTA slides based on simple rules.
3. Browse the generated slides in the preview panel.
4. Click **Export Slides** to save numbered PNG files (one per slide) that are ready to upload to Instagram.

## Notes and limitations (first version)

- The text parsing and layout heuristics are designed for **fast, good-enough** magazine-style carousels, not pixel-perfect typesetting.
- Very long sections will be split across multiple slides using character-count and paragraph-based rules.
- You can later extend:
  - The templates (more layouts, more aggressive editorial flourishes).
  - The parsing rules (custom markers for quotes, CTAs, etc.).
  - Brand profiles (colors, fonts, logo placement).

