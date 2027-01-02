import io
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import get, keys


def describe(name, df):
    lines = [f"## {name}", f"rows={len(df)}, columns={df.shape[1]}",
             f"duplicate rows={df.astype(str).duplicated().sum()}", "",
             "column | missing | distinct", "---|---|---"]
    for c in df.columns:
        lines.append(f"{c} | {df[c].isna().sum()} | {df[c].astype(str).nunique()}")
    return "\n".join(lines) + "\n"


def main():
    people = pd.read_csv(io.BytesIO(get("people_pack/people.csv")), dtype=str)
    inter = pd.read_csv(io.BytesIO(get("people_pack/interactions.csv")), dtype=str)
    out = [describe("people", people), describe("interactions", inter)]
    for name in ["CBC_L", "DEMO_L"]:
        df = pd.read_sas(io.BytesIO(get(f"nhanes/{name}.xpt")), format="xport")
        out.append(describe(name, df))
    events = [e for k in keys("openfda/") for e in json.loads(get(k))["results"]]
    ids = pd.Series([e["safetyreportid"] for e in events])
    out.append(f"## openfda\nrows={len(ids)}, repeated report ids={ids.duplicated().sum()}\n")

    out.append("## duplicate checks (people)")
    for c in ["person_id", "full_name", "mykad", "email", "phone"]:
        values = people[c].dropna().str.strip().str.lower()
        out.append(f"- {c}: {values.duplicated().sum()} repeats")
    out.append(f"\nsample dates: {inter['date'].head(10).tolist()}")

    Path("reports").mkdir(exist_ok=True)
    Path("reports/profile.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
