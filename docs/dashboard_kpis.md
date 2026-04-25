# Dashboard KPI Notes

Gold marts are designed as Parquet outputs in S3. S3 remains the system boundary
for validation, KPI outputs, and downstream consumption.

## Marts

- `resumen_nacional_anual`: national annual totals and ratios.
- `region_ugel_nivel`: counts by year, region, UGEL, level, management, and area when available.
- `evolucion_anual`: annual trend table based on national summary metrics.
- `brechas_territoriales`: territorial ranking table built from the best available regional summary.
- `calidad_datos`: row counts, column counts, and processing coverage checks.

## Suggested Filters

- Year
- Region
- UGEL
- Level
- Management
- Area

## Suggested Views

- National overview: totals, ratios, and yearly trend.
- Territorial comparison: region and UGEL ranking.
- Trends: year-over-year evolution for enrollment, services, locals, and teachers.
- Data quality: processed files, rows, and missing-field coverage.
