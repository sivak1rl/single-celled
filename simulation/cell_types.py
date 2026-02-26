"""
Factory functions that build fully-configured Cell objects for each cell type.
"""
from PyQt6.QtGui import QColor

from simulation.cell import Cell, CellTypeInfo
from simulation.organelles import (
    Nucleus, Mitochondrion, RoughER, SmoothER, GolgiApparatus,
    Lysosome, Chloroplast, Vacuole, Ribosome, Centriole,
    Peroxisome, Nucleoid, Plasmid, Flagellum,
)
from simulation.processes import (
    ATPProduction, ProteinSynthesis, Photosynthesis,
    VesicleTransport, Fermentation, DNAReplication,
)
import math


# ── Animal Cell ───────────────────────────────────────────────────────────────
def make_animal_cell() -> Cell:
    ribosomes = [Ribosome(pos) for pos in [
        (-0.62, -0.50), (-0.55,  0.60), ( 0.60, -0.55), ( 0.65,  0.40),
        (-0.30,  0.72), ( 0.20, -0.72), (-0.70,  0.10), ( 0.70, -0.10),
        (-0.45, -0.68), ( 0.50,  0.65),
    ]]

    organelles = [
        # Large organelles (low z first)
        Nucleus      ((  0.05, -0.05), (0.34, 0.34)),
        RoughER      (( -0.28,  0.22), (0.38, 0.28)),
        SmoothER     ((  0.42, -0.08), (0.28, 0.20)),
        # Mid-layer
        Mitochondrion(( -0.48, -0.32), (0.17, 0.11), rotation=0.4),
        Mitochondrion(( -0.52,  0.35), (0.15, 0.10), rotation=-0.3),
        Mitochondrion((  0.25,  0.52), (0.16, 0.10), rotation=0.8),
        GolgiApparatus((  0.42, -0.38), (0.14, 0.26)),
        # Small organelles
        Lysosome     ((  0.58,  0.38), (0.07, 0.07)),
        Lysosome     ((  0.62, -0.52), (0.06, 0.06)),
        Vacuole      (( -0.18,  0.55), (0.08, 0.08)),
        Centriole    (( -0.12, -0.50), (0.08, 0.05)),
        Peroxisome   ((  0.30,  0.62), (0.06, 0.06)),
        Peroxisome   (( -0.60,  0.52), (0.05, 0.05)),
        *ribosomes,
    ]

    return Cell(
        name="Animal Cell",
        organelles=organelles,
        processes=[ATPProduction(), ProteinSynthesis(), VesicleTransport()],
        shape="ellipse",
        has_wall=False,
        aspect=1.08,
        info=CellTypeInfo(
            name="Animal Cell",
            description=(
                "Eukaryotic cells without a cell wall.  Bounded only by the "
                "flexible plasma membrane, animal cells can adopt many shapes. "
                "They contain a full complement of membrane-bound organelles."
            ),
            examples="Neurons, red blood cells, muscle cells, liver cells",
            size_range="10–100 µm",
        )
    )


# ── Plant Cell ────────────────────────────────────────────────────────────────
def make_plant_cell() -> Cell:
    ribosomes = [Ribosome(pos) for pos in [
        (-0.72, -0.58), (-0.68,  0.60), ( 0.68, -0.60), ( 0.72,  0.50),
        (-0.42,  0.78), ( 0.38, -0.76), (-0.76,  0.20), ( 0.75, -0.20),
    ]]

    chloroplasts = [
        Chloroplast((-0.62, -0.50), (0.14, 0.08), rotation= 0.3),
        Chloroplast((-0.60,  0.48), (0.13, 0.08), rotation=-0.4),
        Chloroplast(( 0.60, -0.50), (0.14, 0.08), rotation= 1.1),
        Chloroplast(( 0.62,  0.45), (0.13, 0.08), rotation=-0.8),
        Chloroplast(( 0.00, -0.75), (0.13, 0.08), rotation= 0.0),
    ]

    organelles = [
        Vacuole      ((  0.06,  0.08), (0.62, 0.68), central=True),   # large central vacuole
        Nucleus      (( -0.42, -0.42), (0.28, 0.28)),
        RoughER      (( -0.55,  0.00), (0.30, 0.22)),
        SmoothER     ((  0.52,  0.08), (0.22, 0.16)),
        GolgiApparatus(( 0.40, -0.50), (0.12, 0.22)),
        Mitochondrion(( -0.60,  0.22), (0.13, 0.09), rotation= 0.2),
        Mitochondrion(( -0.55, -0.60), (0.12, 0.08), rotation=-0.5),
        Mitochondrion((  0.60,  0.60), (0.13, 0.09), rotation= 1.0),
        Peroxisome   (( -0.35,  0.68), (0.05, 0.05)),
        *chloroplasts,
        *ribosomes,
    ]

    return Cell(
        name="Plant Cell",
        organelles=organelles,
        processes=[ATPProduction(), ProteinSynthesis(), Photosynthesis(), VesicleTransport()],
        shape="rect",
        has_wall=True,
        wall_color=QColor(60, 140, 50),
        wall_thickness=0.06,
        aspect=0.92,
        info=CellTypeInfo(
            name="Plant Cell",
            description=(
                "Eukaryotic cells with a rigid cellulose cell wall and a large "
                "central vacuole. Chloroplasts enable photosynthesis.  The fixed "
                "rectangular shape gives plant tissues mechanical strength."
            ),
            examples="Leaf mesophyll, root hair, onion epidermis cells",
            size_range="10–100 µm",
        )
    )


