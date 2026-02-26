"""
CellCanvas — the animated simulation viewport.
Drives the QTimer loop, renders the cell, and handles mouse interaction.
"""
import math
from typing import Optional

from PyQt6.QtCore import Qt, QTimer, QPointF, pyqtSignal, QElapsedTimer
from PyQt6.QtGui import (
    QPainter, QColor, QRadialGradient, QLinearGradient,
    QPen, QBrush, QFont, QPainterPath
)
from PyQt6.QtWidgets import QWidget, QSizePolicy

from simulation.cell import Cell
from simulation.particles import ParticleSystem
from simulation.organelles import Organelle


_BG_TOP    = QColor( 4,  8, 18)
_BG_BOTTOM = QColor( 8, 14, 28)
_FPS       = 60
_MAX_PARTICLES = 120   # cap to avoid slowdown


class CellCanvas(QWidget):
    """Custom widget that owns the animation loop and renders everything."""

    organelle_clicked = pyqtSignal(object)   # Organelle | None
    cell_clicked      = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(500, 450)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self._cell:   Optional[Cell] = None
        self._psys:   ParticleSystem = ParticleSystem()
        self._hovered: Optional[Organelle] = None
        self._selected: Optional[Organelle] = None

        # floating labels (name shown briefly when hovering)
        self._hover_pos: Optional[QPointF] = None
        self._hover_name: str = ""

        # animation timer
        self._clock = QElapsedTimer()
        self._clock.start()
        self._last_ms: int = 0

        self._timer = QTimer(self)
        self._timer.setInterval(1000 // _FPS)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

        self._font_sm  = QFont("Segoe UI", 8)
        self._font_med = QFont("Segoe UI", 10)
        self._font_big = QFont("Segoe UI", 12, QFont.Weight.Bold)
        self._font_tag = QFont("Segoe UI", 7)

    # ── public API ─────────────────────────────────────────────────────────
    def set_cell(self, cell: Cell):
        self._psys.clear()
        self._selected = None
        self._hovered  = None
        self._cell     = cell
        self._update_cell_geometry()

    def select_organelle(self, org: Optional[Organelle]):
        if self._selected:
            self._selected.selected = False
        self._selected = org
        if org:
            org.selected = True

    # ── geometry ───────────────────────────────────────────────────────────
    def _update_cell_geometry(self):
        if not self._cell:
            return
        w, h = self.width(), self.height()
        margin = 0.10
        available = min(w, h) * (1.0 - 2*margin)
        cell_radius = available * 0.5 / max(self._cell.aspect, 1.0)
        # for very wide aspect ratios (bacteria), limit by width
        if self._cell.aspect > 1.2:
            cell_radius = min(cell_radius, w * (1-2*margin) * 0.5 / self._cell.aspect)
        self._cell.radius = cell_radius
        self._cell.center = QPointF(w / 2, h / 2)

    # ── animation loop ─────────────────────────────────────────────────────
    def _tick(self):
        now  = self._clock.elapsed()
        dt   = min((now - self._last_ms) / 1000.0, 0.05)   # cap at 50 ms
        self._last_ms = now

        if self._cell:
            # throttle particle production to keep things smooth
            if self._psys.count() < _MAX_PARTICLES:
                self._cell.update(dt, self._psys)
            else:
                # still update organelle animations, just skip process spawning
                for org in self._cell.organelles:
                    org.update(dt)
            self._psys.update(dt)

        self.update()   # trigger paintEvent

    # ── painting ───────────────────────────────────────────────────────────
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)

        self._draw_background(p)

        if self._cell:
            self._update_cell_geometry()
            self._cell.draw(p)
            self._psys.draw(p)
            self._draw_particle_counter(p)
            self._draw_hover_label(p)
            self._draw_cell_name_badge(p)
        else:
            self._draw_placeholder(p)

        p.end()

    def _draw_background(self, p: QPainter):
        grad = QLinearGradient(0, 0, 0, self.height())
        grad.setColorAt(0, _BG_TOP)
        grad.setColorAt(1, _BG_BOTTOM)
        p.fillRect(self.rect(), QBrush(grad))

        # subtle grid (microscope reticle feel)
        p.setPen(QPen(QColor(255, 255, 255, 8), 1))
        step = 40
        for x in range(0, self.width(), step):
            p.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), step):
            p.drawLine(0, y, self.width(), y)

        # centre crosshair
        cx, cy = self.width()//2, self.height()//2
        p.setPen(QPen(QColor(255, 255, 255, 18), 1))
        p.drawLine(cx - 12, cy, cx + 12, cy)
        p.drawLine(cx, cy - 12, cx, cy + 12)

    def _draw_placeholder(self, p: QPainter):
        p.setFont(self._font_big)
        p.setPen(QPen(QColor(74, 158, 255, 100)))
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Select a cell type to begin")

    def _draw_hover_label(self, p: QPainter):
        if not self._hover_pos or not self._hover_name:
            return
        p.setFont(self._font_sm)
        fm = p.fontMetrics()
        text = self._hover_name
        tw = fm.horizontalAdvance(text)
        th = fm.height()
        pad = 6
        rx = self._hover_pos.x() + 14
        ry = self._hover_pos.y() - th - pad

        # keep on screen
        if rx + tw + pad*2 > self.width():
            rx = self._hover_pos.x() - tw - pad*2 - 14
        if ry < 0:
            ry = self._hover_pos.y() + 14

        bg = QColor(10, 20, 40, 210)
        p.setBrush(QBrush(bg))
        p.setPen(QPen(QColor(74, 158, 255, 180), 1))
        p.drawRoundedRect(int(rx - pad), int(ry - pad), tw + pad*2, th + pad*2, 4, 4)
        p.setPen(QPen(QColor(220, 225, 240)))
        p.drawText(int(rx), int(ry + th - 2), text)

    def _draw_particle_counter(self, p: QPainter):
        count = self._psys.count()
        if count == 0:
            return
        p.setFont(self._font_tag)
        p.setPen(QPen(QColor(74, 158, 255, 80)))
        p.drawText(8, self.height() - 6, f"{count} particles")

    def _draw_cell_name_badge(self, p: QPainter):
        if not self._cell:
            return
        p.setFont(self._font_tag)
        text = self._cell.name
        fm = p.fontMetrics()
        tw = fm.horizontalAdvance(text)
        p.setBrush(QBrush(QColor(8, 16, 32, 180)))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(6, 6, tw + 12, fm.height() + 8, 4, 4)
        p.setPen(QPen(QColor(74, 158, 255, 140)))
        p.drawText(12, fm.ascent() + 8, text)

    # ── mouse events ───────────────────────────────────────────────────────
    def mouseMoveEvent(self, event):
        if not self._cell:
            return
        pt = QPointF(event.position())
        org = self._cell.organelle_at(pt)

        if self._hovered and self._hovered is not org:
            self._hovered.hover = False

        if org:
            org.hover = True
            self._hover_pos  = pt
            self._hover_name = org.info.name
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        else:
            self._hover_pos  = None
            self._hover_name = ""
            self.setCursor(Qt.CursorShape.ArrowCursor)

        self._hovered = org

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton or not self._cell:
            return
        pt = QPointF(event.position())
        org = self._cell.organelle_at(pt)
        self.select_organelle(org)
        if org:
            self.organelle_clicked.emit(org)
        else:
            self.cell_clicked.emit()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_cell_geometry()
