"""Best-effort local Gold aggregations."""

from __future__ import annotations

from collections.abc import Iterable

import pandas as pd


def first_existing(columns: Iterable[str], candidates: Iterable[str]) -> str | None:
    column_set = set(columns)
    for candidate in candidates:
        if candidate in column_set:
            return candidate
    return None


def numeric_sum(dataframe: pd.DataFrame, candidates: Iterable[str]) -> float | None:
    column = first_existing(dataframe.columns, candidates)
    if column is None:
        return None
    values = pd.to_numeric(dataframe[column], errors="coerce")
    return float(values.sum())


def count_rows(dataframe: pd.DataFrame | None) -> int:
    return 0 if dataframe is None else len(dataframe)


def resumen_nacional_anual(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    years = sorted(
        {
            int(year)
            for frame in frames.values()
            if "source_year" in frame.columns
            for year in frame["source_year"].dropna().unique()
        }
    )
    rows: list[dict[str, float | int | None]] = []
    for year in years:
        padron = _filter_year(frames.get("padron"), year)
        padlocal = _filter_year(frames.get("padlocal"), year)
        matricula = _filter_year(frames.get("matricula"), year)
        docentes = _filter_year(frames.get("docentes"), year)
        secciones = _filter_year(frames.get("secciones"), year)
        matricula_total = (
            numeric_sum(
                matricula,
                ("matricula", "total_matricula", "talumno", "alumnos", "total"),
            )
            if matricula is not None
            else None
        )
        docentes_total = (
            numeric_sum(
                docentes,
                ("docentes", "total_docentes", "tdocente", "total"),
            )
            if docentes is not None
            else None
        )
        rows.append(
            {
                "year": year,
                "servicios_educativos": count_rows(padron),
                "locales_educativos": count_rows(padlocal),
                "matricula_total": matricula_total,
                "docentes_total": docentes_total,
                "secciones_total": count_rows(secciones),
                "ratio_alumno_docente": _safe_divide(matricula_total, docentes_total),
                "ratio_servicios_local": _safe_divide(count_rows(padron), count_rows(padlocal)),
            }
        )
    result = pd.DataFrame(rows)
    if not result.empty and "matricula_total" in result.columns:
        result["variacion_anual_matricula"] = result["matricula_total"].pct_change()
    return result


def region_ugel_nivel(frame: pd.DataFrame) -> pd.DataFrame:
    region = first_existing(frame.columns, ("region", "d_region", "departamento", "d_dpto"))
    ugel = first_existing(frame.columns, ("ugel", "d_ugel", "codugel"))
    nivel = first_existing(frame.columns, ("nivel", "d_nivel", "niv_mod"))
    year = first_existing(frame.columns, ("source_year", "year", "anio"))
    group_columns = [column for column in (year, region, ugel, nivel) if column is not None]
    if not group_columns:
        return pd.DataFrame()
    return (
        frame.groupby(group_columns, dropna=False).size().reset_index(name="servicios_educativos")
    )


def calidad_datos(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows: list[dict[str, int | float | str]] = []
    for dataset, frame in frames.items():
        year_column = first_existing(frame.columns, ("source_year", "year", "anio"))
        years = frame[year_column].dropna().unique() if year_column else ["unknown"]
        for year in years:
            subset = frame[frame[year_column] == year] if year_column else frame
            total_cells = max(int(subset.shape[0] * subset.shape[1]), 1)
            null_cells = int(subset.isna().sum().sum())
            rows.append(
                {
                    "dataset": dataset,
                    "year": str(year),
                    "row_count": len(subset),
                    "column_count": len(subset.columns),
                    "null_cell_ratio": null_cells / total_cells,
                }
            )
    return pd.DataFrame(rows)


def _filter_year(frame: pd.DataFrame | None, year: int) -> pd.DataFrame | None:
    if frame is None or "source_year" not in frame.columns:
        return frame
    return frame[frame["source_year"] == year]


def _safe_divide(numerator: float | int | None, denominator: float | int | None) -> float | None:
    if numerator is None or denominator in (None, 0):
        return None
    if denominator is None:
        return None
    return float(numerator) / float(denominator)
