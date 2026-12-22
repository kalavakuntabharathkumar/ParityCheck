import json
from pathlib import Path

ALLOWED_TYPES = {"INTEGER", "BIGINT", "DOUBLE", "DECIMAL", "VARCHAR", "BOOLEAN", "DATE", "TIMESTAMP"}

def load_rules(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data.get("columns"), dict) or not data["columns"]:
        raise ValueError("Rules must define a non-empty 'columns' object")
    for name, rule in data["columns"].items():
        if not isinstance(rule, dict):
            raise ValueError(f"Column rule for {name} must be an object")
        kind = str(rule.get("type", "VARCHAR")).upper()
        if kind not in ALLOWED_TYPES:
            raise ValueError(f"Unsupported type {kind} for column {name}")
        rule["type"] = kind
        if "sum_tolerance" in rule and float(rule["sum_tolerance"]) < 0:
            raise ValueError(f"sum_tolerance for {name} cannot be negative")
    keys = data.get("unique_keys", [])
    if not isinstance(keys, list) or any(not isinstance(k, str) for k in keys):
        raise ValueError("'unique_keys' must be a list of column names")
    missing = set(keys) - set(data["columns"])
    if missing:
        raise ValueError(f"Unique key columns are not defined: {sorted(missing)}")
    return data
