# Walmart Business Intelligence — dbt Project

This directory contains the dbt transformation layer for the Walmart Business Intelligence project.

## Model Architecture

* `models/staging/` — standardizes Bronze source tables.
* `models/intermediate/` — prepares reusable analytical transformations.
* `models/marts/` — creates Gold-layer dimensional and historical models.
* `snapshots/` — implements SCD Type 2 historical tracking for sales facts.
* `tests/` — contains custom model-integrity and relationship tests.
* `macros/` — preserves explicit Silver and Gold schema naming.

## Execution

After configuring a Snowflake-compatible dbt profile:

```bash
dbt run
dbt test
```

See the repository-level `README.md` for the complete architecture, analytical methodology, and project setup.
