from __future__ import annotations

import os
from typing import List

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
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
    QWidget,
    QSplitter,
)

from PIL.ImageQt import ImageQt

from . import text_parser, layout_engine, templates
from .models import SlideRenderSpec
from .render_engine import render_carousel


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Instagram Carousel Maker")
        self.resize(1400, 900)

        self._images: List = []
        self._render_specs: List[SlideRenderSpec] = []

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
        raw_text = self.text_edit.toPlainText()
        sections = text_parser.parse_text_to_sections(raw_text)
        slide_contents = layout_engine.sections_to_slide_contents(sections)

        theme = templates.default_brand_theme()
        self._render_specs = []
        for content in slide_contents:
            template = templates.pick_template_for_role(content.role, theme=theme)
            self._render_specs.append(
                SlideRenderSpec(
                    content=content,
                    template=template,
                    theme=theme,
                )
            )

        self._images = render_carousel(self._render_specs)

        self.slide_list.clear()
        for idx, spec in enumerate(self._render_specs):
            label = f"{idx + 1}: {spec.content.role.name.title()}"
            self.slide_list.addItem(QListWidgetItem(label))

        if self._images:
            self.slide_list.setCurrentRow(0)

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

