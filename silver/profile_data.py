import pandas as pd

PEOPLE_PATH = "data/raw/people_pack/people.csv"
INTER_PATH = "data/raw/people_pack/interactions.csv"

print("=== 1. READ RAW DATA (dtype=str) ===")
people = pd.read_csv(PEOPLE_PATH, dtype=str)
inter = pd.read_csv(INTER_PATH, dtype=str)

print(f"people.csv shape       : {people.shape}")
print(f"interactions.csv shape : {inter.shape}\n")

print("=== 2. COMPLETENESS (MISSING VALUES) ===")
print("--- people.csv ---")
print(people.isna().sum())
print("\n--- interactions.csv ---")
print(inter.isna().sum(), "\n")

print("=== 3. UNIQUENESS (DUPLICATES) ===")
print("Duplicate exact rows in people       :", people.duplicated().sum())
print("Duplicate person_id in people        :", people["person_id"].duplicated().sum())
print("Duplicate full_name in people        :", people["full_name"].str.strip().str.lower().duplicated().sum())
print("Duplicate exact rows in interactions :", inter.duplicated().sum())
print("Duplicate interaction_id             :", inter["interaction_id"].duplicated().sum(), "\n")

print("=== 4. CONSISTENCY & VALIDITY ===")
print("States in people:")
print(people["state"].value_counts(dropna=False), "\n")
print("Interaction types:")
print(inter["interaction_type"].value_counts(dropna=False), "\n")

# Semak format amount_myr yang ada teks (RM / MYR)
has_text_amt = inter["amount_myr"].dropna().str.contains(r"[A-Za-z]", regex=True).sum()
print(f"Rows in amount_myr containing text (RM/MYR): {has_text_amt}")

print("\n=== 5. REFERENTIAL INTEGRITY ===")
orphan_inter = ~inter["person_id"].isin(people["person_id"])
print(f"Interactions with unknown person_id (orphan): {orphan_inter.sum()}")

print("\n=== 6. PII LEAK CHECK IN FREE TEXT (notes) ===")
phone_pattern = r"(\+?6?01\d[-\s]?\d{7,8})"
email_pattern = r"[\w\.-]+@[\w\.-]+\.\w+"
notes_str = inter["notes"].fillna("")
print("Notes containing phone number:", notes_str.str.contains(phone_pattern, regex=True).sum())
print("Notes containing email       :", notes_str.str.contains(email_pattern, regex=True).sum())