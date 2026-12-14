from pathlib import Path
import duckdb

def _ident(name):
    if not isinstance(name, str) or not name.replace("_", "").isalnum():
        raise ValueError(f"Unsafe column name: {name!r}")
    return '"' + name.replace('"', '""') + '"'

def _path(path):
    return str(Path(path).resolve()).replace("'", "''")

def compare(source, target, rules):
    con = duckdb.connect(database=":memory:")
    try:
        src_path, tgt_path = _path(source), _path(target)
        con.execute("CREATE VIEW source_data AS SELECT * FROM read_csv_auto(?)", [src_path])
        con.execute("CREATE VIEW target_data AS SELECT * FROM read_csv_auto(?)", [tgt_path])
        source_cols = {row[1] for row in con.execute("PRAGMA table_info('source_data')").fetchall()}
        target_cols = {row[1] for row in con.execute("PRAGMA table_info('target_data')").fetchall()}
        checks = []

        def add(name, passed, expected, actual, detail):
            checks.append({"name": name, "passed": bool(passed), "expected": expected,
                           "actual": actual, "detail": detail})

        src_count = con.execute("SELECT COUNT(*) FROM source_data").fetchone()[0]
        tgt_count = con.execute("SELECT COUNT(*) FROM target_data").fetchone()[0]
        add("row_count", src_count == tgt_count, src_count, tgt_count,
            "Source and target row counts match" if src_count == tgt_count else "Row counts differ")

        required = set(rules["columns"])
        add("required_columns", required <= target_cols, sorted(required), sorted(target_cols),
            "All configured columns exist in target" if required <= target_cols else f"Missing: {sorted(required-target_cols)}")

        for column, spec in rules["columns"].items():
            if column not in target_cols:
                continue
            col = _ident(column)
            if spec.get("nullable", True) is False:
                nulls = con.execute(f"SELECT COUNT(*) FROM target_data WHERE {col} IS NULL").fetchone()[0]
                add(f"not_null:{column}", nulls == 0, 0, nulls,
                    "No null values" if nulls == 0 else f"{nulls} null value(s) found")

        for key in rules.get("unique_keys", []):
            if key not in target_cols:
                continue
            col = _ident(key)
            duplicates = con.execute(
                f"SELECT COUNT(*) FROM (SELECT {col} FROM target_data GROUP BY {col} HAVING COUNT(*) > 1)"
            ).fetchone()[0]
            add(f"unique:{key}", duplicates == 0, 0, duplicates,
                "Key values are unique" if duplicates == 0 else f"{duplicates} duplicated key group(s)")

        for column, spec in rules["columns"].items():
            if column not in source_cols or column not in target_cols or "sum_tolerance" not in spec:
                continue
            col = _ident(column)
            src_sum = con.execute(f"SELECT COALESCE(SUM(TRY_CAST({col} AS DOUBLE)), 0) FROM source_data").fetchone()[0]
            tgt_sum = con.execute(f"SELECT COALESCE(SUM(TRY_CAST({col} AS DOUBLE)), 0) FROM target_data").fetchone()[0]
            tolerance = float(spec["sum_tolerance"])
            delta = abs(float(src_sum) - float(tgt_sum))
            add(f"sum_tolerance:{column}", delta <= tolerance, tolerance, delta,
                "Aggregate difference is within tolerance" if delta <= tolerance else "Aggregate totals exceed tolerance")

        shared_keys = rules.get("unique_keys", [])
        if shared_keys and all(k in source_cols and k in target_cols for k in shared_keys):
            join = " AND ".join(f"s.{_ident(k)} = t.{_ident(k)}" for k in shared_keys)
            comparable = [c for c in required if c in source_cols and c in target_cols]
            if comparable:
                mismatch_parts = [
                    f"(s.{_ident(c)} IS DISTINCT FROM t.{_ident(c)})" for c in comparable
                ]
                mismatch_expr = " OR ".join(mismatch_parts)
                mismatch = con.execute(
                    f"SELECT COUNT(*) FROM source_data s INNER JOIN target_data t ON {join} WHERE {mismatch_expr}"
                ).fetchone()[0]
                add("matched_row_values", mismatch == 0, 0, mismatch,
                    "Matched records have equal configured values" if mismatch == 0 else f"{mismatch} matched row(s) differ")
                missing = con.execute(
                    f"SELECT COUNT(*) FROM source_data s LEFT JOIN target_data t ON {join} WHERE t.{_ident(shared_keys[0])} IS NULL"
                ).fetchone()[0]
                add("missing_target_keys", missing == 0, 0, missing,
                    "All source keys found in target" if missing == 0 else f"{missing} source key(s) missing in target")
        return {
            "source": str(source), "target": str(target),
            "source_rows": src_count, "target_rows": tgt_count,
            "passed": sum(1 for c in checks if c["passed"]),
            "failed": sum(1 for c in checks if not c["passed"]),
            "checks": checks
        }
    finally:
        con.close()
