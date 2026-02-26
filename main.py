"""
Single-Celled — Interactive Cell Biology Simulation
Entry point.
"""
import sys

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QPalette, QColor, QFont
from PyQt6.QtCore import Qt

from ui.main_window import MainWindow


def _apply_dark_palette(app: QApplication):
    palette = QPalette()
    base_bg  = QColor(12, 16, 30)
    mid_bg   = QColor(18, 24, 40)
    light_bg = QColor(24, 32, 52)
    text     = QColor(210, 218, 235)
    dim_text = QColor(90, 110, 145)
    accent   = QColor(74, 158, 255)

    palette.setColor(QPalette.ColorRole.Window,          base_bg)
    palette.setColor(QPalette.ColorRole.WindowText,      text)
    palette.setColor(QPalette.ColorRole.Base,            mid_bg)
    palette.setColor(QPalette.ColorRole.AlternateBase,   light_bg)
    palette.setColor(QPalette.ColorRole.Text,            text)
    palette.setColor(QPalette.ColorRole.BrightText,      QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.Button,          light_bg)
    palette.setColor(QPalette.ColorRole.ButtonText,      text)
    palette.setColor(QPalette.ColorRole.PlaceholderText, dim_text)
    palette.setColor(QPalette.ColorRole.Highlight,       accent)
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.Link,            accent)
    palette.setColor(QPalette.ColorRole.Mid,             mid_bg)
    palette.setColor(QPalette.ColorRole.Dark,            base_bg)
    palette.setColor(QPalette.ColorRole.Shadow,          QColor(0, 0, 0))
    app.setPalette(palette)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Single-Celled")
    app.setApplicationDisplayName("Single-Celled")
    app.setStyle("Fusion")

    _apply_dark_palette(app)

    font = QFont("Segoe UI", 9)
    app.setFont(font)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
