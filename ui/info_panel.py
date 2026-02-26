"""
Right-side info panel: organelle details + process controls.
"""
from typing import Optional, List

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QScrollArea, QSizePolicy, QSlider, QCheckBox, QGroupBox,
)
from PyQt6.QtGui import QFont, QColor, QPalette

from simulation.organelles import Organelle, OrgInfo
from simulation.processes import BiologicalProcess, ProcessInfo, ParticleType


_PARTICLE_CSS = {
    ParticleType.ATP:      "#ffdc1e",
    ParticleType.MRNA:     "#ff8c1e",
    ParticleType.PROTEIN:  "#3cdc78",
    ParticleType.VESICLE:  "#be78ff",
    ParticleType.GLUCOSE:  "#ff5aa0",
    ParticleType.OXYGEN:   "#8cd2ff",
    ParticleType.CO2:      "#a0b4c8",
    ParticleType.ELECTRON: "#b4dcff",
    ParticleType.GENERIC:  "#dcdcdc",
}


def _label(text: str, size: int = 10, bold: bool = False,
           color: str = "#dce1f0") -> QLabel:
    lbl = QLabel(text)
    lbl.setWordWrap(True)
    style = f"color: {color}; font-size: {size}pt;"
    if bold:
        style += " font-weight: bold;"
    lbl.setStyleSheet(style)
    return lbl


def _divider() -> QFrame:
    f = QFrame()
    f.setFrameShape(QFrame.Shape.HLine)
    f.setStyleSheet("color: #1e2a44;")
    return f


