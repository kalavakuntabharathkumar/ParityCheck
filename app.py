from pathlib import Path
import json
import streamlit as st
from paritycheck.engine import compare
from paritycheck.rules import load_rules

st.set_page_config(page_title="ParityCheck", page_icon="🧪", layout="wide")
st.title("ParityCheck")
st.caption("Review ETL source-to-target output parity with repeatable DuckDB checks.")

with st.sidebar:
    st.header("Input files")
    source_file = st.file_uploader("Source CSV", type=["csv"])
    target_file = st.file_uploader("Target CSV", type=["csv"])
    rules_file = st.file_uploader("Rules JSON (optional)", type=["json"])

def save_upload(upload, name):
    path = Path(".paritycheck_uploads") / name
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(upload.getvalue())
    return path

if source_file and target_file:
    source_path = save_upload(source_file, "source.csv")
    target_path = save_upload(target_file, "target.csv")
    if rules_file:
        rules_path = save_upload(rules_file, "rules.json")
    else:
        rules_path = Path("config/orders.json")
    try:
        rules = load_rules(rules_path)
        if st.button("Run validation", type="primary"):
            result = compare(source_path, target_path, rules)
            left, middle, right = st.columns(3)
            left.metric("Source rows", result["source_rows"])
            middle.metric("Target rows", result["target_rows"])
            right.metric("Failed checks", result["failed"])
            st.subheader("Check results")
            st.dataframe(result["checks"], use_container_width=True)
            st.download_button("Download JSON report", json.dumps(result, indent=2),
                               file_name="paritycheck-report.json", mime="application/json")
            if result["failed"]:
                st.warning("Differences found. Review the failed checks before sign-off.")
            else:
                st.success("All configured checks passed.")
    except Exception as exc:
        st.error(f"Could not validate these files: {exc}")
else:
    st.info("Upload both source and target CSV files to begin.")
