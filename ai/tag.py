import sys
from pathlib import Path

import pandas as pd
from sentence_transformers import SentenceTransformer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import db

TOPICS = {
    "red_cell": "anaemia, low haemoglobin, low red blood cells, fatigue",
    "platelet_bleeding": "thrombocytopenia, low platelets, bleeding, haemorrhage",
    "white_cell_infection": "leukopenia, neutropenia, low white blood cells, infection",
}


def main():
    model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    conn = db()
    with conn, conn.cursor() as cur:
        cur.execute("SELECT event_id, reaction_text FROM silver.openfda_events ORDER BY event_id")
        rows = cur.fetchall()
        labels = model.encode(list(TOPICS.values()), normalize_embeddings=True)
        vectors = model.encode([r[1] for r in rows], normalize_embeddings=True)
        scores = vectors @ labels.T
        cur.execute("""DROP TABLE IF EXISTS silver.event_topics;
            CREATE TABLE silver.event_topics (
              event_id text PRIMARY KEY, topic text NOT NULL,
              similarity double precision, embedding vector(384) NOT NULL)""")
        for (event_id, _), vec, score in zip(rows, vectors, scores):
            best = int(score.argmax())
            cur.execute("INSERT INTO silver.event_topics VALUES (%s,%s,%s,%s::vector)",
                        (event_id, list(TOPICS)[best], float(score[best]), str(vec.tolist())))
    conn.close()
    print(f"tagged {len(rows)} events")


if __name__ == "__main__":
    main()
