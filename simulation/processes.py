"""
Biological process definitions.
Each process watches a timer and emits particles into the ParticleSystem when fired.
"""
import math
import random
from dataclasses import dataclass
from typing import List, Optional, Tuple, Callable, TYPE_CHECKING

from PyQt6.QtCore import QPointF

from simulation.particles import ParticleSystem, ParticleType

if TYPE_CHECKING:
    from simulation.cell import Cell


@dataclass
class ProcessInfo:
    name: str
    description: str
    particle_legend: List[tuple]   # [(ParticleType, label_str), ...]


class BiologicalProcess:
    """Base class for all simulated biological processes."""

    def __init__(self, name: str, rate: float = 1.0, enabled: bool = True):
        self.name    = name
        self.rate    = rate       # fires per second
        self.enabled = enabled
        self._timer  = 0.0       # accumulated time
        self._clock  = 0.0       # total elapsed time (for pending queue)
        # (fire_at, fn) deferred emissions
        self._pending: List[Tuple[float, Callable]] = []

    @property
    def info(self) -> ProcessInfo:
        raise NotImplementedError

    def update(self, dt: float, cell: "Cell", psys: ParticleSystem):
        self._clock += dt

        # fire any pending deferred steps
        remaining = []
        for fire_at, fn in self._pending:
            if self._clock >= fire_at:
                if self.enabled:
                    fn(cell, psys)
            else:
                remaining.append((fire_at, fn))
        self._pending = remaining

        if not self.enabled:
            return
        self._timer += dt
        interval = 1.0 / max(0.01, self.rate)
        while self._timer >= interval:
            self._timer -= interval
            self._fire(cell, psys)

    def _schedule(self, delay: float, fn: Callable):
        """Queue a deferred emission for `delay` seconds from now."""
        self._pending.append((self._clock + delay, fn))

    def _fire(self, cell: "Cell", psys: ParticleSystem):
        raise NotImplementedError

    # ── helpers ────────────────────────────────────────────────────────────
    @staticmethod
    def _find(cell: "Cell", org_type) -> Optional[object]:
        """Return first organelle of given type, or None."""
        matches = [o for o in cell.organelles if isinstance(o, org_type)]
        return random.choice(matches) if matches else None

    @staticmethod
    def _screen_center(organelle, cell) -> QPointF:
        return organelle.screen_center(cell.center, cell.radius)


# ── ATP Production (Cellular Respiration) ─────────────────────────────────────
class ATPProduction(BiologicalProcess):

    def __init__(self):
        super().__init__("Cellular Respiration", rate=2.5)

    @property
    def info(self):
        return ProcessInfo(
            name="Cellular Respiration",
            description=(
                "Glucose is broken down in the mitochondria to produce ATP "
                "(adenosine triphosphate) — the cell's universal energy currency. "
                "C₆H₁₂O₆ + 6O₂ → 6CO₂ + 6H₂O + ~36 ATP"
            ),
            particle_legend=[
                (ParticleType.ATP,  "ATP (energy)"),
                (ParticleType.CO2,  "CO₂ (waste)"),
            ]
        )

    def _fire(self, cell, psys):
        from simulation.organelles import Mitochondrion
        mito = self._find(cell, Mitochondrion)
        if mito is None:
            return
        src = self._screen_center(mito, cell)
        # burst of 2–3 ATP particles radiating outward
        for _ in range(random.randint(2, 3)):
            psys.emit(ParticleType.ATP, src, free=True, speed=0.5,
                      radius=4.5, label=True)
        # occasional CO₂
        if random.random() < 0.4:
            psys.emit(ParticleType.CO2, src, free=True, speed=0.3,
                      radius=3.5, label=False)


