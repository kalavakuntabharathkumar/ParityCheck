import json
from pathlib import Path
from paritycheck.cli import main

def test_cli_writes_report(tmp_path, monkeypatch):
    root = Path(__file__).parents[1]
    out = tmp_path / "report.json"
    monkeypatch.setattr("sys.argv", ["paritycheck", "compare",
        "--source", str(root/"samples/source_orders.csv"),
        "--target", str(root/"samples/target_orders.csv"),
        "--rules", str(root/"config/orders.json"), "--out", str(out)])
    try:
        main()
    except SystemExit as exc:
        assert exc.code == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["failed"] == 0
