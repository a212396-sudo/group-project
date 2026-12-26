import os
import re
import hashlib
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv

# Load secret salt from .env
load_dotenv()
SALT = os.getenv("PII_SALT")
if not SALT:
    raise ValueError("PII_SALT is missing in .env! Make sure the .env file exists.")

RAW_PEOPLE = "data/raw/people_pack/people.csv"
RAW_INTER = "data/raw/people_pack/interactions.csv"
SILVER_DIR = Path("data/lake/silver")
SILVER_DIR.mkdir(parents=True, exist_ok=True)


def hash_value(val):
    """Hash sensitive values with SHA-256 + secret salt (PDPA 2010)."""
    if pd.isna(val) or str(val).strip() == "":
        return None
    salted = f"{SALT}{str(val).strip().lower()}"
    return hashlib.sha256(salted.encode("utf-8")).hexdigest()[:16]


def extract_age_group(mykad):
    """Extract the age group from the first 2 digits of the MyKad before the column is dropped."""
    if pd.isna(mykad):
        return "Unknown"
    digits = re.sub(r"\D", "", str(mykad))
    if len(digits) < 6:
        return "Unknown"
    yy = int(digits[:2])
    birth_year = 1900 + yy if yy >= 27 else 2000 + yy
    age = 2026 - birth_year
    if age < 18:
        return "<18"
    elif age <= 34:
        return "18-34"
    elif age <= 54:
        return "35-54"
    else:
        return "55+"


def redact_pii_notes(text):
    """Replace leaked phone numbers & emails in free text (notes)."""
    if pd.isna(text):
        return None
    t = str(text)
    t = re.sub(r"[\w\.-]+@[\w\.-]+\.\w+", "[REDACTED_EMAIL]", t)
    t = re.sub(r"(\+?6?01\d[-\s]?\d{7,8})", "[REDACTED_PHONE]", t)
    return t


def clean_amount(val):
    """Remove RM / MYR / commas and convert to float."""
    if pd.isna(val) or str(val).strip() == "":
        return None
    cleaned = re.sub(r"[^\d\.-]", "", str(val))
    return float(cleaned) if cleaned not in ("", "-", ".") else None


def main():
    print("=== STARTING SILVER LAYER CLEANING ===")
    people = pd.read_csv(RAW_PEOPLE, dtype=str)
    inter = pd.read_csv(RAW_INTER, dtype=str)

    bronze_people_cnt = len(people)
    bronze_inter_cnt = len(inter)

    # 1. CLEAN PEOPLE (Uniqueness & Standardization)
    people["full_name_norm"] = people["full_name"].str.strip().str.lower()
    people_clean = people.drop_duplicates(subset=["full_name_norm"], keep="first").copy()
    people_clean = people_clean.drop(columns=["full_name_norm"])
    dup_people_removed = bronze_people_cnt - len(people_clean)

    # 2. PDPA 2010: PROTECT PEOPLE DATA
    people_clean["person_key"] = people_clean["person_id"].apply(hash_value)
    people_clean["email_hash"] = people_clean["email"].apply(hash_value)
    people_clean["phone_hash"] = people_clean["phone"].apply(hash_value)
    people_clean["age_group"] = people_clean["mykad"].apply(extract_age_group)
    people_clean["signup_month"] = pd.to_datetime(
        people_clean["signup_date"], errors="coerce"
    ).dt.to_period("M").astype(str)

    # Drop direct identifiers
    dim_person_silver = people_clean[
        ["person_key", "state", "district", "age_group", "signup_month", "email_hash", "phone_hash"]
    ].copy()

    # 3. CLEAN INTERACTIONS (Fix, Quarantine, Redact)
    inter = inter.drop_duplicates(subset=["interaction_id"], keep="first").copy()

    # Quarantine records missing person_id in people_clean (Referential integrity)
    valid_ids = set(people_clean["person_id"])
    is_orphan = ~inter["person_id"].isin(valid_ids)
    quarantine_orphan = inter[is_orphan][["interaction_id", "person_id"]].assign(
        reason="unknown_person_id"
    )
    inter = inter[~is_orphan].copy()

    # Standardize amount_myr & isolate extreme outliers (> RM 10,000)
    inter["amount_myr_clean"] = inter["amount_myr"].apply(clean_amount)
    is_outlier = inter["amount_myr_clean"].fillna(0) > 10000
    quarantine_outlier = inter[is_outlier][["interaction_id", "person_id"]].assign(
        reason="amount_outlier_gt_10000"
    )
    inter = inter[~is_outlier].copy()

    quarantine_all = pd.concat([quarantine_orphan, quarantine_outlier], ignore_index=True)

    # Redact PII in the notes column
    inter["notes_clean"] = inter["notes"].apply(redact_pii_notes)
    inter["person_key"] = inter["person_id"].apply(hash_value)
    inter["interaction_date"] = pd.to_datetime(inter["date"], errors="coerce").dt.strftime("%Y-%m-%d")

    fact_inter_silver = inter[
        [
            "interaction_id",
            "person_key",
            "interaction_date",
            "state",
            "district",
            "interaction_type",
            "channel",
            "amount_myr_clean",
            "notes_clean",
        ]
    ].rename(columns={"amount_myr_clean": "amount_myr", "notes_clean": "notes"})

    # 4. AUTOMATED DATA QUALITY CHECKS (Halt pipeline if failed)
    print("\n=== RUNNING AUTOMATED DATA QUALITY CHECKS ===")
    allowed_types = {"transaction", "complaint", "enquiry", "feedback", "service_request"}

    assert dim_person_silver["person_key"].notna().all(), "DQ FAIL: NULL person_key found!"
    assert dim_person_silver["person_key"].is_unique, "DQ FAIL: Duplicate person_key found!"
    assert fact_inter_silver["interaction_id"].notna().all(), "DQ FAIL: NULL interaction_id found!"
    assert fact_inter_silver["interaction_id"].is_unique, "DQ FAIL: Duplicate interaction_id found!"
    assert (fact_inter_silver["amount_myr"].dropna() >= 0).all(), "DQ FAIL: Negative amount_myr found!"
    assert set(fact_inter_silver["interaction_type"].dropna()).issubset(allowed_types), \
        "DQ FAIL: Invalid interaction_type found!"

    # Ensure no direct identifiers slipped through
    forbidden_cols = {"full_name", "email", "phone", "mykad"}
    assert forbidden_cols.isdisjoint(set(dim_person_silver.columns)), \
        "PDPA FAIL: Direct identifier still exists in Silver!"
    print("✅ All data quality & PDPA checks PASSED!")

    # 5. SAVE OUTPUT TO SILVER LAYER
    dim_person_silver.to_csv(SILVER_DIR / "silver_people.csv", index=False)
    fact_inter_silver.to_csv(SILVER_DIR / "silver_interactions.csv", index=False)
    quarantine_all.to_csv(SILVER_DIR / "quarantine_interactions.csv", index=False)

    print("\n=== RECORD SUMMARY (BRONZE -> SILVER -> QUARANTINE) ===")
    print(f"People       : {bronze_people_cnt} -> {len(dim_person_silver)} (removed {dup_people_removed} duplicates)")
    print(f"Interactions : {bronze_inter_cnt} -> {len(fact_inter_silver)} (quarantined {len(quarantine_all)} rows)")


if __name__ == "__main__":
    main()