# ── Protein Synthesis ─────────────────────────────────────────────────────────
class ProteinSynthesis(BiologicalProcess):
    """
    Multi-step: Nucleus → (mRNA) → RoughER → (protein) → Golgi → (vesicle) → Lysosome/membrane
    """

    def __init__(self):
        super().__init__("Protein Synthesis", rate=0.7)

    @property
    def info(self):
        return ProcessInfo(
            name="Protein Synthesis",
            description=(
                "DNA in the nucleus is transcribed into mRNA, which travels to "
                "ribosomes on the rough ER.  The ribosome translates mRNA into a "
                "polypeptide, which is folded in the ER lumen, packaged by the "
                "Golgi apparatus, and dispatched in vesicles to its destination."
            ),
            particle_legend=[
                (ParticleType.MRNA,    "mRNA transcript"),
                (ParticleType.PROTEIN, "Polypeptide"),
                (ParticleType.VESICLE, "Secretory vesicle"),
            ]
        )

    def _fire(self, cell, psys):
        from simulation.organelles import Nucleus, RoughER, GolgiApparatus, Lysosome

        nucleus  = self._find(cell, Nucleus)
        rough_er = self._find(cell, RoughER)
        golgi    = self._find(cell, GolgiApparatus)
        if not nucleus:
            return

        src_n  = self._screen_center(nucleus, cell)
        dst_er = self._screen_center(rough_er, cell) if rough_er else None
        dst_g  = self._screen_center(golgi, cell)    if golgi    else None

        # ── Step 1 (now): Nucleus → Rough ER  (mRNA) ──────────────────────
        if dst_er:
            psys.emit(ParticleType.MRNA, src_n, dst_er, speed=0.28,
                      radius=4.0, label=True)
        else:
            psys.emit(ParticleType.MRNA, src_n, free=True, speed=0.25,
                      radius=4.0, label=True)
            return

        if not dst_g:
            return

        # ── Step 2 (~2 s later): Rough ER → Golgi  (protein) ─────────────
        def step2(c, p):
            er2 = self._find(c, RoughER)
            g2  = self._find(c, GolgiApparatus)
            if er2 and g2:
                p.emit(ParticleType.PROTEIN,
                       self._screen_center(er2, c),
                       self._screen_center(g2, c),
                       speed=0.22, radius=5.0, label=True)

        self._schedule(2.0 + random.uniform(-0.3, 0.3), step2)

        # ── Step 3 (~4 s later): Golgi → Lysosome or membrane  (vesicle) ─
        def step3(c, p):
            g3   = self._find(c, GolgiApparatus)
            lyso = self._find(c, Lysosome)
            if not g3:
                return
            src3 = self._screen_center(g3, c)
            if lyso:
                dst3 = self._screen_center(lyso, c)
            else:
                angle = random.uniform(0, 2*math.pi)
                dst3 = QPointF(
                    c.center.x() + math.cos(angle) * c.radius * 0.87,
                    c.center.y() + math.sin(angle) * c.radius * 0.87,
                )
            p.emit(ParticleType.VESICLE, src3, dst3, speed=0.18,
                   radius=6.0, label=True)

        self._schedule(4.2 + random.uniform(-0.3, 0.3), step3)


# ── Photosynthesis ────────────────────────────────────────────────────────────
class Photosynthesis(BiologicalProcess):

    def __init__(self):
        super().__init__("Photosynthesis", rate=1.8, enabled=True)

    @property
    def info(self):
        return ProcessInfo(
            name="Photosynthesis",
            description=(
                "Chloroplasts absorb light energy to convert CO₂ and water into "
                "glucose and oxygen.  Light reactions in the thylakoids produce "
                "ATP and NADPH; the Calvin cycle in the stroma fixes CO₂ into G3P.\n"
                "6CO₂ + 6H₂O + light → C₆H₁₂O₆ + 6O₂"
            ),
            particle_legend=[
                (ParticleType.GLUCOSE, "Glucose (output)"),
                (ParticleType.OXYGEN,  "O₂ (output)"),
                (ParticleType.ATP,     "ATP (internal)"),
            ]
        )

    def _fire(self, cell, psys):
        from simulation.organelles import Chloroplast, Mitochondrion
        chloro = self._find(cell, Chloroplast)
        if chloro is None:
            return
        src = self._screen_center(chloro, cell)

        # O₂ drifts outward
        psys.emit(ParticleType.OXYGEN, src, free=True, speed=0.45,
                  radius=4.0, label=True)

        # Glucose travels toward a mitochondrion (to feed respiration)
        mito = self._find(cell, Mitochondrion)
        if mito:
            dst = self._screen_center(mito, cell)
            psys.emit(ParticleType.GLUCOSE, src, dst, speed=0.25,
                      radius=5.0, label=True)
        else:
            psys.emit(ParticleType.GLUCOSE, src, free=True, speed=0.3,
                      radius=5.0, label=True)


