"""
Organelle definitions — visual representations and metadata for all cell organelles.
Each class knows how to draw itself using QPainter given a cell center and radius.
"""
import math
import random
from dataclasses import dataclass
from typing import List, Tuple

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QPainter, QColor, QRadialGradient, QLinearGradient,
    QPainterPath, QPen, QBrush, QFont
)

# ── Colour palette ──────────────────────────────────────────────────────────
C_NUCLEUS       = QColor(120,  85, 245)
C_NUCLEUS_DARK  = QColor( 60,  35, 140)
C_NUCLEOLUS     = QColor( 80,  50, 180)
C_MITO          = QColor(255, 110,  50)
C_MITO_DARK     = QColor(180,  55,  15)
C_ER_ROUGH      = QColor(220, 175,  60)
C_ER_SMOOTH     = QColor(200, 210,  70)
C_GOLGI         = QColor( 60, 220, 190)
C_GOLGI_DARK    = QColor( 30, 150, 120)
C_LYSO          = QColor(230,  70, 110)
C_LYSO_DARK     = QColor(160,  30,  70)
C_CHLORO        = QColor( 60, 200,  90)
C_CHLORO_DARK   = QColor( 25, 120,  45)
C_VACUOLE       = QColor( 80, 160, 230, 100)
C_VACUOLE_BORDER= QColor(100, 180, 255, 160)
C_RIBOSOME      = QColor(240, 240,  70)
C_PEROXISOME    = QColor(200, 130, 230)
C_NUCLEOID      = QColor(130, 210, 255)
C_PLASMID       = QColor(255, 200, 100)
C_FLAGELLUM     = QColor(180, 220, 255)
C_CENTRIOLE     = QColor(200, 200, 255)
C_WALL_PLANT    = QColor( 80, 160,  60)
C_WALL_FUNGAL   = QColor(160, 120,  60)
C_MEMBRANE      = QColor( 74, 158, 255)
C_SELECTION     = QColor(255, 255, 255, 200)
C_HOVER         = QColor(255, 255, 255, 80)


@dataclass
class OrgInfo:
    name: str
    also_known_as: str
    function: str
    description: str
    found_in: List[str]
    fun_fact: str


# ── Base class ───────────────────────────────────────────────────────────────
class Organelle:
    """
    All positions are stored as (x, y) in normalised coords: [-1, 1] relative
    to the cell centre.  Sizes are (w, h) as fractions of cell_radius.
    """
    z: int = 0  # draw order; higher = on top

    def __init__(self, pos: Tuple[float, float], size: Tuple[float, float]):
        self.pos   = list(pos)
        self.size  = list(size)
        self.selected = False
        self.hover    = False
        # independent phase offsets so organelles don't all pulse in sync
        self.pulse_phase = random.uniform(0, math.pi * 2)
        self.drift_phase = random.uniform(0, math.pi * 2)
        self.drift_speed = random.uniform(0.4, 0.9)   # radians/s

    # ── animation ──────────────────────────────────────────────────────────
    def update(self, dt: float):
        self.pulse_phase += dt * 1.8
        self.drift_phase += dt * self.drift_speed

    def _drifted_pos(self) -> Tuple[float, float]:
        """Return pos with a tiny sinusoidal drift applied."""
        dx = math.sin(self.drift_phase)         * 0.012
        dy = math.cos(self.drift_phase * 1.27)  * 0.012
        return self.pos[0] + dx, self.pos[1] + dy

    # ── geometry helpers ───────────────────────────────────────────────────
    def screen_center(self, cc: QPointF, cr: float) -> QPointF:
        px, py = self._drifted_pos()
        return QPointF(cc.x() + px * cr, cc.y() + py * cr)

    def screen_size(self, cr: float) -> Tuple[float, float]:
        return self.size[0] * cr, self.size[1] * cr

    def screen_rect(self, cc: QPointF, cr: float) -> QRectF:
        c = self.screen_center(cc, cr)
        w, h = self.screen_size(cr)
        return QRectF(c.x() - w/2, c.y() - h/2, w, h)

    def hit_test(self, pt: QPointF, cc: QPointF, cr: float) -> bool:
        c = self.screen_center(cc, cr)
        w, h = self.screen_size(cr)
        if w < 1 or h < 1:
            return False
        dx = (pt.x() - c.x()) / (w/2 + 4)
        dy = (pt.y() - c.y()) / (h/2 + 4)
        return dx*dx + dy*dy <= 1.0

    # ── shared drawing helpers ─────────────────────────────────────────────
    def _glow(self, p: QPainter, c: QPointF, w: float, h: float,
              color: QColor, alpha: float = 0.25):
        pulse = 0.5 + 0.5 * math.sin(self.pulse_phase)
        a = int(alpha * 255 * (0.6 + 0.4 * pulse))
        gc = QColor(color)
        gc.setAlpha(a)
        r = max(w, h) * 0.75
        grad = QRadialGradient(c, r)
        grad.setColorAt(0, gc)
        grad.setColorAt(1, QColor(0, 0, 0, 0))
        p.setBrush(QBrush(grad))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(c, w * 0.85, h * 0.85)

    def _selection_ring(self, p: QPainter, c: QPointF, w: float, h: float):
        if self.selected:
            pen = QPen(C_SELECTION)
            pen.setWidth(2)
            pen.setStyle(Qt.PenStyle.DashLine)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(c, w/2 + 7, h/2 + 7)
        elif self.hover:
            pen = QPen(C_HOVER)
            pen.setWidth(2)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(c, w/2 + 5, h/2 + 5)

    @property
    def info(self) -> OrgInfo:
        raise NotImplementedError

    def draw(self, p: QPainter, cc: QPointF, cr: float):
        raise NotImplementedError


