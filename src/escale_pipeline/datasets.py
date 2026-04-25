"""Dataset classification from ESCALE file names."""

from __future__ import annotations

import re
from pathlib import Path

from slugify import slugify

DATASET_PATTERNS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("padlocal", ("padlocal", "pad_local", "local")),
    ("padron", ("padron", "padron_iiee")),
    ("matricula", ("matricula", "matr", "cedula_3", "3ap", "3as")),
    ("docentes", ("docente", "nombrados", "contratados")),
    ("secciones", ("seccion", "secciones")),
    ("infraestructura", ("infraestructura", "local_escolar", "lineal_1a", "lineal_2a")),
    ("materiales", ("material", "recursos")),
    ("auxiliar_educacion", ("auxiliar",)),
    ("no_docente", ("no_docente", "nodocente", "administrativo")),
    ("saanee", ("saanee",)),
)


def classify_dataset(file_name: str) -> str:
    stem = Path(file_name).stem
    normalized = slugify(stem, lowercase=True, separator="_")
    normalized = re.sub(r"_+", "_", normalized)
    for dataset, patterns in DATASET_PATTERNS:
        if any(pattern in normalized for pattern in patterns):
            return dataset
    return "unknown"
