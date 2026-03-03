from __future__ import annotations

import os
from typing import List

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap, QColor
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QHBoxLayout,
    QGroupBox,
    QFormLayout,
    QSlider,
    QComboBox,
    QSpinBox,
    QDoubleSpinBox,
    QColorDialog,
    QWidget,
    QSplitter,
)

from PIL.ImageQt import ImageQt

from . import text_parser, layout_engine, templates
from .models import SlideRenderSpec, DesignSettings
from .render_engine import render_carousel


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Instagram Carousel Maker")
        self.resize(1400, 900)

        self._images: List = []
        self._render_specs: List[SlideRenderSpec] = []
        self._design_settings: DesignSettings | None = None

        self._setup_ui()

    def _setup_ui(self) -> None:
        # Left side: text editor and controls
        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText(
            "Paste your feature or essay here.\n\n"
            "Use blank lines to separate sections.\n"
            "Optional markers:\n"
            "- Start a block with 'CTA:' to mark a call-to-action.\n"
            "- Start a line with '>' to mark a quote."
        )

        open_button = QPushButton("Open Text File…")
        open_button.clicked.connect(self.open_text_file)

        generate_button = QPushButton("Generate Slides")
        generate_button.clicked.connect(self.generate_slides)

        export_button = QPushButton("Export Slides…")
        export_button.clicked.connect(self.export_slides)

        left_buttons_layout = QHBoxLayout()
        left_buttons_layout.addWidget(open_button)
        left_buttons_layout.addWidget(generate_button)
        left_buttons_layout.addWidget(export_button)

        left_layout = QVBoxLayout()
        left_layout.addLayout(left_buttons_layout)
        left_layout.addWidget(self.text_edit)

        left_widget = QWidget()
        left_widget.setLayout(left_layout)

        # Right side: slide list and preview
        self.slide_list = QListWidget()
        self.slide_list.currentRowChanged.connect(self.show_slide_at_index)

        self.preview_label = QLabel()
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setMinimumSize(540, 675)

        right_layout = QVBoxLayout()
        right_layout.addWidget(QLabel("Slides"))
        right_layout.addWidget(self.slide_list)
        right_layout.addWidget(QLabel("Preview"))
        right_layout.addWidget(self.preview_label, stretch=1)

        # Design panel
        design_group = self._create_design_panel()
        right_layout.addWidget(design_group)

        right_widget = QWidget()
        right_widget.setLayout(right_layout)

        splitter = QSplitter()
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 3)

        container = QWidget()
        container_layout = QHBoxLayout()
        container_layout.addWidget(splitter)
        container.setLayout(container_layout)

        self.setCentralWidget(container)

    # --- Design panel helpers -------------------------------------------------

    def _create_design_panel(self) -> QGroupBox:
        group = QGroupBox("Design")

        form_layout = QFormLayout()

        # Background color controls
        self.bg_preview = QLabel()
        self.bg_preview.setFixedSize(60, 24)
        self.bg_preview.setFrameStyle(QLabel.Panel | QLabel.Sunken)

        self.bg_pick_button = QPushButton("Pick Color…")
        self.bg_pick_button.clicked.connect(self._pick_background_color)

        bg_layout = QHBoxLayout()
        bg_layout.addWidget(self.bg_preview)
        bg_layout.addWidget(self.bg_pick_button)

        form_layout.addRow("Background", bg_layout)

        self.hue_slider = QSlider(Qt.Horizontal)
        self.hue_slider.setRange(0, 359)
        self.hue_slider.valueChanged.connect(self._on_hsla_slider_changed)
        form_layout.addRow("Hue", self.hue_slider)

        self.sat_slider = QSlider(Qt.Horizontal)
        self.sat_slider.setRange(0, 255)
        self.sat_slider.valueChanged.connect(self._on_hsla_slider_changed)
        form_layout.addRow("Saturation", self.sat_slider)

        self.light_slider = QSlider(Qt.Horizontal)
        self.light_slider.setRange(0, 255)
        self.light_slider.valueChanged.connect(self._on_hsla_slider_changed)
        form_layout.addRow("Lightness", self.light_slider)

        self.alpha_slider = QSlider(Qt.Horizontal)
        self.alpha_slider.setRange(0, 255)
        self.alpha_slider.valueChanged.connect(self._on_hsla_slider_changed)
        form_layout.addRow("Alpha", self.alpha_slider)

        # Font controls
        self.title_font_combo = QComboBox()
        self.body_font_combo = QComboBox()
        common_fonts = [
            "System Default",
            "Georgia",
            "Times New Roman",
            "Arial",
            "Helvetica",
            "Roboto",
        ]
        for name in common_fonts:
            self.title_font_combo.addItem(name)
            self.body_font_combo.addItem(name)

        self.title_size_spin = QSpinBox()
        self.title_size_spin.setRange(40, 140)

        self.body_size_spin = QSpinBox()
        self.body_size_spin.setRange(20, 100)

        self.title_line_height_spin = QDoubleSpinBox()
        self.title_line_height_spin.setRange(0.8, 2.5)
        self.title_line_height_spin.setSingleStep(0.05)

        self.body_line_height_spin = QDoubleSpinBox()
        self.body_line_height_spin.setRange(0.8, 2.5)
        self.body_line_height_spin.setSingleStep(0.05)

        form_layout.addRow("Title font", self.title_font_combo)
        form_layout.addRow("Title size", self.title_size_spin)
        form_layout.addRow("Title line height", self.title_line_height_spin)
        form_layout.addRow("Body font", self.body_font_combo)
        form_layout.addRow("Body size", self.body_size_spin)
        form_layout.addRow("Body line height", self.body_line_height_spin)

        # Paragraph spacing and margins
        self.paragraph_spacing_spin = QDoubleSpinBox()
        self.paragraph_spacing_spin.setRange(0.0, 3.0)
        self.paragraph_spacing_spin.setSingleStep(0.1)

        self.margin_x_spin = QSpinBox()
        self.margin_x_spin.setRange(40, 200)

        self.margin_top_spin = QSpinBox()
        self.margin_top_spin.setRange(40, 300)

        form_layout.addRow("Paragraph spacing", self.paragraph_spacing_spin)
        form_layout.addRow("Horizontal margin", self.margin_x_spin)
        form_layout.addRow("Top margin", self.margin_top_spin)

        # Word limit baseline
        self.base_words_spin = QSpinBox()
        # Allow much denser slides when desired (e.g. 200+ words).
        self.base_words_spin.setRange(50, 260)
        form_layout.addRow("Max words / slide", self.base_words_spin)

        # Reset button
        reset_button = QPushButton("Reset to defaults")
        reset_button.clicked.connect(self._reset_design_defaults)
        form_layout.addRow(reset_button)

        group.setLayout(form_layout)

        # Initialize defaults to match existing look
        self._bg_color = QColor(253, 250, 245, 255)
        self._sync_sliders_from_color()
        self._update_bg_preview()

        self._reset_design_defaults()

        return group

    def _sync_sliders_from_color(self) -> None:
        h = self._bg_color.hslHue()
        s = self._bg_color.hslSaturation()
        l = self._bg_color.lightness()
        a = self._bg_color.alpha()

        # hslHue() can return -1 for achromatic colors; clamp to 0.
        if h < 0:
            h = 0

        self.hue_slider.blockSignals(True)
        self.sat_slider.blockSignals(True)
        self.light_slider.blockSignals(True)
        self.alpha_slider.blockSignals(True)

        self.hue_slider.setValue(h)
        self.sat_slider.setValue(s)
        self.light_slider.setValue(l)
        self.alpha_slider.setValue(a)

        self.hue_slider.blockSignals(False)
        self.sat_slider.blockSignals(False)
        self.light_slider.blockSignals(False)
        self.alpha_slider.blockSignals(False)

    def _on_hsla_slider_changed(self) -> None:
        h = self.hue_slider.value()
        s = self.sat_slider.value()
        l = self.light_slider.value()
        a = self.alpha_slider.value()

        self._bg_color.setHsl(h, s, l, a)
        self._update_bg_preview()
        self._on_design_changed()

    def _update_bg_preview(self) -> None:
        r = self._bg_color.red()
        g = self._bg_color.green()
        b = self._bg_color.blue()
        a = self._bg_color.alpha()
        # Alpha in stylesheet is 0-255 as well.
        self.bg_preview.setStyleSheet(
            f"background-color: rgba({r}, {g}, {b}, {a}); border: 1px solid #444;"
        )

    def _pick_background_color(self) -> None:
        color = QColorDialog.getColor(self._bg_color, self, "Pick Background Color")
        if not color.isValid():
            return
        self._bg_color = color
        self._sync_sliders_from_color()
        self._update_bg_preview()
        self._on_design_changed()

    def _reset_design_defaults(self) -> None:
        # Match previous hard-coded defaults as closely as possible.
        self._bg_color = QColor(253, 250, 245, 255)
        self._sync_sliders_from_color()
        self._update_bg_preview()

        # Fonts: Georgia for title, Arial for body.
        def _set_combo_to_text(combo: QComboBox, text: str) -> None:
            index = combo.findText(text)
            combo.setCurrentIndex(index if index >= 0 else 0)

        _set_combo_to_text(self.title_font_combo, "Georgia")
        _set_combo_to_text(self.body_font_combo, "Arial")

        self.title_size_spin.setValue(80)
        self.body_size_spin.setValue(40)
        self.title_line_height_spin.setValue(1.1)
        self.body_line_height_spin.setValue(1.3)

        self.paragraph_spacing_spin.setValue(0.4)
        self.margin_x_spin.setValue(96)
        self.margin_top_spin.setValue(120)

        # Baseline word limit approximating existing character limits.
        self.base_words_spin.setValue(60)

        # Make controls friendlier with clearer defaults.
        self.title_size_spin.setSingleStep(4)
        self.body_size_spin.setSingleStep(2)
        self.title_line_height_spin.setRange(0.9, 2.0)
        self.body_line_height_spin.setRange(1.0, 2.0)
        self.paragraph_spacing_spin.setRange(0.0, 2.0)

        # Connect design controls to live preview updates.
        self.title_font_combo.currentIndexChanged.connect(self._on_design_changed)
        self.body_font_combo.currentIndexChanged.connect(self._on_design_changed)
        self.title_size_spin.valueChanged.connect(self._on_design_changed)
        self.body_size_spin.valueChanged.connect(self._on_design_changed)
        self.title_line_height_spin.valueChanged.connect(self._on_design_changed)
        self.body_line_height_spin.valueChanged.connect(self._on_design_changed)
        self.paragraph_spacing_spin.valueChanged.connect(self._on_design_changed)
        self.margin_x_spin.valueChanged.connect(self._on_design_changed)
        self.margin_top_spin.valueChanged.connect(self._on_design_changed)
        self.base_words_spin.valueChanged.connect(self._on_design_changed)

    def _build_design_settings_from_ui(self) -> DesignSettings:
        r = self._bg_color.red()
        g = self._bg_color.green()
        b = self._bg_color.blue()
        a = self._bg_color.alpha()

        def _current_font(combo: QComboBox) -> str:
            text = combo.currentText()
            if text == "System Default" or not text:
                return "Arial"
            return text

        return DesignSettings(
            background_color=(r, g, b, a),
            title_font_family=_current_font(self.title_font_combo),
            body_font_family=_current_font(self.body_font_combo),
            title_font_size=self.title_size_spin.value(),
            body_font_size=self.body_size_spin.value(),
            title_line_height=float(self.title_line_height_spin.value()),
            body_line_height=float(self.body_line_height_spin.value()),
            paragraph_spacing=float(self.paragraph_spacing_spin.value()),
            margin_x=self.margin_x_spin.value(),
            margin_top=self.margin_top_spin.value(),
            base_max_words_per_slide=self.base_words_spin.value(),
        )

    def _on_design_changed(self) -> None:
        """
        React to design control changes by triggering a debounced re-render.

        Only runs when slides already exist, so nothing happens before the
        first Generate.
        """
        if not self._render_specs:
            return

        if not hasattr(self, "_design_change_timer"):
            self._design_change_timer = QTimer(self)
            self._design_change_timer.setSingleShot(True)
            self._design_change_timer.timeout.connect(
                lambda: self._rebuild_slides(keep_selection=True)
            )

        self._design_change_timer.start(120)

    def _rebuild_slides(self, *, keep_selection: bool) -> None:
        """Regenerate slides from the current text and design settings."""
        raw_text = self.text_edit.toPlainText()
        if not raw_text.strip():
            return

        previous_index = self.slide_list.currentRow() if keep_selection else 0

        sections = text_parser.parse_text_to_sections(raw_text)
        design = self._build_design_settings_from_ui()
        self._design_settings = design

        slide_contents = layout_engine.sections_to_slide_contents(
            sections,
            base_max_words_per_slide=design.base_max_words_per_slide,
        )

        theme = templates.build_theme_from_design(design)
        self._render_specs = []
        for content in slide_contents:
            template = templates.pick_template_for_role(
                content.role,
                theme=theme,
                design=design,
            )
            self._render_specs.append(
                SlideRenderSpec(
                    content=content,
                    template=template,
                    theme=theme,
                )
            )

        self._images = render_carousel(self._render_specs)

        self.slide_list.blockSignals(True)
        self.slide_list.clear()
        for idx, spec in enumerate(self._render_specs):
            title = spec.content.title or ""
            if title:
                label = f"Slide {idx + 1}: {title}"
            else:
                label = f"Slide {idx + 1}"
            self.slide_list.addItem(QListWidgetItem(label))
        self.slide_list.blockSignals(False)

        if self._images:
            index = min(max(previous_index, 0), len(self._images) - 1)
            self.slide_list.setCurrentRow(index)
            self.show_slide_at_index(index)

    # Actions

    def open_text_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open Text File",
            "",
            "Text files (*.txt *.md);;All files (*.*)",
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            self.text_edit.setPlainText(content)
        except OSError:
            # Silent failure is fine here for now
            return

    def generate_slides(self) -> None:
        self._rebuild_slides(keep_selection=False)

    def show_slide_at_index(self, index: int) -> None:
        if index < 0 or index >= len(self._images):
            self.preview_label.clear()
            return

        pil_img = self._images[index]
        qimage = ImageQt(pil_img)
        pixmap = QPixmap.fromImage(qimage)

        scaled = pixmap.scaled(
            self.preview_label.width(),
            self.preview_label.height(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        self.preview_label.setPixmap(scaled)

    def export_slides(self) -> None:
        if not self._images:
            return

        directory = QFileDialog.getExistingDirectory(
            self,
            "Select Output Folder",
            "",
        )
        if not directory:
            return

        for idx, img in enumerate(self._images):
            filename = f"carousel_{idx + 1:02d}.png"
            path = os.path.join(directory, filename)
            try:
                img.save(path, format="PNG")
            except OSError:
                # Skip files that can't be written
                continue


def run_app() -> None:
    import sys

    app = QApplication.instance() or QApplication(sys.argv)
    window = MainWindow()
    window.show()
    app.exec()