# ── Nucleus ───────────────────────────────────────────────────────────────────
class Nucleus(Organelle):
    z = 3

    def __init__(self, pos, size):
        super().__init__(pos, size)

    @property
    def info(self):
        return OrgInfo(
            name="Nucleus",
            also_known_as="The control centre",
            function="Stores DNA and directs cell activities.",
            description=(
                "The nucleus is membrane-bound and contains the cell's genetic "
                "material (DNA) wound around histone proteins into chromatin. "
                "The nucleolus inside produces ribosomal RNA."
            ),
            found_in=["Animal", "Plant", "Fungal"],
            fun_fact="A human cell's DNA, if uncoiled, would stretch ~2 metres!"
        )

    def draw(self, p: QPainter, cc: QPointF, cr: float):
        c = self.screen_center(cc, cr)
        w, h = self.screen_size(cr)

        self._glow(p, c, w, h, C_NUCLEUS, 0.35)

        # nuclear envelope
        grad = QRadialGradient(QPointF(c.x() - w*0.15, c.y() - h*0.15), max(w,h)*0.6)
        grad.setColorAt(0, C_NUCLEUS)
        grad.setColorAt(1, C_NUCLEUS_DARK)
        p.setBrush(QBrush(grad))
        pen = QPen(QColor(180, 140, 255, 200))
        pen.setWidth(2)
        pen.setStyle(Qt.PenStyle.DashLine)
        p.setPen(pen)
        p.drawEllipse(c, w/2, h/2)

        # nuclear pores
        pore_color = QColor(200, 180, 255, 180)
        p.setPen(QPen(pore_color, 2))
        p.setBrush(QBrush(QColor(60, 30, 120)))
        n_pores = 10
        for i in range(n_pores):
            angle = 2 * math.pi * i / n_pores
            px = c.x() + math.cos(angle) * w/2
            py = c.y() + math.sin(angle) * h/2
            p.drawEllipse(QPointF(px, py), 3, 3)

        # nucleolus
        nlx = c.x() + w * 0.08
        nly = c.y() + h * 0.08
        ng = QRadialGradient(QPointF(nlx, nly), w * 0.18)
        ng.setColorAt(0, QColor(100, 70, 200))
        ng.setColorAt(1, C_NUCLEOLUS)
        p.setBrush(QBrush(ng))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(nlx, nly), w * 0.2, h * 0.2)

        self._selection_ring(p, c, w, h)


