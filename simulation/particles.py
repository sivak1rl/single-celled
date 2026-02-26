"""
Particle system — animated molecules that visualise biological processes.
Particles travel along bezier paths between organelles.
"""
import math
import random
from enum import Enum, auto
from typing import List, Optional

from PyQt6.QtCore import QPointF
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPainter, QColor, QRadialGradient, QPen, QBrush


class ParticleType(Enum):
    ATP      = auto()   # yellow-gold
    MRNA     = auto()   # orange
    PROTEIN  = auto()   # green
    VESICLE  = auto()   # purple
    GLUCOSE  = auto()   # pink
    OXYGEN   = auto()   # light blue
    CO2      = auto()   # grey-blue
    ELECTRON = auto()   # white-blue
    GENERIC  = auto()   # white


_COLORS = {
    ParticleType.ATP:      QColor(255, 220,  30),
    ParticleType.MRNA:     QColor(255, 140,  30),
    ParticleType.PROTEIN:  QColor( 60, 220, 120),
    ParticleType.VESICLE:  QColor(190, 120, 255),
    ParticleType.GLUCOSE:  QColor(255,  90, 160),
    ParticleType.OXYGEN:   QColor(140, 210, 255),
    ParticleType.CO2:      QColor(160, 180, 200),
    ParticleType.ELECTRON: QColor(180, 220, 255),
    ParticleType.GENERIC:  QColor(220, 220, 220),
}

_LABELS = {
    ParticleType.ATP:      "ATP",
    ParticleType.MRNA:     "mRNA",
    ParticleType.PROTEIN:  "Protein",
    ParticleType.VESICLE:  "Vesicle",
    ParticleType.GLUCOSE:  "Glucose",
    ParticleType.OXYGEN:   "O₂",
    ParticleType.CO2:      "CO₂",
    ParticleType.ELECTRON: "e⁻",
    ParticleType.GENERIC:  "·",
}


def _cubic_bezier(p0: QPointF, p1: QPointF, p2: QPointF, p3: QPointF, t: float) -> QPointF:
    u = 1.0 - t
    x = u**3*p0.x() + 3*u**2*t*p1.x() + 3*u*t**2*p2.x() + t**3*p3.x()
    y = u**3*p0.y() + 3*u**2*t*p1.y() + 3*u*t**2*p2.y() + t**3*p3.y()
    return QPointF(x, y)


class Particle:
    """A single animated molecule moving from src → dst along a bezier path."""

    def __init__(
        self,
        ptype: ParticleType,
        src: QPointF,
        dst: QPointF,
        speed: float = 0.4,
        free: bool = False,        # free-floating — no destination, just drifts
        radius: float = 5.0,
        label: bool = False,
    ):
        self.ptype  = ptype
        self.src    = QPointF(src)
        self.dst    = QPointF(dst)
        self.speed  = speed
        self.free   = free
        self.radius = radius
        self.show_label = label
        self.progress = 0.0        # 0 → 1
        self.alive  = True
        self.age    = 0.0          # seconds alive (for free particles)
        self.lifetime = random.uniform(1.5, 3.0)  # for free particles

        # bezier control points (perpendicular offset for a curved path)
        if not free:
            mid = QPointF((src.x()+dst.x())/2, (src.y()+dst.y())/2)
            perp_x = -(dst.y()-src.y()) * random.uniform(0.2, 0.5)
            perp_y =  (dst.x()-src.x()) * random.uniform(0.2, 0.5)
            self.cp1 = QPointF(src.x() + (dst.x()-src.x())*0.25 + perp_x,
                               src.y() + (dst.y()-src.y())*0.25 + perp_y)
            self.cp2 = QPointF(src.x() + (dst.x()-src.x())*0.75 - perp_x,
                               src.y() + (dst.y()-src.y())*0.75 - perp_y)
        else:
            # drift in a random direction
            angle = random.uniform(0, 2*math.pi)
            dist  = random.uniform(40, 90)
            self.dst = QPointF(src.x() + math.cos(angle)*dist,
                               src.y() + math.sin(angle)*dist)
            self.cp1 = QPointF(src.x() + math.cos(angle+0.5)*dist*0.4,
                               src.y() + math.sin(angle+0.5)*dist*0.4)
            self.cp2 = QPointF(src.x() + math.cos(angle-0.3)*dist*0.7,
                               src.y() + math.sin(angle-0.3)*dist*0.7)

        self.pos = QPointF(src)

    def update(self, dt: float) -> bool:
        """Advance animation. Returns True when the particle has arrived."""
        self.age += dt
        if self.free and self.age >= self.lifetime:
            self.alive = False
            return True

        self.progress = min(1.0, self.progress + self.speed * dt)
        self.pos = _cubic_bezier(self.src, self.cp1, self.cp2, self.dst, self.progress)

        if self.progress >= 1.0:
            if not self.free:
                self.alive = False
            return True
        return False

    def draw(self, painter: QPainter):
        if not self.alive:
            return
        color = QColor(_COLORS[self.ptype])

        # fade in/out
        if self.free:
            t_fade = self.age / self.lifetime
            alpha = int(255 * (1.0 - abs(t_fade * 2 - 1.0)))  # peaks at midlife
        else:
            edge = 0.12
            if self.progress < edge:
                alpha = int(255 * self.progress / edge)
            elif self.progress > 1.0 - edge:
                alpha = int(255 * (1.0 - self.progress) / edge)
            else:
                alpha = 255
        color.setAlpha(min(255, alpha))

        # glow
        glow = QColor(color)
        glow.setAlpha(max(0, alpha // 3))
        grad = QRadialGradient(self.pos, self.radius * 2.5)
        grad.setColorAt(0, glow)
        grad.setColorAt(1, QColor(0, 0, 0, 0))
        painter.setBrush(QBrush(grad))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(self.pos, self.radius * 2.5, self.radius * 2.5)

        # core
        painter.setBrush(QBrush(color))
        painter.drawEllipse(self.pos, self.radius, self.radius)

        # optional label
        if self.show_label and alpha > 100:
            label_color = QColor(color)
            label_color.setAlpha(alpha)
            painter.setPen(QPen(label_color))
            painter.setFont(_small_font())
            painter.drawText(
                int(self.pos.x() + self.radius + 2),
                int(self.pos.y() + self.radius / 2),
                _LABELS[self.ptype]
            )


_FONT: Optional[object] = None

def _small_font():
    from PyQt6.QtGui import QFont
    global _FONT
    if _FONT is None:
        _FONT = QFont("Arial", 7)
    return _FONT


class ParticleSystem:
    """Manages all active particles in the simulation."""

    def __init__(self):
        self.particles: List[Particle] = []

    def emit(
        self,
        ptype: ParticleType,
        src: QPointF,
        dst: Optional[QPointF] = None,
        speed: float = 0.35,
        free: bool = False,
        radius: float = 5.0,
        label: bool = False,
    ) -> Particle:
        if dst is None:
            free = True
            dst = QPointF(src)
        p = Particle(ptype, src, dst, speed=speed, free=free, radius=radius, label=label)
        self.particles.append(p)
        return p

    def update(self, dt: float):
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.alive]

    def draw(self, painter: QPainter):
        for p in self.particles:
            p.draw(painter)

    def clear(self):
        self.particles.clear()

    def count(self) -> int:
        return len(self.particles)
