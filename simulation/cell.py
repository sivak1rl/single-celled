"""
Cell base class and cell-type factory.
"""
import math
from typing import List, Optional
from dataclasses import dataclass

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QPainter, QColor, QRadialGradient, QLinearGradient,
    QPen, QBrush, QPainterPath
)

from simulation.organelles import Organelle
from simulation.particles import ParticleSystem
from simulation.processes import ProcessManager, BiologicalProcess


@dataclass
class CellTypeInfo:
    name: str
    description: str
    examples: str
    size_range: str


class Cell:
    """
    Holds organelles, processes, and knows how to draw itself.
    Positions/sizes are absolute screen coords (set by the canvas).
    """

    def __init__(
        self,
        name: str,
        organelles: List[Organelle],
        processes: List[BiologicalProcess],
        shape: str = "ellipse",       # "ellipse" | "rect" | "rod"
        has_wall: bool = False,
        wall_color: QColor = QColor(80, 160, 60),
        wall_thickness: float = 0.05,  # fraction of radius
        aspect: float = 1.0,           # w/h ratio for the cell body
        info: Optional[CellTypeInfo] = None,
    ):
        self.name          = name
        self.organelles    = organelles
        self.shape         = shape
        self.has_wall      = has_wall
        self.wall_color    = wall_color
        self.wall_thickness = wall_thickness
        self.aspect        = aspect
        self.info          = info

        self.center = QPointF(0, 0)   # set by canvas each frame
        self.radius = 200.0           # set by canvas each frame

        self.proc_manager = ProcessManager()
        self.proc_manager.set_processes(processes)

        self._pulse = 0.0

    # ── accessors ──────────────────────────────────────────────────────────
    @property
    def processes(self) -> List[BiologicalProcess]:
        return self.proc_manager.processes

    # ── update ─────────────────────────────────────────────────────────────
    def update(self, dt: float, psys: ParticleSystem):
        self._pulse += dt * 0.8
        for org in self.organelles:
            org.update(dt)
        self.proc_manager.update(dt, self, psys)

    # ── drawing ────────────────────────────────────────────────────────────
    def draw(self, painter: QPainter):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        cr = self.radius
        cc = self.center
        w  = cr * self.aspect
        h  = cr

        # 1. Cell wall (if present)
        if self.has_wall:
            self._draw_cell_wall(painter, cc, w, h)

        # 2. Cytoplasm (cell interior)
        self._draw_cytoplasm(painter, cc, w, h)

        # 3. Cell membrane
        self._draw_membrane(painter, cc, w, h)

        # 4. Organelles in z-order
        for org in sorted(self.organelles, key=lambda o: o.z):
            painter.save()
            painter.setClipPath(self._cell_clip(cc, w, h))
            org.draw(painter, cc, cr)
            painter.restore()

        painter.restore()

    def _cell_clip(self, cc: QPointF, w: float, h: float) -> QPainterPath:
        path = QPainterPath()
        if self.shape == "ellipse":
            path.addEllipse(cc, w, h)
        elif self.shape in ("rect", "rod"):
            inset = 4
            path.addRoundedRect(
                QRectF(cc.x()-w+inset, cc.y()-h+inset, w*2-inset*2, h*2-inset*2),
                h * 0.25, h * 0.25
            )
        else:
            path.addEllipse(cc, w, h)
        return path

    def _draw_cytoplasm(self, painter: QPainter, cc: QPointF, w: float, h: float):
        grad = QRadialGradient(QPointF(cc.x() - w*0.15, cc.y() - h*0.1), max(w, h) * 1.1)
        grad.setColorAt(0, QColor(18, 32, 58, 220))
        grad.setColorAt(0.7, QColor(10, 20, 40, 240))
        grad.setColorAt(1, QColor(5, 12, 28, 255))
        painter.setBrush(QBrush(grad))
        painter.setPen(Qt.PenStyle.NoPen)
        self._draw_cell_shape(painter, cc, w, h)

    def _draw_membrane(self, painter: QPainter, cc: QPointF, w: float, h: float):
        pulse = 0.5 + 0.5 * math.sin(self._pulse)
        alpha = int(180 + 50 * pulse)
        pen = QPen(QColor(74, 158, 255, alpha), 2)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        self._draw_cell_shape(painter, cc, w, h)

        # outer glow
        glow_color = QColor(74, 158, 255, int(30 + 20*pulse))
        pen2 = QPen(glow_color, 6)
        painter.setPen(pen2)
        self._draw_cell_shape(painter, cc, w + 2, h + 2)

    def _draw_cell_wall(self, painter: QPainter, cc: QPointF, w: float, h: float):
        thickness = self.radius * self.wall_thickness
        wall_w = w + thickness
        wall_h = h + thickness
        c = QColor(self.wall_color)
        c.setAlpha(200)
        painter.setBrush(QBrush(c))
        painter.setPen(Qt.PenStyle.NoPen)
        self._draw_cell_shape(painter, cc, wall_w, wall_h)

    def _draw_cell_shape(self, painter: QPainter, cc: QPointF, w: float, h: float):
        if self.shape == "ellipse":
            painter.drawEllipse(cc, w, h)
        elif self.shape in ("rect", "rod"):
            painter.drawRoundedRect(
                QRectF(cc.x()-w, cc.y()-h, w*2, h*2),
                h * 0.25, h * 0.25
            )

    # ── hit test ───────────────────────────────────────────────────────────
    def organelle_at(self, pt: QPointF) -> Optional[Organelle]:
        """Return the topmost organelle at screen point pt, or None."""
        hits = [o for o in self.organelles if o.hit_test(pt, self.center, self.radius)]
        if not hits:
            return None
        return max(hits, key=lambda o: o.z)
