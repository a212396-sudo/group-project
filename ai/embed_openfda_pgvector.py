import glob
import json
import os
from pathlib import Path

import psycopg2
from psycopg2.extras import execute_batch
from sentence_transformers import SentenceTransformer

DB_URL = os.getenv("DATABASE_URL")
MODEL_NAME = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
BRONZE_OPENFDA_GLOB = os.getenv(
    "OPENFDA_GLOB", "data/lake/bronze/openfda/*.json"
)


def infer_topic_tag(text: str) -> str:
    t = text.lower()
    if any(k in t for k in ["thrombocytopenia", "leukopenia", "anemia", "anaemia", "pancytopenia", "haemorrhage", "hemorrhage"]):
        return "severe_blood_anomaly"
    if any(k in t for k in ["neutropenia", "bleeding", "platelet", "coagulopathy"]):
        return "drug_induced_cytopenia"
    return "general_or_mild_reaction"


def load_openfda_records() -> list[tuple[str, str]]:
    records: list[tuple[str, str]] = []
    for path in sorted(glob.glob(BRONZE_OPENFDA_GLOB)):
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        results = payload.get("results", payload if isinstance(payload, list) else [])
        for idx, row in enumerate(results):
            safety_id = str(row.get("safetyreportid") or f"{Path(path).stem}_{idx}")
            reactions = [
                r.get("reactionmeddrapt", "")
                for r in row.get("patient", {}).get("reaction", [])
                if isinstance(r, dict)
            ]
            drugs = [
                d.get("medicinalproduct", "")
                for d in row.get("patient", {}).get("drug", [])
                if isinstance(d, dict)
            ]
            text = f"Reactions: {', '.join(filter(None, reactions))}. Drugs: {', '.join(filter(None, drugs[:3]))}".strip()
            if text:
                records.append((safety_id, text))
    return records


def main() -> None:
    if not DB_URL:
        raise RuntimeError("DATABASE_URL is not set in environment.")

    records = load_openfda_records()
    if not records:
        print("No OpenFDA records found; skipping pgvector upsert.")
        return

    model = SentenceTransformer(MODEL_NAME)
    texts = [r[1] for r in records]
    vectors = model.encode(texts, batch_size=32, show_progress_bar=False)

    rows_to_upsert = [
        (
            event_id,
            text,
            infer_topic_tag(text),
            "[" + ",".join(f"{x:.6f}" for x in vec.tolist()) + "]",
        )
        for (event_id, text), vec in zip(records, vectors)
    ]

    conn = psycopg2.connect(DB_URL)
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
                cur.execute("CREATE SCHEMA IF NOT EXISTS gold;")
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS gold.openfda_reaction_embeddings (
                        event_id TEXT PRIMARY KEY,
                        reaction_text TEXT NOT NULL,
                        topic_tag TEXT NOT NULL,
                        embedding vector(384) NOT NULL
                    );
                    """
                )
                execute_batch(
                    cur,
                    """
                    INSERT INTO gold.openfda_reaction_embeddings (
                        event_id, reaction_text, topic_tag, embedding
                    )
                    VALUES (%s, %s, %s, %s::vector)
                    ON CONFLICT (event_id) DO UPDATE
                    SET reaction_text = EXCLUDED.reaction_text,
                        topic_tag = EXCLUDED.topic_tag,
                        embedding = EXCLUDED.embedding;
                    """,
                    rows_to_upsert,
                    page_size=100,
                )
        print(f"Upserted {len(rows_to_upsert)} rows into gold.openfda_reaction_embeddings.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()