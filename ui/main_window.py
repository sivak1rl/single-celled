"""
Main application window — toolbar, canvas, and info panel.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QIcon, QKeySequence
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QToolBar, QLabel, QButtonGroup, QPushButton,
    QSplitter, QSizePolicy, QStatusBar,
)

from simulation.cell_types import build_cell, CELL_TYPES
from simulation.organelles import Organelle
from ui.cell_canvas import CellCanvas
from ui.info_panel import InfoPanel


class CellTypeButton(QPushButton):
    _STYLE_ACTIVE = (
        "QPushButton {"
        "  background: #4a9eff; color: #ffffff; font-weight: bold;"
        "  border: none; border-radius: 4px; padding: 6px 14px;"
        "  font-size: 10pt;"
        "}"
    )
    _STYLE_INACTIVE = (
        "QPushButton {"
        "  background: #0e1a30; color: #8899bb; font-weight: normal;"
        "  border: 1px solid #1e2a44; border-radius: 4px; padding: 6px 14px;"
        "  font-size: 10pt;"
        "}"
        "QPushButton:hover {"
        "  background: #162440; color: #aabbdd;"
        "}"
    )

    def __init__(self, label: str, parent=None):
        super().__init__(label, parent)
        self.setCheckable(True)
        self._refresh()

    def setChecked(self, checked: bool):
        super().setChecked(checked)
        self._refresh()

    def _refresh(self):
        self.setStyleSheet(
            self._STYLE_ACTIVE if self.isChecked() else self._STYLE_INACTIVE
        )


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Single-Celled  —  Cell Biology Simulation")
        self.resize(1280, 820)
        self.setStyleSheet("QMainWindow { background: #080c18; }")

        self._current_cell_type: str = ""
        self._setup_ui()
        self._load_cell("Animal")

    def _setup_ui(self):
        # ── toolbar ────────────────────────────────────────────────────────
        tb = QToolBar("Cell Type")
        tb.setMovable(False)
        tb.setFloatable(False)
        tb.setStyleSheet(
            "QToolBar { background: #0a0f1e; border-bottom: 1px solid #1a2440; "
            "           padding: 6px 12px; spacing: 8px; }"
        )
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, tb)

        # Logo / title
        logo = QLabel("🔬 Single-Celled")
        logo.setStyleSheet(
            "color: #4a9eff; font-size: 13pt; font-weight: bold; padding-right: 20px;"
        )
        tb.addWidget(logo)

        sep = QWidget(); sep.setFixedWidth(8)
        tb.addWidget(sep)

        # Cell type buttons
        self._btn_group = QButtonGroup(self)
        self._cell_btns: dict[str, CellTypeButton] = {}

        icons = {"Animal": "🐾", "Plant": "🌿", "Fungal": "🍄", "Prokaryote": "🦠"}
        for cell_type in CELL_TYPES.keys():
            icon = icons.get(cell_type, "")
            btn = CellTypeButton(f"{icon}  {cell_type}")
            btn.clicked.connect(lambda _, ct=cell_type: self._load_cell(ct))
            self._btn_group.addButton(btn)
            self._cell_btns[cell_type] = btn
            tb.addWidget(btn)

        # Spacer to push right-side items
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        tb.addWidget(spacer)

        hint = QLabel("Click any organelle to explore")
        hint.setStyleSheet("color: #3d5070; font-size: 8pt; padding-right: 8px;")
        tb.addWidget(hint)

        # ── central layout ─────────────────────────────────────────────────
        central = QWidget()
        central.setStyleSheet("background: #080c18;")
        self.setCentralWidget(central)

        h_layout = QHBoxLayout(central)
        h_layout.setContentsMargins(0, 0, 0, 0)
        h_layout.setSpacing(0)

        # Canvas
        self._canvas = CellCanvas()
        self._canvas.organelle_clicked.connect(self._on_organelle_click)
        self._canvas.cell_clicked.connect(self._on_cell_click)

        # Info panel
        self._info = InfoPanel()
        self._info.rate_changed.connect(self._on_rate_change)
        self._info.toggle_changed.connect(self._on_toggle_change)

        # Splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setStyleSheet(
            "QSplitter::handle { background: #1a2440; width: 2px; }"
        )
        splitter.addWidget(self._canvas)
        splitter.addWidget(self._info)
        splitter.setSizes([860, 360])
        splitter.setCollapsible(0, False)
        splitter.setCollapsible(1, False)

        h_layout.addWidget(splitter)

        # ── status bar ─────────────────────────────────────────────────────
        sb = QStatusBar()
        sb.setStyleSheet(
            "QStatusBar { background: #0a0f1e; color: #3d5070; "
            "             border-top: 1px solid #1a2440; font-size: 8pt; }"
        )
        self.setStatusBar(sb)
        sb.showMessage(
            "Single-Celled  |  Hover to identify  |  Click to inspect  |  "
            "Adjust process rates in the side panel"
        )

    # ── slots ──────────────────────────────────────────────────────────────
    def _load_cell(self, cell_type: str):
        if cell_type == self._current_cell_type:
            return
        self._current_cell_type = cell_type

        for name, btn in self._cell_btns.items():
            btn.setChecked(name == cell_type)

        cell = build_cell(cell_type)
        self._canvas.set_cell(cell)
        self._info.show_cell_info(cell.name, cell.info, cell.processes)

    def _on_organelle_click(self, org: Organelle):
        cell = self._canvas._cell
        if cell:
            self._info.show_organelle(org, cell.processes)

    def _on_cell_click(self):
        cell = self._canvas._cell
        if cell:
            self._info.show_cell_info(cell.name, cell.info, cell.processes)

    def _on_rate_change(self, name: str, rate: float):
        cell = self._canvas._cell
        if cell:
            cell.proc_manager.set_rate(name, rate)

    def _on_toggle_change(self, name: str, enabled: bool):
        cell = self._canvas._cell
        if cell:
            cell.proc_manager.set_enabled(name, enabled)