# ── Vesicle Transport ─────────────────────────────────────────────────────────
class VesicleTransport(BiologicalProcess):

    def __init__(self):
        super().__init__("Vesicle Transport", rate=0.9)

    @property
    def info(self):
        return ProcessInfo(
            name="Vesicle Transport",
            description=(
                "Membrane-bound vesicles bud off the Golgi and carry cargo to "
                "various destinations: lysosomes (for digestion), the plasma "
                "membrane (secretion / exocytosis), or other organelles."
            ),
            particle_legend=[
                (ParticleType.VESICLE, "Transport vesicle"),
            ]
        )

    def _fire(self, cell, psys):
        from simulation.organelles import GolgiApparatus, Lysosome
        golgi = self._find(cell, GolgiApparatus)
        if golgi is None:
            return
        src = self._screen_center(golgi, cell)

        # 50% chance: go to lysosome; otherwise head toward membrane
        lyso = self._find(cell, Lysosome) if random.random() < 0.5 else None
        if lyso:
            dst = self._screen_center(lyso, cell)
        else:
            angle = random.uniform(0, 2*math.pi)
            dst = QPointF(
                cell.center.x() + math.cos(angle) * cell.radius * 0.86,
                cell.center.y() + math.sin(angle) * cell.radius * 0.86,
            )
        psys.emit(ParticleType.VESICLE, src, dst, speed=0.22, radius=6.0, label=True)


# ── Fermentation (Fungal) ─────────────────────────────────────────────────────
class Fermentation(BiologicalProcess):

    def __init__(self):
        super().__init__("Fermentation", rate=2.0)

    @property
    def info(self):
        return ProcessInfo(
            name="Fermentation",
            description=(
                "Many fungi (including yeast) ferment sugars anaerobically, "
                "producing ethanol and CO₂ as by-products.  This generates a "
                "small amount of ATP without requiring oxygen.\n"
                "Glucose → 2 Ethanol + 2 CO₂ + 2 ATP"
            ),
            particle_legend=[
                (ParticleType.CO2,     "CO₂ (waste gas)"),
                (ParticleType.ATP,     "ATP (energy)"),
                (ParticleType.GLUCOSE, "Glucose (fuel)"),
            ]
        )

    def _fire(self, cell, psys):
        from simulation.organelles import Mitochondrion
        mito = self._find(cell, Mitochondrion)
        src = self._screen_center(mito, cell) if mito else cell.center

        psys.emit(ParticleType.ATP,  src, free=True, speed=0.4, radius=4.0, label=True)
        psys.emit(ParticleType.CO2,  src, free=True, speed=0.55, radius=3.5, label=True)


# ── DNA Replication (Prokaryote) ──────────────────────────────────────────────
class DNAReplication(BiologicalProcess):

    def __init__(self):
        super().__init__("DNA Replication", rate=0.5)

    @property
    def info(self):
        return ProcessInfo(
            name="DNA Replication",
            description=(
                "Before binary fission, the bacterium replicates its circular "
                "chromosome bidirectionally from the origin of replication (oriC). "
                "DNA polymerase III synthesises new strands at ~1000 bp/second."
            ),
            particle_legend=[
                (ParticleType.ELECTRON, "Replication complex"),
                (ParticleType.MRNA,     "mRNA / transcript"),
            ]
        )

    def _fire(self, cell, psys):
        from simulation.organelles import Nucleoid, Ribosome
        nucleoid = self._find(cell, Nucleoid)
        src = self._screen_center(nucleoid, cell) if nucleoid else cell.center

        psys.emit(ParticleType.ELECTRON, src, free=True, speed=0.6,
                  radius=3.5, label=False)
        # transcription → ribosome
        ribo = self._find(cell, Ribosome)
        if ribo:
            dst = self._screen_center(ribo, cell)
            psys.emit(ParticleType.MRNA, src, dst, speed=0.35,
                      radius=4.0, label=True)


# ── Process registry ──────────────────────────────────────────────────────────
class ProcessManager:
    """Holds and drives all active processes for the current cell."""

    def __init__(self):
        self.processes: List[BiologicalProcess] = []

    def set_processes(self, procs: List[BiologicalProcess]):
        self.processes = procs

    def update(self, dt: float, cell, psys: ParticleSystem):
        for proc in self.processes:
            proc.update(dt, cell, psys)

    def set_rate(self, name: str, rate: float):
        for p in self.processes:
            if p.name == name:
                p.rate = rate

    def set_enabled(self, name: str, enabled: bool):
        for p in self.processes:
            if p.name == name:
                p.enabled = enabled

    def get(self, name: str) -> Optional[BiologicalProcess]:
        for p in self.processes:
            if p.name == name:
                return p
        return None