# ── Mitochondrion ─────────────────────────────────────────────────────────────
class Mitochondrion(Organelle):
    z = 4

    def __init__(self, pos, size, rotation=0.0):
        super().__init__(pos, size)
        self.rotation = rotation

    @property
    def info(self):
        return OrgInfo(
            name="Mitochondrion",
            also_known_as="Powerhouse of the cell",
            function="Produces ATP via cellular respiration.",
            description=(
                "Mitochondria have a double membrane. The inner membrane is "
                "folded into cristae, greatly increasing surface area for ATP "
                "synthesis. They carry their own DNA and likely evolved from "
                "an ancient endosymbiotic bacterium."
            ),
            found_in=["Animal", "Plant", "Fungal"],
            fun_fact="Mitochondria are the only organelles (besides chloroplasts) "
                     "with their own separate DNA."
        )

    def draw(self, p: QPainter, cc: QPointF, cr: float):
        c = self.screen_center(cc, cr)
        w, h = self.screen_size(cr)

        self._glow(p, c, w, h, C_MITO, 0.3)

        p.save()
        p.translate(c)
        p.rotate(math.degrees(self.rotation))

        # outer membrane
        grad = QLinearGradient(-w/2, -h/2, w/2, h/2)
        grad.setColorAt(0, QColor(255, 150, 80))
        grad.setColorAt(1, C_MITO_DARK)
        p.setBrush(QBrush(grad))
        p.setPen(QPen(QColor(200, 80, 30), 1))
        p.drawEllipse(QPointF(0, 0), w/2, h/2)

        # cristae (inner membrane folds)
        pen = QPen(QColor(200, 100, 50, 160), 1)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        n = 4
        for i in range(1, n + 1):
            y = -h/2 + i * h / (n + 1)
            x_max = w/2 * math.sqrt(max(0, 1 - (y/(h/2))**2)) * 0.78
            path = QPainterPath()
            path.moveTo(-x_max, y)
            path.cubicTo(-x_max/2, y - h*0.07, x_max/2, y + h*0.07, x_max, y)
            p.drawPath(path)

        p.restore()

        self._selection_ring(p, c, w, h)


# ── Rough Endoplasmic Reticulum ───────────────────────────────────────────────
class RoughER(Organelle):
    z = 2

    def __init__(self, pos, size):
        super().__init__(pos, size)

    @property
    def info(self):
        return OrgInfo(
            name="Rough Endoplasmic Reticulum",
            also_known_as="Rough ER",
            function="Synthesises and folds membrane proteins.",
            description=(
                "The rough ER is studded with ribosomes (giving it a 'rough' "
                "appearance). Proteins destined for secretion or membrane "
                "insertion are synthesised here, then packaged into vesicles "
                "and transported to the Golgi apparatus."
            ),
            found_in=["Animal", "Plant", "Fungal"],
            fun_fact="The rough ER membrane is continuous with the outer nuclear envelope."
        )

    def draw(self, p: QPainter, cc: QPointF, cr: float):
        c = self.screen_center(cc, cr)
        w, h = self.screen_size(cr)

        # Draw as a series of parallel wavy membranes
        p.setBrush(Qt.BrushStyle.NoBrush)
        n_membranes = 4
        for i in range(n_membranes):
            t = i / (n_membranes - 1) if n_membranes > 1 else 0
            alpha = 180 + int(60 * t)
            pen = QPen(QColor(220, 175, 60, alpha), 2)
            p.setPen(pen)

            y_off = -h/2 + t * h
            x0 = c.x() - w/2
            x3 = c.x() + w/2

            path = QPainterPath()
            path.moveTo(x0, c.y() + y_off)
            path.cubicTo(
                x0 + w/4, c.y() + y_off - h*0.12,
                x3 - w/4, c.y() + y_off + h*0.12,
                x3, c.y() + y_off
            )
            p.drawPath(path)

            # ribosomes along the line
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(C_RIBOSOME))
            steps = 6
            for j in range(steps):
                tj = j / (steps - 1) if steps > 1 else 0
                # approximate point on bezier
                bx = (1-tj)**3*x0 + 3*(1-tj)**2*tj*(x0+w/4) + \
                     3*(1-tj)*tj**2*(x3-w/4) + tj**3*x3
                by = (1-tj)**3*(c.y()+y_off) + 3*(1-tj)**2*tj*(c.y()+y_off-h*0.12) + \
                     3*(1-tj)*tj**2*(c.y()+y_off+h*0.12) + tj**3*(c.y()+y_off)
                p.drawEllipse(QPointF(bx, by - 3), 2.5, 2.5)

        if self.selected or self.hover:
            rect = QRectF(c.x()-w/2-6, c.y()-h/2-6, w+12, h+12)
            pen = QPen(C_SELECTION if self.selected else C_HOVER)
            pen.setWidth(1)
            pen.setStyle(Qt.PenStyle.DashLine)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(rect, 8, 8)


