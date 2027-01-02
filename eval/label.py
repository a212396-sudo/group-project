import pandas as pd

FILE = "eval/manual_labels.csv"
TAGS = {"1": "red_cell", "2": "platelet_bleeding", "3": "white_cell_infection"}

df = pd.read_csv(FILE, dtype=str).fillna("")
for i, row in df.iterrows():
    if row["manual_tag"]:
        continue
    print(f"\n[{i + 1}/{len(df)}] {row['reaction_text']}")
    key = ""
    while key not in TAGS and key != "q":
        key = input("1=red cell  2=platelet/bleeding  3=white cell/infection  q=quit: ").strip()
    if key == "q":
        break
    df.loc[i, "manual_tag"] = TAGS[key]
    df.to_csv(FILE, index=False)
