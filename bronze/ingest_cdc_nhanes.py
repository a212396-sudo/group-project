import os
import requests
from pathlib import Path
from datetime import datetime

BRONZE_DIR = Path("data/lake/bronze/cdc_nhanes")
BASE_URL = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles"
FILES = {
    "CBC_L.xpt": f"{BASE_URL}/CBC_L.xpt",
    "DEMO_L.xpt": f"{BASE_URL}/DEMO_L.xpt",
}

def download_file(filename: str, url: str, target_dir: Path) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)
    output_path = target_dir / filename

    print(f"[{datetime.now().isoformat()}] Downloading {filename} from {url}...")
    response = requests.get(url, stream=True, timeout=60)
    response.raise_for_status()

    with open(output_path, "wb") as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)

    print(f"Saved raw file to {output_path} ({output_path.stat().st_size:,} bytes)")

if __name__ == "__main__":
    for fname, file_url in FILES.items():
        download_file(fname, file_url, BRONZE_DIR)