class InfoPanel(QWidget):
    """Sidebar showing selected organelle details and process controls."""

    rate_changed  = pyqtSignal(str, float)   # (process_name, new_rate)
    toggle_changed = pyqtSignal(str, bool)   # (process_name, enabled)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(320)
        self.setMaximumWidth(400)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background: #0c1120;")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Scroll area for all content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(
            "QScrollArea { border: none; background: #0c1120; }"
            "QScrollBar:vertical { background: #0c1120; width: 6px; }"
            "QScrollBar::handle:vertical { background: #1e2a44; border-radius: 3px; }"
        )

        self._content = QWidget()
        self._content.setStyleSheet("background: #0c1120;")
        self._layout = QVBoxLayout(self._content)
        self._layout.setContentsMargins(16, 16, 16, 16)
        self._layout.setSpacing(12)
        self._layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(self._content)
        root.addWidget(scroll)

        self._process_widgets: dict = {}  # name → (checkbox, slider, label)
        self._show_welcome()

    # ── public API ─────────────────────────────────────────────────────────
    def show_cell_info(self, cell_name: str, cell_info, processes: List[BiologicalProcess]):
        self._clear()

        # Cell type header
        self._layout.addWidget(_label("CELL TYPE", 8, color="#4a9eff"))
        self._layout.addWidget(_label(cell_name, 18, bold=True))
        self._layout.addWidget(_divider())

        if cell_info:
            self._layout.addWidget(_label(cell_info.description, 9))
            self._layout.addSpacing(4)
            row = QHBoxLayout()
            row.addWidget(_label("Examples:", 8, bold=True, color="#8899bb"))
            row.addWidget(_label(cell_info.examples, 8, color="#aabbcc"))
            row.setStretch(1, 1)
            w = QWidget(); w.setLayout(row)
            self._layout.addWidget(w)
            row2 = QHBoxLayout()
            row2.addWidget(_label("Size:", 8, bold=True, color="#8899bb"))
            row2.addWidget(_label(cell_info.size_range, 8, color="#aabbcc"))
            row2.setStretch(1, 1)
            w2 = QWidget(); w2.setLayout(row2)
            self._layout.addWidget(w2)

        self._layout.addSpacing(8)
        self._layout.addWidget(_divider())
        self._add_process_controls(processes)
        self._layout.addStretch()

    def show_organelle(self, org: Organelle, processes: List[BiologicalProcess]):
        self._clear()
        info = org.info

        # Name + also known as
        self._layout.addWidget(_label("ORGANELLE", 8, color="#4a9eff"))
        self._layout.addWidget(_label(info.name, 18, bold=True))
        if info.also_known_as:
            self._layout.addWidget(_label(f'\u201c{info.also_known_as}\u201d', 9, color="#8899bb"))
        self._layout.addWidget(_divider())

        # Function
        self._layout.addWidget(_label("FUNCTION", 8, bold=True, color="#4a9eff"))
        self._layout.addWidget(_label(info.function, 10))

        self._layout.addSpacing(6)

        # Description
        self._layout.addWidget(_label("DESCRIPTION", 8, bold=True, color="#4a9eff"))
        self._layout.addWidget(_label(info.description, 9))

        self._layout.addSpacing(6)

        # Found in
        found_str = ", ".join(info.found_in)
        row = QHBoxLayout()
        row.addWidget(_label("Found in:", 8, bold=True, color="#8899bb"))
        row.addWidget(_label(found_str, 8, color="#aabbcc"))
        row.setStretch(1, 1)
        w = QWidget(); w.setLayout(row)
        self._layout.addWidget(w)

        self._layout.addSpacing(6)

        # Fun fact
        if info.fun_fact:
            fact_box = QFrame()
            fact_box.setStyleSheet(
                "background: #0e1a30; border-left: 3px solid #4a9eff; "
                "border-radius: 2px; padding: 6px;"
            )
            fl = QVBoxLayout(fact_box)
            fl.setContentsMargins(10, 6, 6, 6)
            fl.addWidget(_label("DID YOU KNOW?", 7, bold=True, color="#4a9eff"))
            fl.addWidget(_label(info.fun_fact, 9))
            self._layout.addWidget(fact_box)

        self._layout.addSpacing(10)
        self._layout.addWidget(_divider())
        self._add_process_controls(processes)
        self._layout.addStretch()

    def update_process_states(self, processes: List[BiologicalProcess]):
        for proc in processes:
            w = self._process_widgets.get(proc.name)
            if w:
                chk, slider, rate_lbl = w
                chk.blockSignals(True)
                chk.setChecked(proc.enabled)
                chk.blockSignals(False)
                slider.blockSignals(True)
                slider.setValue(int(proc.rate * 10))
                slider.blockSignals(False)
                rate_lbl.setText(f"{proc.rate:.1f}×")

    # ── private ────────────────────────────────────────────────────────────
    def _clear(self):
        while self._layout.count():
            item = self._layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._process_widgets.clear()

    def _show_welcome(self):
        self._layout.addWidget(_label("SINGLE-CELLED", 13, bold=True, color="#4a9eff"))
        self._layout.addSpacing(4)
        self._layout.addWidget(_label(
            "Click any organelle in the simulation to learn about it.",
            9, color="#8899bb"
        ))
        self._layout.addSpacing(8)
        self._layout.addWidget(_divider())
        self._layout.addSpacing(8)
        tip_box = QFrame()
        tip_box.setStyleSheet(
            "background: #0e1a30; border: 1px solid #1e3060; border-radius: 4px;"
        )
        tl = QVBoxLayout(tip_box)
        tl.setContentsMargins(10, 8, 10, 8)
        tl.addWidget(_label("CONTROLS", 8, bold=True, color="#4a9eff"))
        for tip in [
            "Click organelle → details",
            "Click empty space → cell info",
            "Processes fire automatically",
            "Toggle/adjust rates below",
        ]:
            tl.addWidget(_label(f"• {tip}", 8, color="#7788aa"))
        self._layout.addWidget(tip_box)
        self._layout.addStretch()

    def _add_process_controls(self, processes: List[BiologicalProcess]):
        if not processes:
            return

        self._layout.addWidget(_label("ACTIVE PROCESSES", 8, bold=True, color="#4a9eff"))

        for proc in processes:
            box = QFrame()
            box.setStyleSheet(
                "background: #0e1a30; border: 1px solid #1a2840; "
                "border-radius: 4px; padding: 4px;"
            )
            bl = QVBoxLayout(box)
            bl.setContentsMargins(10, 8, 10, 8)
            bl.setSpacing(4)

            # Header row: checkbox + name
            header = QHBoxLayout()
            chk = QCheckBox(proc.name)
            chk.setChecked(proc.enabled)
            chk.setStyleSheet(
                "QCheckBox { color: #dce1f0; font-size: 9pt; font-weight: bold; }"
                "QCheckBox::indicator { width: 14px; height: 14px; }"
            )
            proc_name = proc.name  # capture for closure
            chk.toggled.connect(lambda checked, n=proc_name: self.toggle_changed.emit(n, checked))
            header.addWidget(chk)
            header.addStretch()
            bl.addLayout(header)

            # Particle legend
            pi = proc.info
            if pi.particle_legend:
                leg_row = QHBoxLayout()
                for ptype, plabel in pi.particle_legend[:3]:
                    dot = QLabel("●")
                    dot.setStyleSheet(f"color: {_PARTICLE_CSS.get(ptype, '#fff')}; font-size: 9pt;")
                    lbl = QLabel(plabel)
                    lbl.setStyleSheet("color: #7788aa; font-size: 7pt;")
                    leg_row.addWidget(dot)
                    leg_row.addWidget(lbl)
                    leg_row.addSpacing(6)
                leg_row.addStretch()
                w = QWidget(); w.setLayout(leg_row)
                bl.addWidget(w)

            # Rate slider
            rate_row = QHBoxLayout()
            rate_row.addWidget(_label("Rate:", 8, color="#7788aa"))
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(1, 50)
            slider.setValue(int(proc.rate * 10))
            slider.setFixedHeight(16)
            slider.setStyleSheet(
                "QSlider::groove:horizontal { height: 4px; background: #1e2a44; border-radius: 2px; }"
                "QSlider::handle:horizontal { background: #4a9eff; width: 12px; height: 12px; "
                "   margin: -4px 0; border-radius: 6px; }"
                "QSlider::sub-page:horizontal { background: #4a9eff; border-radius: 2px; }"
            )
            rate_lbl = _label(f"{proc.rate:.1f}×", 8, color="#4a9eff")
            rate_lbl.setFixedWidth(30)

            def on_rate(val, n=proc_name, lbl=rate_lbl):
                rate = val / 10.0
                lbl.setText(f"{rate:.1f}×")
                self.rate_changed.emit(n, rate)

            slider.valueChanged.connect(on_rate)
            rate_row.addWidget(slider)
            rate_row.addWidget(rate_lbl)
            bl.addLayout(rate_row)

            self._layout.addWidget(box)
            self._process_widgets[proc.name] = (chk, slider, rate_lbl)
