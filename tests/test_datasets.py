from __future__ import annotations

from escale_pipeline.datasets import classify_dataset


def test_classify_known_datasets() -> None:
    assert classify_dataset("00_Padron.zip") == "padron"
    assert classify_dataset("00_Padlocal.zip") == "padlocal"
    assert classify_dataset("Matricula_2025.csv") == "matricula"
    assert classify_dataset("Docentes.zip") == "docentes"
    assert classify_dataset("49_Saanee.zip") == "saanee"


def test_classify_unknown_dataset() -> None:
    assert classify_dataset("Diccionario de datos.pdf") == "unknown"