# ── Smooth Endoplasmic Reticulum ──────────────────────────────────────────────
class SmoothER(Organelle):
    z = 2

    def __init__(self, pos, size):
        super().__init__(pos, size)

    @property
    def info(self):
        return OrgInfo(
            name="Smooth Endoplasmic Reticulum",
            also_known_as="Smooth ER",
            function="Lipid synthesis, detoxification, calcium storage.",
            description=(
                "Unlike the rough ER, the smooth ER has no ribosomes. "
                "It synthesises lipids and steroid hormones, detoxifies "
                "drugs and poisons (especially in liver cells), and stores "
                "calcium ions used in muscle contraction."
            ),
            found_in=["Animal", "Plant", "Fungal"],
            fun_fact="Liver cells are packed with smooth ER to process alcohol and medications."
        )

    def draw(self, p: QPainter, cc: QPointF, cr: float):
        c = self.screen_center(cc, cr)
        w, h = self.screen_size(cr)

        p.setBrush(Qt.BrushStyle.NoBrush)
        n_membranes = 3
        for i in range(n_membranes):
            t = i / (n_membranes - 1) if n_membranes > 1 else 0
            pen = QPen(QColor(200, 215, 70, 160 + int(60*t)), 2)
            p.setPen(pen)
            y_off = -h/2 + t * h
            x0, x3 = c.x() - w/2, c.x() + w/2
            path = QPainterPath()
            path.moveTo(x0, c.y() + y_off)
            path.cubicTo(
                x0 + w*0.3, c.y() + y_off + h*0.15,
                x3 - w*0.3, c.y() + y_off - h*0.15,
                x3, c.y() + y_off
            )
            p.drawPath(path)

        if self.selected or self.hover:
            rect = QRectF(c.x()-w/2-6, c.y()-h/2-6, w+12, h+12)
            pen = QPen(C_SELECTION if self.selected else C_HOVER)
            pen.setWidth(1)
            pen.setStyle(Qt.PenStyle.DashLine)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(rect, 8, 8)


# ── Golgi Apparatus ───────────────────────────────────────────────────────────
class GolgiApparatus(Organelle):
    z = 4

    def __init__(self, pos, size):
        super().__init__(pos, size)

    @property
    def info(self):
        return OrgInfo(
            name="Golgi Apparatus",
            also_known_as="Golgi body / Golgi complex",
            function="Modifies, sorts and packages proteins for secretion.",
            description=(
                "The Golgi is the cell's postal system — proteins from the "
                "rough ER arrive at the 'cis' face, get modified by enzymes "
                "(glycosylation, phosphorylation), and leave from the 'trans' "
                "face in vesicles destined for lysosomes, the membrane, or export."
            ),
            found_in=["Animal", "Plant", "Fungal"],
            fun_fact="Plant cells can have hundreds of separate Golgi stacks (dictyosomes)."
        )

    def draw(self, p: QPainter, cc: QPointF, cr: float):
        c = self.screen_center(cc, cr)
        w, h = self.screen_size(cr)

        self._glow(p, c, w, h, C_GOLGI, 0.25)

        n_stacks = 5
        stack_h = h / (n_stacks + 1)
        for i in range(n_stacks):
            t = i / (n_stacks - 1) if n_stacks > 1 else 0
            y_off = -h/2 + (i + 0.5) * h / n_stacks
            # stacks narrow towards cis and trans faces
            width_factor = 1.0 - 0.25 * abs(t - 0.5) * 2
            sw = w * width_factor
            sy = c.y() + y_off

            grad = QLinearGradient(c.x() - sw/2, sy, c.x() + sw/2, sy)
            grad.setColorAt(0, QColor(40, 200, 170))
            grad.setColorAt(0.5, QColor(80, 240, 210))
            grad.setColorAt(1, QColor(40, 200, 170))
            p.setBrush(QBrush(grad))
            pen = QPen(C_GOLGI_DARK, 1)
            p.setPen(pen)
            p.drawEllipse(QPointF(c.x(), sy), sw/2, stack_h * 0.45)

        self._selection_ring(p, c, w, h)


