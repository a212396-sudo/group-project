import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import db

FILE = Path("eval/manual_labels.csv")


def query(sql):
    with db() as conn, conn.cursor() as cur:
        cur.execute(sql)
        return pd.DataFrame(cur.fetchall(), columns=[c[0] for c in cur.description])


if sys.argv[1] == "sample":
    if FILE.exists():
        raise SystemExit("label file already exists")
    df = query("SELECT event_id, reaction_text FROM silver.openfda_events ORDER BY md5(event_id) LIMIT 40")
    df.assign(manual_tag="").to_csv(FILE, index=False)
    print("fill manual_tag in", FILE)
else:
    manual = pd.read_csv(FILE, dtype=str)
    model = query("SELECT event_id, topic FROM silver.event_topics")
    m = manual.merge(model, on="event_id")
    allowed = {"red_cell", "platelet_bleeding", "white_cell_infection"}
    if len(m) != len(manual) or not set(m["manual_tag"]) <= allowed:
        raise SystemExit("some rows are unmatched, blank or misspelled")
    hit = m["manual_tag"] == m["topic"]
    print(f"match {hit.sum()}/{len(m)} = {hit.mean():.0%}")
    print(pd.crosstab(m["manual_tag"], m["topic"]))
