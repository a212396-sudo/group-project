import hashlib
import shutil
from pathlib import Path
from datetime import datetime

RAW_PEOPLE_PACK_DIR = Path("data/raw/people_pack")
BRONZE_PEOPLE_PACK_DIR = Path("data/lake/bronze/people_pack")
TARGET_FILES = ["people.csv", "interactions.csv"]

def sha256_checksum(filepath: Path) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()

def copy_to_bronze() -> None:
    BRONZE_PEOPLE_PACK_DIR.mkdir(parents=True, exist_ok=True)

    for filename in TARGET_FILES:
        src = RAW_PEOPLE_PACK_DIR / filename
        dst = BRONZE_PEOPLE_PACK_DIR / filename

        if not src.exists():
            print(f"[WARNING] Missing raw file: {src}. Place it in {RAW_PEOPLE_PACK_DIR}/ first.")
            continue

        shutil.copy2(src, dst)
        src_hash = sha256_checksum(src)
        dst_hash = sha256_checksum(dst)

        assert src_hash == dst_hash, f"Integrity check failed for {filename}!"
        print(f"[{datetime.now().isoformat()}] Stored {filename} unmodified -> {dst} (SHA-256: {dst_hash[:12]}...)")

if __name__ == "__main__":
    copy_to_bronze()