# ── Lysosome ──────────────────────────────────────────────────────────────────
class Lysosome(Organelle):
    z = 5

    def __init__(self, pos, size):
        super().__init__(pos, size)

    @property
    def info(self):
        return OrgInfo(
            name="Lysosome",
            also_known_as="Suicide bags",
            function="Digests waste, damaged organelles and pathogens.",
            description=(
                "Lysosomes contain ~50 different hydrolytic enzymes that work "
                "optimally at pH 4.5–5.0 — the interior is kept acidic by "
                "proton pumps.  They break down proteins, lipids, nucleic "
                "acids and carbohydrates, recycling building blocks."
            ),
            found_in=["Animal"],
            fun_fact="If a lysosome ruptures, its enzymes can digest the entire cell "
                     "(autolysis) — this is used in programmed cell death."
        )

    def draw(self, p: QPainter, cc: QPointF, cr: float):
        c = self.screen_center(cc, cr)
        w, h = self.screen_size(cr)

        self._glow(p, c, w, h, C_LYSO, 0.3)

        grad = QRadialGradient(QPointF(c.x() - w*0.15, c.y() - h*0.15), max(w,h)*0.5)
        grad.setColorAt(0, QColor(255, 100, 140))
        grad.setColorAt(1, C_LYSO_DARK)
        p.setBrush(QBrush(grad))
        p.setPen(QPen(QColor(200, 50, 90), 1))
        p.drawEllipse(c, w/2, h/2)

        # enzyme dots
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(QColor(255, 150, 170, 180)))
        for angle, dist in [(0, 0.25), (2.1, 0.28), (4.2, 0.22)]:
            ex = c.x() + math.cos(angle) * w * dist
            ey = c.y() + math.sin(angle) * h * dist
            p.drawEllipse(QPointF(ex, ey), w*0.1, h*0.1)

        self._selection_ring(p, c, w, h)


# ── Chloroplast ───────────────────────────────────────────────────────────────
class Chloroplast(Organelle):
    z = 4

    def __init__(self, pos, size, rotation=0.0):
        super().__init__(pos, size)
        self.rotation = rotation

    @property
    def info(self):
        return OrgInfo(
            name="Chloroplast",
            also_known_as="Solar panels of the cell",
            function="Converts light energy into glucose via photosynthesis.",
            description=(
                "Chloroplasts have a double membrane and an internal system of "
                "thylakoid membranes stacked into grana.  Chlorophyll in the "
                "thylakoids absorbs light (light reactions); the stroma houses "
                "enzymes for the Calvin cycle (dark reactions)."
            ),
            found_in=["Plant"],
            fun_fact="Like mitochondria, chloroplasts contain their own DNA — evidence "
                     "they descended from free-living cyanobacteria ~1.5 billion years ago."
        )

    def draw(self, p: QPainter, cc: QPointF, cr: float):
        c = self.screen_center(cc, cr)
        w, h = self.screen_size(cr)

        self._glow(p, c, w, h, C_CHLORO, 0.35)

        p.save()
        p.translate(c)
        p.rotate(math.degrees(self.rotation))

        # outer membrane
        grad = QLinearGradient(-w/2, -h/2, w/2, h/2)
        grad.setColorAt(0, QColor(80, 220, 100))
        grad.setColorAt(1, C_CHLORO_DARK)
        p.setBrush(QBrush(grad))
        p.setPen(QPen(QColor(30, 140, 55), 1))
        p.drawEllipse(QPointF(0, 0), w/2, h/2)

        # grana (thylakoid stacks) drawn as small dark green ellipses
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(QColor(20, 100, 40, 200)))
        positions = [(-w*0.22, 0), (0, -h*0.1), (w*0.2, h*0.05)]
        for gx, gy in positions:
            p.drawEllipse(QPointF(gx, gy), w*0.1, h*0.22)

        p.restore()
        self._selection_ring(p, c, w, h)


