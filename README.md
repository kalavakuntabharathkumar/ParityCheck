# ParityCheck

ParityCheck is a small ETL output validation workbench. It reads source and target CSV extracts, profiles them with DuckDB, creates repeatable pytest checks from a JSON schema/rule file, and provides a Streamlit review screen.

## Quick start

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
paritycheck compare --source samples/source_orders.csv --target samples/target_orders.csv --rules config/orders.json --out build/report.json
pytest
streamlit run app.py
```

The sample extracts are intentionally small for a quick local run. The comparison engine uses DuckDB SQL and can process larger CSV files; load representative 100,000-row extracts to reproduce the scale test described in the project brief.

## Rule format

`config/orders.json` defines required columns, expected types, nullability, unique keys, and numeric tolerances. Rules are declarative and validated before SQL is run.

## Checks included
- Row count parity
- Required-column presence
- Nullability checks
- Duplicate key detection
- Numeric aggregate tolerance
- Source-to-target row-level differences for shared keys

A report contains check status, observed values, and actionable mismatch reasons. Avoid placing personal or production data in sample files.
