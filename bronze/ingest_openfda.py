import json
import requests
from pathlib import Path
from datetime import datetime

BRONZE_DIR = Path("data/lake/bronze/openfda")
OPENFDA_URL = (
    "https://api.fda.gov/drug/event.json"
    "?search=receivedate:[20210101+TO+20231231]"
    "+AND+patient.reaction.reactionmeddrapt:(anemia+OR+thrombocytopenia+OR+leukopenia)"
    "&limit=100"
)

def fetch_openfda_events(url: str, target_dir: Path) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = target_dir / f"openfda_drug_events_{timestamp}.json"

    print(f"[{datetime.now().isoformat()}] Querying OpenFDA API...")
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    payload = response.json()

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    record_count = len(payload.get("results", []))
    print(f"Saved {record_count} raw adverse event records to {output_path}")

if __name__ == "__main__":
    fetch_openfda_events(OPENFDA_URL, BRONZE_DIR)