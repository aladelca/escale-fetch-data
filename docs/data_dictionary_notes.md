# Data Dictionary Notes

The source is ESCALE Censo Educativo. Bronze preserves source files and HTML
snapshots without modifying content.

## Dataset Classification

Classification starts from file names and is intentionally conservative:

- `padron`: service/school registry files.
- `padlocal`: local/school-location registry files.
- `matricula`: enrollment files.
- `docentes`: teacher files.
- `secciones`: section/classroom grouping files.
- `infraestructura`: infrastructure and local-school survey files.
- `materiales`: material/resource files.
- `auxiliar_educacion`: education assistant files.
- `no_docente`: administrative or non-teaching staff files.
- `saanee`: SAANEE-specific files.
- `unknown`: files that should remain in Bronze but are not transformed until mapped.

## Historical Schema Gaps

Gold marts use best-effort field harmonization. When region, UGEL, level,
management, area, enrollment, or teacher columns are absent in a year, the job
keeps the available rows and records reduced coverage in `calidad_datos`.

New historical mappings should be added only after inspecting the DBF/CSV/XLS
columns for the affected years.
