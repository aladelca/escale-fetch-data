# mypy: ignore-errors
"""AWS Glue PySpark job: Silver Parquet datasets to Gold marts."""

from __future__ import annotations

import sys
from functools import reduce
from typing import Any

from awsglue.context import GlueContext
from awsglue.job import Job
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext
from pyspark.sql import DataFrame
from pyspark.sql import functions as F

from escale_pipeline.paths import DOMAIN

KNOWN_DATASETS = ("padron", "padlocal", "matricula", "docentes", "secciones")


def optional_arg(name: str, default: str = "") -> str:
    flag = f"--{name}"
    if flag not in sys.argv:
        return default
    index = sys.argv.index(flag)
    if index + 1 >= len(sys.argv):
        return default
    return sys.argv[index + 1]


def split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def first_existing(frame: DataFrame, candidates: tuple[str, ...]) -> str | None:
    columns = set(frame.columns)
    for candidate in candidates:
        if candidate in columns:
            return candidate
    return None


def read_dataset(spark: Any, bucket: str, dataset: str, years: list[str]) -> DataFrame | None:
    paths = [f"s3://{bucket}/domain={DOMAIN}/dataset={dataset}/year={year}/" for year in years]
    try:
        return spark.read.parquet(*paths)
    except Exception:
        return None


def count_by_year(frame: DataFrame, metric_name: str) -> DataFrame:
    return frame.groupBy("source_year").agg(F.count(F.lit(1)).alias(metric_name))


def numeric_sum_by_year(
    frame: DataFrame, candidates: tuple[str, ...], metric_name: str
) -> DataFrame:
    column = first_existing(frame, candidates)
    if column is None:
        return frame.groupBy("source_year").agg(F.lit(None).cast("double").alias(metric_name))
    return frame.groupBy("source_year").agg(F.sum(F.col(column).cast("double")).alias(metric_name))


def join_on_year(frames: list[DataFrame]) -> DataFrame:
    return reduce(lambda left, right: left.join(right, "source_year", "outer"), frames)


def write_resumen_nacional(gold_bucket: str, frames: dict[str, DataFrame]) -> DataFrame | None:
    metrics: list[DataFrame] = []
    if "padron" in frames:
        metrics.append(count_by_year(frames["padron"], "servicios_educativos"))
    if "padlocal" in frames:
        metrics.append(count_by_year(frames["padlocal"], "locales_educativos"))
    if "matricula" in frames:
        metrics.append(
            numeric_sum_by_year(
                frames["matricula"],
                ("matricula", "total_matricula", "talumno", "alumnos", "total"),
                "matricula_total",
            )
        )
    if "docentes" in frames:
        metrics.append(
            numeric_sum_by_year(
                frames["docentes"],
                ("docentes", "total_docentes", "tdocente", "total"),
                "docentes_total",
            )
        )
    if "secciones" in frames:
        metrics.append(count_by_year(frames["secciones"], "secciones_total"))
    if not metrics:
        return None
    result = join_on_year(metrics).withColumnRenamed("source_year", "year")
    for metric in ("matricula_total", "docentes_total"):
        if metric not in result.columns:
            result = result.withColumn(metric, F.lit(None).cast("double"))
    result = result.withColumn(
        "ratio_alumno_docente",
        F.when(F.col("docentes_total") == 0, F.lit(None)).otherwise(
            F.col("matricula_total") / F.col("docentes_total")
        ),
    )
    result.write.mode("overwrite").parquet(f"s3://{gold_bucket}/mart=resumen_nacional_anual/")
    result.write.mode("overwrite").parquet(f"s3://{gold_bucket}/mart=evolucion_anual/")
    return result


def write_region_ugel_nivel(gold_bucket: str, frame: DataFrame) -> DataFrame | None:
    dimensions = [
        first_existing(frame, ("source_year", "year", "anio")),
        first_existing(frame, ("region", "d_region", "departamento", "d_dpto")),
        first_existing(frame, ("ugel", "d_ugel", "codugel")),
        first_existing(frame, ("nivel", "d_nivel", "niv_mod")),
        first_existing(frame, ("gestion", "d_gestion", "ges_dep")),
        first_existing(frame, ("area", "area_geografica", "d_area")),
    ]
    group_columns = [column for column in dimensions if column is not None]
    if not group_columns:
        return None
    result = frame.groupBy(*group_columns).agg(F.count(F.lit(1)).alias("servicios_educativos"))
    result.write.mode("overwrite").partitionBy(group_columns[0]).parquet(
        f"s3://{gold_bucket}/mart=region_ugel_nivel/"
    )
    return result


def write_calidad(gold_bucket: str, frames: dict[str, DataFrame]) -> None:
    rows: list[dict[str, str]] = []
    for dataset, frame in frames.items():
        rows.append(
            {
                "dataset": dataset,
                "row_count": str(frame.count()),
                "column_count": str(len(frame.columns)),
            }
        )
    if not rows:
        return
    sc = SparkContext.getOrCreate()
    spark = GlueContext(sc).spark_session
    spark.createDataFrame(rows).write.mode("overwrite").parquet(
        f"s3://{gold_bucket}/mart=calidad_datos/"
    )


def main() -> None:
    args = getResolvedOptions(
        sys.argv,
        ["JOB_NAME", "SILVER_BUCKET", "GOLD_BUCKET", "YEARS", "AWS_REGION"],
    )
    datasets = split_csv(optional_arg("DATASETS")) or list(KNOWN_DATASETS)
    years = split_csv(args["YEARS"])

    sc = SparkContext.getOrCreate()
    glue_context = GlueContext(sc)
    spark = glue_context.spark_session
    job = Job(glue_context)
    job.init(args["JOB_NAME"], args)

    frames = {
        dataset: frame
        for dataset in datasets
        if (frame := read_dataset(spark, args["SILVER_BUCKET"], dataset, years)) is not None
    }
    resumen = write_resumen_nacional(args["GOLD_BUCKET"], frames)
    if "padron" in frames:
        region_summary = write_region_ugel_nivel(args["GOLD_BUCKET"], frames["padron"])
        if region_summary is not None:
            region_summary.write.mode("overwrite").parquet(
                f"s3://{args['GOLD_BUCKET']}/mart=brechas_territoriales/"
            )
    elif resumen is not None:
        resumen.write.mode("overwrite").parquet(
            f"s3://{args['GOLD_BUCKET']}/mart=brechas_territoriales/"
        )
    write_calidad(args["GOLD_BUCKET"], frames)
    job.commit()


if __name__ == "__main__":
    main()