# ── Vacuole ───────────────────────────────────────────────────────────────────
class Vacuole(Organelle):
    z = 1

    def __init__(self, pos, size, central=False):
        super().__init__(pos, size)
        self.central = central  # large plant central vacuole?

    @property
    def info(self):
        if self.central:
            return OrgInfo(
                name="Central Vacuole",
                also_known_as="Turgor vacuole",
                function="Maintains turgor pressure, stores water and waste.",
                description=(
                    "Plant cells have one enormous central vacuole that can occupy "
                    "up to 90% of the cell volume.  Filled with cell sap (water, "
                    "sugars, ions, pigments), it pushes the cytoplasm against the "
                    "wall, keeping the plant rigid (turgid)."
                ),
                found_in=["Plant"],
                fun_fact="The flower and fruit colours from anthocyanins are stored in "
                         "the central vacuole."
            )
        return OrgInfo(
            name="Vacuole",
            also_known_as="Storage vesicle",
            function="Storage of water, nutrients, and waste products.",
            description=(
                "Animal and fungal cells have smaller vacuoles used for "
                "temporary storage, digestion (food vacuoles), or water expulsion "
                "(contractile vacuoles in protists)."
            ),
            found_in=["Animal", "Plant", "Fungal"],
            fun_fact="Amoebas use contractile vacuoles to pump out excess water — "
                     "they fill and empty roughly once every 5 minutes."
        )

    def draw(self, p: QPainter, cc: QPointF, cr: float):
        c = self.screen_center(cc, cr)
        w, h = self.screen_size(cr)

        grad = QRadialGradient(c, max(w, h)/2)
        if self.central:
            grad.setColorAt(0, QColor(100, 180, 255, 60))
            grad.setColorAt(1, QColor(60, 120, 200, 30))
        else:
            grad.setColorAt(0, QColor(80, 160, 230, 80))
            grad.setColorAt(1, QColor(50, 100, 180, 40))
        p.setBrush(QBrush(grad))
        pen = QPen(C_VACUOLE_BORDER)
        pen.setWidth(1)
        p.setPen(pen)
        p.drawEllipse(c, w/2, h/2)

        self._selection_ring(p, c, w, h)


# ── Ribosome ──────────────────────────────────────────────────────────────────
class Ribosome(Organelle):
    z = 5

    def __init__(self, pos):
        super().__init__(pos, (0.025, 0.025))

    @property
    def info(self):
        return OrgInfo(
            name="Ribosome",
            also_known_as="Protein factory",
            function="Translates mRNA into protein chains.",
            description=(
                "Ribosomes are the universal protein-building machines. "
                "Eukaryotic ribosomes (80S) have a large (60S) and small (40S) "
                "subunit made of rRNA and proteins.  Prokaryotes have smaller "
                "70S ribosomes — a target for many antibiotics."
            ),
            found_in=["Animal", "Plant", "Fungal", "Prokaryote"],
            fun_fact="A single human cell contains ~10 million ribosomes."
        )

    def draw(self, p: QPainter, cc: QPointF, cr: float):
        c = self.screen_center(cc, cr)
        r = max(3.0, self.size[0] * cr / 2)
        pulse = 0.5 + 0.5 * math.sin(self.pulse_phase)
        color = QColor(240, 240, 70, int(180 + 60 * pulse))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(color))
        p.drawEllipse(c, r, r)

    def hit_test(self, pt, cc, cr):
        c = self.screen_center(cc, cr)
        r = max(6.0, self.size[0] * cr / 2)
        dx = pt.x() - c.x()
        dy = pt.y() - c.y()
        return dx*dx + dy*dy <= r*r


