import json
import pytest
from paritycheck.rules import load_rules

def test_rejects_undefined_unique_key(tmp_path):
    path = tmp_path/"rules.json"
    path.write_text(json.dumps({"columns":{"id":{"type":"BIGINT"}},"unique_keys":["missing"]}), encoding="utf-8")
    with pytest.raises(ValueError):
        load_rules(path)
