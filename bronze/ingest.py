import sys
from datetime import datetime
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import put

CDC = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles"
FDA = ("https://api.fda.gov/drug/event.json"
       "?search=receivedate:[20210101+TO+20231231]"
       "+AND+patient.reaction.reactionmeddrapt:(anemia+OR+thrombocytopenia+OR+leukopenia)"
       "&limit=100")


def cdc():
    for name in ["CBC_L.xpt", "DEMO_L.xpt"]:
        r = requests.get(f"{CDC}/{name}", timeout=120)
        r.raise_for_status()
        if not r.content.startswith(b"HEADER RECORD"):
            raise SystemExit(f"{name} is not a SAS transport file")
        put(f"nhanes/{name}", r.content)


def openfda():
    run = datetime.now().strftime("%Y%m%d_%H%M%S")
    for page in range(5):  # 500 reports
        r = requests.get(f"{FDA}&skip={page * 100}", timeout=60)
        r.raise_for_status()
        put(f"openfda/{run}/page_{page}.json", r.content)


def people():
    for name in ["people.csv", "interactions.csv"]:
        path = Path("data/raw/people_pack") / name
        put(f"people_pack/{name}", path.read_bytes())


if __name__ == "__main__":
    {"cdc": cdc, "openfda": openfda, "people": people}[sys.argv[1]]()