# ── Centriole ─────────────────────────────────────────────────────────────────
class Centriole(Organelle):
    z = 5

    def __init__(self, pos, size):
        super().__init__(pos, size)

    @property
    def info(self):
        return OrgInfo(
            name="Centriole",
            also_known_as="Microtubule organising centre",
            function="Organises mitotic spindle fibres during cell division.",
            description=(
                "Centrioles are cylindrical structures of 9 triplets of "
                "microtubules, arranged at right angles in pairs (a centrosome). "
                "During mitosis they form the poles of the spindle, which pulls "
                "chromosomes apart."
            ),
            found_in=["Animal"],
            fun_fact="Plant cells lack centrioles yet still divide successfully — "
                     "they use other proteins to organise the spindle."
        )

    def draw(self, p: QPainter, cc: QPointF, cr: float):
        c = self.screen_center(cc, cr)
        w, h = self.screen_size(cr)

        self._glow(p, c, w, h, C_CENTRIOLE, 0.2)

        # two cylinders at slight angle
        for dx, dy, rx, ry in [(-w*0.18, 0, w*0.18, h*0.4),
                                 ( w*0.18, h*0.05, h*0.4, w*0.18)]:
            grad = QLinearGradient(c.x()+dx-rx, c.y()+dy, c.x()+dx+rx, c.y()+dy)
            grad.setColorAt(0, QColor(160, 160, 230))
            grad.setColorAt(0.5, QColor(210, 210, 255))
            grad.setColorAt(1, QColor(120, 120, 200))
            p.setBrush(QBrush(grad))
            p.setPen(QPen(QColor(100, 100, 200), 1))
            p.drawEllipse(QPointF(c.x()+dx, c.y()+dy), rx, ry)

        self._selection_ring(p, c, w, h)


# ── Peroxisome ────────────────────────────────────────────────────────────────
class Peroxisome(Organelle):
    z = 5

    def __init__(self, pos, size):
        super().__init__(pos, size)

    @property
    def info(self):
        return OrgInfo(
            name="Peroxisome",
            also_known_as="Microbody",
            function="Breaks down fatty acids and neutralises hydrogen peroxide.",
            description=(
                "Peroxisomes contain oxidase enzymes that generate H₂O₂ as a "
                "by-product, then catalase immediately breaks it down to water "
                "and oxygen.  They are essential for fatty acid beta-oxidation "
                "and detoxifying alcohol in liver cells."
            ),
            found_in=["Animal", "Plant", "Fungal"],
            fun_fact="Zellweger syndrome — a fatal disease — is caused by defective "
                     "peroxisome biogenesis."
        )

    def draw(self, p: QPainter, cc: QPointF, cr: float):
        c = self.screen_center(cc, cr)
        w, h = self.screen_size(cr)

        self._glow(p, c, w, h, C_PEROXISOME, 0.2)

        grad = QRadialGradient(c, max(w, h)/2)
        grad.setColorAt(0, QColor(220, 160, 255))
        grad.setColorAt(1, QColor(140, 80, 200))
        p.setBrush(QBrush(grad))
        p.setPen(QPen(QColor(160, 90, 220), 1))
        p.drawEllipse(c, w/2, h/2)

        # core crystal
        p.setBrush(QBrush(QColor(180, 100, 240, 200)))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(c, w*0.2, h*0.2)

        self._selection_ring(p, c, w, h)


# ── Nucleoid (prokaryote) ──────────────────────────────────────────────────────
class Nucleoid(Organelle):
    z = 2

    def __init__(self, pos, size):
        super().__init__(pos, size)

    @property
    def info(self):
        return OrgInfo(
            name="Nucleoid",
            also_known_as="Bacterial chromosome region",
            function="Stores and organises the bacterial chromosome.",
            description=(
                "Prokaryotes have no membrane-bound nucleus.  Instead, the "
                "circular chromosome (and associated proteins) condenses into "
                "an irregularly shaped region called the nucleoid. "
                "Supercoiling and nucleoid-associated proteins compact the DNA."
            ),
            found_in=["Prokaryote"],
            fun_fact="E. coli's 4.6 Mb chromosome is ~1000× longer than the cell itself "
                     "— it is compacted ~10,000-fold."
        )

    def draw(self, p: QPainter, cc: QPointF, cr: float):
        c = self.screen_center(cc, cr)
        w, h = self.screen_size(cr)

        pulse = 0.5 + 0.5 * math.sin(self.pulse_phase)

        # irregular blob via path
        path = QPainterPath()
        pts = 8
        for i in range(pts + 1):
            angle = 2 * math.pi * i / pts
            r_factor = 0.42 + 0.12 * math.sin(angle * 3 + self.drift_phase)
            px = c.x() + math.cos(angle) * w * r_factor
            py = c.y() + math.sin(angle) * h * r_factor
            if i == 0:
                path.moveTo(px, py)
            else:
                path.lineTo(px, py)
        path.closeSubpath()

        grad = QRadialGradient(c, max(w, h) * 0.45)
        grad.setColorAt(0, QColor(160, 230, 255, int(200 + 40*pulse)))
        grad.setColorAt(1, QColor(80, 140, 210, 120))
        p.setBrush(QBrush(grad))
        p.setPen(QPen(QColor(120, 200, 255, 160), 1))
        p.drawPath(path)

        # DNA coil lines
        pen = QPen(QColor(180, 240, 255, int(120 + 60*pulse)), 1)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        for i in range(3):
            offset_x = (i - 1) * w * 0.14
            coil = QPainterPath()
            coil.moveTo(c.x() + offset_x, c.y() - h*0.28)
            coil.cubicTo(
                c.x() + offset_x + w*0.1, c.y() - h*0.05,
                c.x() + offset_x - w*0.1, c.y() + h*0.05,
                c.x() + offset_x, c.y() + h*0.28
            )
            p.drawPath(coil)

        if self.selected or self.hover:
            pen = QPen(C_SELECTION if self.selected else C_HOVER, 1)
            pen.setStyle(Qt.PenStyle.DashLine)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(c, w/2 + 7, h/2 + 7)


