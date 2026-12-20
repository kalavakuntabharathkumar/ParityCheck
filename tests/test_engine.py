from pathlib import Path
from paritycheck.engine import compare
from paritycheck.rules import load_rules

ROOT = Path(__file__).parents[1]

def test_matching_sample_passes():
    result = compare(ROOT/"samples/source_orders.csv", ROOT/"samples/target_orders.csv",
                     load_rules(ROOT/"config/orders.json"))
    assert result["failed"] == 0
    assert result["source_rows"] == 5

def test_duplicate_key_is_detected(tmp_path):
    source, target = tmp_path/"source.csv", tmp_path/"target.csv"
    source.write_text("order_id,customer_id,amount,status\n1,2,10,PAID\n", encoding="utf-8")
    target.write_text("order_id,customer_id,amount,status\n1,2,10,PAID\n1,3,10,PAID\n", encoding="utf-8")
    rules = {"columns":{"order_id":{"type":"BIGINT","nullable":False},
        "customer_id":{"type":"BIGINT","nullable":False},"amount":{"type":"DOUBLE","nullable":False},
        "status":{"type":"VARCHAR","nullable":False}}, "unique_keys":["order_id"]}
    result = compare(source, target, rules)
    assert any(c["name"] == "unique:order_id" and not c["passed"] for c in result["checks"])

def test_detects_value_mismatch(tmp_path):
    source, target = tmp_path/"source.csv", tmp_path/"target.csv"
    source.write_text("id,amount\n1,12\n", encoding="utf-8")
    target.write_text("id,amount\n1,13\n", encoding="utf-8")
    rules = {"columns":{"id":{"type":"BIGINT"},"amount":{"type":"DOUBLE","sum_tolerance":0}},
             "unique_keys":["id"]}
    result = compare(source, target, rules)
    assert any(c["name"] == "matched_row_values" and not c["passed"] for c in result["checks"])
