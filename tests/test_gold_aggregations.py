from __future__ import annotations

import pandas as pd

from escale_pipeline.gold.aggregations import (
    calidad_datos,
    region_ugel_nivel,
    resumen_nacional_anual,
)


def test_resumen_nacional_anual_counts_and_ratios() -> None:
    result = resumen_nacional_anual(
        {
            "padron": pd.DataFrame({"source_year": [2025, 2025]}),
            "padlocal": pd.DataFrame({"source_year": [2025]}),
            "matricula": pd.DataFrame({"source_year": [2025], "matricula": [100]}),
            "docentes": pd.DataFrame({"source_year": [2025], "docentes": [10]}),
        }
    )

    assert result.loc[0, "servicios_educativos"] == 2
    assert result.loc[0, "locales_educativos"] == 1
    assert result.loc[0, "ratio_alumno_docente"] == 10


def test_region_ugel_nivel_groups_available_dimensions() -> None:
    frame = pd.DataFrame(
        {
            "source_year": [2025, 2025],
            "region": ["Lima", "Lima"],
            "ugel": ["01", "01"],
            "nivel": ["Primaria", "Primaria"],
        }
    )

    result = region_ugel_nivel(frame)

    assert result.loc[0, "servicios_educativos"] == 2


def test_calidad_datos_reports_dataset_shape() -> None:
    result = calidad_datos({"padron": pd.DataFrame({"source_year": [2025], "name": [None]})})

    assert result.loc[0, "dataset"] == "padron"
    assert result.loc[0, "row_count"] == 1