# ── Plasmid (prokaryote) ──────────────────────────────────────────────────────
class Plasmid(Organelle):
    z = 3

    def __init__(self, pos, size):
        super().__init__(pos, size)

    @property
    def info(self):
        return OrgInfo(
            name="Plasmid",
            also_known_as="Extrachromosomal DNA",
            function="Carries accessory genes (e.g. antibiotic resistance).",
            description=(
                "Plasmids are small, circular DNA molecules separate from the "
                "main chromosome. They replicate independently and can be "
                "transferred between bacteria via conjugation — a key mechanism "
                "for spreading antibiotic resistance."
            ),
            found_in=["Prokaryote"],
            fun_fact="Scientists use plasmids as vectors to insert foreign genes "
                     "into bacteria — the basis of most recombinant DNA technology."
        )

    def draw(self, p: QPainter, cc: QPointF, cr: float):
        c = self.screen_center(cc, cr)
        w, h = self.screen_size(cr)
        r = min(w, h) / 2

        pulse = 0.5 + 0.5 * math.sin(self.pulse_phase)
        color = QColor(255, 200, 100, int(160 + 60*pulse))
        pen = QPen(color, 2)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(c, r, r)

        self._selection_ring(p, c, w, h)


# ── Flagellum (prokaryote) ─────────────────────────────────────────────────────
class Flagellum(Organelle):
    z = 1

    def __init__(self, pos, size):
        super().__init__(pos, size)
        self.wave_phase = random.uniform(0, math.pi * 2)

    def update(self, dt):
        super().update(dt)
        self.wave_phase += dt * 4.0

    @property
    def info(self):
        return OrgInfo(
            name="Flagellum",
            also_known_as="Bacterial propeller",
            function="Propels the bacterium through liquid.",
            description=(
                "The bacterial flagellum is a hollow protein filament driven "
                "by a molecular motor embedded in the cell membrane. "
                "It rotates at up to 100,000 rpm, propelling the cell at speeds "
                "of ~30 µm/s.  Direction can be controlled by switching rotation."
            ),
            found_in=["Prokaryote"],
            fun_fact="The bacterial flagellar motor generates ~4,600 pN·nm of torque — "
                     "extraordinarily powerful relative to its size."
        )

    def draw(self, p: QPainter, cc: QPointF, cr: float):
        c = self.screen_center(cc, cr)
        w, h = self.screen_size(cr)

        path = QPainterPath()
        n_pts = 30
        path.moveTo(c.x(), c.y())
        for i in range(1, n_pts + 1):
            t = i / n_pts
            x = c.x() + t * w
            wave = math.sin(t * math.pi * 3 + self.wave_phase) * h * (1 - t * 0.3)
            y = c.y() + wave
            path.lineTo(x, y)

        pen = QPen(QColor(180, 220, 255, 200), 2)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)

    def hit_test(self, pt, cc, cr):
        c = self.screen_center(cc, cr)
        w, h = self.screen_size(cr)
        return QRectF(c.x(), c.y() - h, w, h*2).contains(pt)
