from pathlib import Path
import duckdb

def _ident(name):
    if not isinstance(name, str) or not name.replace("_", "").isalnum():
        raise ValueError(f"Unsafe column name: {name!r}")
    return '"' + name + '"'

def _path(path):
    return str(Path(path).resolve()).replace("'", "''")

def compare(source, target, rules):
    con = duckdb.connect(database=":memory:")
    try:
        con.execute("CREATE VIEW source_data AS SELECT * FROM read_csv_auto(?)", [_path(source)])
        con.execute("CREATE VIEW target_data AS SELECT * FROM read_csv_auto(?)", [_path(target)])
        source_cols = {r[1] for r in con.execute("PRAGMA table_info('source_data')").fetchall()}
        target_cols = {r[1] for r in con.execute("PRAGMA table_info('target_data')").fetchall()}
        checks = []
        def add(name, passed, expected, actual, detail):
            checks.append({"name": name, "passed": bool(passed), "expected": expected, "actual": actual, "detail": detail})
        src_count = con.execute("SELECT COUNT(*) FROM source_data").fetchone()[0]
        tgt_count = con.execute("SELECT COUNT(*) FROM target_data").fetchone()[0]
        add("row_count", src_count == tgt_count, src_count, tgt_count, "Row counts match" if src_count == tgt_count else "Row counts differ")
        required = set(rules["columns"])
        add("required_columns", required <= target_cols, sorted(required), sorted(target_cols),
            "All required target columns exist" if required <= target_cols else f"Missing: {sorted(required-target_cols)}")
        for column, spec in rules["columns"].items():
            if column in target_cols and spec.get("nullable", True) is False:
                count = con.execute(f"SELECT COUNT(*) FROM target_data WHERE {_ident(column)} IS NULL").fetchone()[0]
                add(f"not_null:{column}", count == 0, 0, count, "No null values" if count == 0 else f"{count} nulls")
        for key in rules.get("unique_keys", []):
            if key in target_cols:
                count = con.execute(f"SELECT COUNT(*) FROM (SELECT {_ident(key)} FROM target_data GROUP BY 1 HAVING COUNT(*)>1)").fetchone()[0]
                add(f"unique:{key}", count == 0, 0, count, "Key is unique" if count == 0 else f"{count} duplicate groups")
        for column, spec in rules["columns"].items():
            if column in source_cols and column in target_cols and "sum_tolerance" in spec:
                col = _ident(column)
                a = con.execute(f"SELECT COALESCE(SUM(TRY_CAST({col} AS DOUBLE)),0) FROM source_data").fetchone()[0]
                b = con.execute(f"SELECT COALESCE(SUM(TRY_CAST({col} AS DOUBLE)),0) FROM target_data").fetchone()[0]
                delta, tolerance = abs(float(a)-float(b)), float(spec["sum_tolerance"])
                add(f"sum_tolerance:{column}", delta <= tolerance, tolerance, delta,
                    "Aggregate is within tolerance" if delta <= tolerance else "Aggregate differs beyond tolerance")
        keys = rules.get("unique_keys", [])
        if keys and all(k in source_cols and k in target_cols for k in keys):
            join = " AND ".join(f"s.{_ident(k)}=t.{_ident(k)}" for k in keys)
            fields = [c for c in required if c in source_cols and c in target_cols]
            if fields:
                diff = " OR ".join(f"s.{_ident(c)} IS DISTINCT FROM t.{_ident(c)}" for c in fields)
                count = con.execute(f"SELECT COUNT(*) FROM source_data s JOIN target_data t ON {join} WHERE {diff}").fetchone()[0]
                add("matched_row_values", count == 0, 0, count, "Matched values agree" if count == 0 else f"{count} rows differ")
                missing = con.execute(f"SELECT COUNT(*) FROM source_data s LEFT JOIN target_data t ON {join} WHERE t.{_ident(keys[0])} IS NULL").fetchone()[0]
                add("missing_target_keys", missing == 0, 0, missing, "All source keys found" if missing == 0 else f"{missing} missing keys")
        return {"source": str(source), "target": str(target), "source_rows": src_count,
                "target_rows": tgt_count, "passed": sum(c["passed"] for c in checks),
                "failed": sum(not c["passed"] for c in checks), "checks": checks}
    finally:
        con.close()