# ── Fungal Cell ───────────────────────────────────────────────────────────────
def make_fungal_cell() -> Cell:
    ribosomes = [Ribosome(pos) for pos in [
        (-0.60, -0.52), (-0.55,  0.55), ( 0.58, -0.55), ( 0.62,  0.45),
        (-0.35,  0.68), ( 0.30, -0.68), (-0.68,  0.15), ( 0.68, -0.15),
    ]]

    organelles = [
        Vacuole      (( -0.02,  0.18), (0.35, 0.38)),    # large vacuole
        Vacuole      ((  0.45,  0.38), (0.10, 0.10)),
        Nucleus      (( -0.08, -0.18), (0.30, 0.30)),
        RoughER      (( -0.35,  0.10), (0.32, 0.24)),
        SmoothER     ((  0.40,  0.00), (0.22, 0.16)),
        GolgiApparatus(( 0.38, -0.38), (0.12, 0.22)),
        Mitochondrion(( -0.52, -0.30), (0.15, 0.10), rotation= 0.5),
        Mitochondrion(( -0.50,  0.48), (0.14, 0.09), rotation=-0.2),
        Mitochondrion((  0.28,  0.55), (0.14, 0.10), rotation= 0.9),
        Peroxisome   ((  0.52,  0.50), (0.06, 0.06)),
        Peroxisome   (( -0.58,  0.60), (0.05, 0.05)),
        *ribosomes,
    ]

    return Cell(
        name="Fungal Cell",
        organelles=organelles,
        processes=[ATPProduction(), ProteinSynthesis(), Fermentation(), VesicleTransport()],
        shape="rect",
        has_wall=True,
        wall_color=QColor(140, 105, 55),
        wall_thickness=0.055,
        aspect=0.88,
        info=CellTypeInfo(
            name="Fungal Cell",
            description=(
                "Eukaryotic cells with a cell wall made of chitin (not cellulose). "
                "Fungi are heterotrophs and often ferment sugars. "
                "Yeast are single-celled fungi important in baking and brewing."
            ),
            examples="Yeast (Saccharomyces cerevisiae), mould hyphae, mushroom cells",
            size_range="3–40 µm",
        )
    )


# ── Prokaryote (Bacterium) ────────────────────────────────────────────────────
def make_prokaryote_cell() -> Cell:
    # More ribosomes — bacteria are packed with them
    ribosomes = [Ribosome(pos) for pos in [
        (-0.45, -0.30), (-0.40,  0.35), ( 0.42, -0.32), ( 0.45,  0.30),
        (-0.20,  0.48), ( 0.22, -0.50), (-0.55,  0.10), ( 0.55, -0.12),
        (-0.28, -0.52), ( 0.30,  0.50), ( 0.00,  0.52), ( 0.00, -0.52),
        (-0.52, -0.45), ( 0.50,  0.42),
    ]]

    organelles = [
        Nucleoid ((  0.00,  0.00), (0.52, 0.45)),
        Plasmid  (( -0.52,  0.32), (0.12, 0.12)),
        Plasmid  ((  0.48, -0.30), (0.10, 0.10)),
        Flagellum((  0.55,  0.00), (0.90, 0.22)),   # extends to the right
        *ribosomes,
    ]

    return Cell(
        name="Bacterium",
        organelles=organelles,
        processes=[ATPProduction(), DNAReplication()],
        shape="rod",
        has_wall=True,
        wall_color=QColor(90, 140, 180),
        wall_thickness=0.08,
        aspect=1.55,   # rod shape: wider than tall
        info=CellTypeInfo(
            name="Prokaryote (Bacterium)",
            description=(
                "Prokaryotes are the simplest and most ancient cells.  They lack "
                "a membrane-bound nucleus and organelles — DNA floats in the "
                "cytoplasm as the nucleoid. Despite their simplicity they are "
                "extraordinarily diverse and metabolically versatile."
            ),
            examples="E. coli, Streptococcus, Bacillus subtilis, Cyanobacteria",
            size_range="0.5–5 µm",
        )
    )


# ── Registry ───────────────────────────────────────────────────────────────────
CELL_TYPES = {
    "Animal":     make_animal_cell,
    "Plant":      make_plant_cell,
    "Fungal":     make_fungal_cell,
    "Prokaryote": make_prokaryote_cell,
}


def build_cell(cell_type: str) -> Cell:
    factory = CELL_TYPES.get(cell_type)
    if factory is None:
        raise ValueError(f"Unknown cell type: {cell_type!r}")
    return factory()
