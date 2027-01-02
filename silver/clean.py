import hashlib
import io
import json
import os
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import get, keys, load_table

TYPES = {"transaction", "complaint", "enquiry", "feedback", "service_request"}


def hashed(value):
    salt = os.environ["PII_SALT"]
    return hashlib.sha256(f"{salt}{value}".encode()).hexdigest()[:16]


def parse_dates(s):
    out = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    rest = out.isna() & s.notna()
    if rest.any():
        out.loc[rest] = pd.to_datetime(s[rest], format="mixed", dayfirst=True, errors="coerce")
    return out


def age_group(age):
    if pd.isna(age):
        return "Unknown"
    if age < 18:
        return "<18"
    if age < 35:
        return "18-34"
    if age < 55:
        return "35-54"
    return "55+"


def age_from_mykad(mykad):
    digits = re.sub(r"\D", "", str(mykad))
    if len(digits) != 12:
        return None
    yy = int(digits[:2])
    return 2027 - (1900 + yy if yy > 26 else 2000 + yy)


def redact(text):
    if pd.isna(text):
        return None
    text = re.sub(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", "[REDACTED_EMAIL]", str(text))
    text = re.sub(r"\b\d{6}-?\d{2}-?\d{4}\b", "[REDACTED_IC]", text)
    return re.sub(r"(?<!\d)(\+?6)?0\d{1,2}[-\s]?\d{3,4}[-\s]?\d{3,4}(?!\d)", "[REDACTED_PHONE]", text)


def amount(value):
    if pd.isna(value):
        return None
    number = re.search(r"-?\d+(\.\d+)?", str(value).replace(",", ""))
    return float(number.group()) if number else None


def clean_people(raw):
    p = raw.copy()
    ic = p["mykad"].fillna("").str.replace(r"\D", "", regex=True)
    p["match"] = ic.where(ic != "", p["person_id"])
    kept = p.drop_duplicates("match").set_index("match")["person_id"]
    id_map = dict(zip(p["person_id"], p["match"].map(kept)))
    p = p.drop_duplicates("match")
    signup = parse_dates(p["signup_date"])
    out = pd.DataFrame({
        "person_key": p["person_id"].map(hashed),
        "age_group": p["mykad"].map(age_from_mykad).map(age_group),
        "state": p["state"].str.strip().str.title(),
        "district": p["district"].str.strip().str.title(),
        "signup_month": signup.dt.strftime("%Y-%m"),
    })
    return out.reset_index(drop=True), id_map


def clean_interactions(raw, id_map):
    i = raw.drop_duplicates("interaction_id").copy()
    i["kept_id"] = i["person_id"].map(id_map)
    i["amount"] = i["amount_myr"].map(amount).astype(float)
    i["day"] = parse_dates(i["date"])
    reason = pd.Series(None, index=i.index, dtype=object)
    reason[i["day"].isna()] = "bad_date"
    reason[(i["amount"] > 10000) | (i["amount"] < 0)] = "amount_out_of_range"
    reason[i["kept_id"].isna()] = "unknown_person_id"
    bad = pd.DataFrame({"interaction_id": i["interaction_id"], "reason": reason})[reason.notna()]
    i = i[reason.isna()]
    out = pd.DataFrame({
        "interaction_id": i["interaction_id"],
        "person_key": i["kept_id"].map(hashed),
        "interaction_date": i["day"].dt.date,
        "state": i["state"].fillna("Unknown").str.strip().str.title(),
        "district": i["district"].fillna("Unknown").str.strip().str.title(),
        "interaction_type": i["interaction_type"].str.strip().str.lower(),
        "channel": i["channel"],
        "amount_myr": i["amount"],
        "notes": i["notes"].map(redact),
    })
    return out.reset_index(drop=True), bad.reset_index(drop=True)


def clean_labs(cbc, demo):
    df = cbc.merge(demo, on="SEQN", how="inner")
    df = df[df["RIDAGEYR"] >= 18].dropna(subset=["LBXHGB", "LBXWBCSI", "LBXPLTSI"])
    male = df["RIAGENDR"] == 1
    hb, wbc, plt = df["LBXHGB"], df["LBXWBCSI"], df["LBXPLTSI"]
    low_hb = hb < male.map({True: 13.0, False: 12.0})
    high_hb = hb > male.map({True: 17.5, False: 15.5})
    abnormal = pd.concat([low_hb | high_hb, (wbc < 4) | (wbc > 11), (plt < 150) | (plt > 450)], axis=1).sum(axis=1)
    critical = pd.concat([(hb < 7) | (hb > 20), (wbc < 2) | (wbc > 30), (plt < 50) | (plt > 1000)], axis=1).sum(axis=1)
    status = pd.Series("NORMAL", index=df.index)
    status[abnormal > 0] = "ABNORMAL"
    status[critical > 0] = "CRITICAL"
    period = df["RIDEXMON"].map({1: "Nov-Apr", 2: "May-Oct"}).fillna("Unknown")
    return pd.DataFrame({
        "patient_key": df["SEQN"].astype(int).astype(str).map(hashed),
        "sex": male.map({True: "Male", False: "Female"}),
        "age_group": df["RIDAGEYR"].map(age_group),
        "exam_period": period,
        "haemoglobin": hb, "wbc": wbc, "platelets": plt,
        "risk_status": status,
        "priority_score": (critical * 10 + abnormal).astype(int),
    }).reset_index(drop=True)


def clean_events(payloads):
    rows = []
    for payload in payloads:
        for e in payload["results"]:
            patient = e.get("patient", {})
            reactions = sorted({r.get("reactionmeddrapt", "").strip().lower()
                                for r in patient.get("reaction", [])} - {""})
            drugs = sorted({d.get("medicinalproduct", "").strip().upper()
                            for d in patient.get("drug", [])} - {""})
            if reactions:
                rows.append({"event_id": e["safetyreportid"],
                             "received_date": e.get("receivedate"),
                             "reaction_text": ", ".join(reactions),
                             "drugs": ", ".join(drugs)})
    df = pd.DataFrame(rows).drop_duplicates("event_id")
    df["received_date"] = pd.to_datetime(df["received_date"], format="%Y%m%d", errors="coerce").dt.date
    return df.dropna(subset=["received_date"]).reset_index(drop=True)


def check(ok, message):
    if not ok:
        raise SystemExit(f"QUALITY CHECK FAILED: {message}")


def gate(people, inter, labs, events):
    for name, df, key in [("people", people, "person_key"), ("interactions", inter, "interaction_id"),
                          ("labs", labs, "patient_key"), ("events", events, "event_id")]:
        check(len(df) > 0, f"{name} is empty")
        check(df[key].notna().all() and df[key].is_unique, f"{name}.{key} null or duplicated")
    check(set(inter["interaction_type"].dropna()) <= TYPES, "unknown interaction_type")
    check(inter["person_key"].isin(people["person_key"]).all(), "orphan interaction")
    check(labs["haemoglobin"].between(2, 25).all(), "haemoglobin impossible")
    forbidden = {"full_name", "mykad", "email", "phone", "person_id"}
    for df in [people, inter, labs, events]:
        check(not forbidden & set(df.columns), "direct identifier present")


def main():
    read = lambda k: pd.read_csv(io.BytesIO(get(k)), dtype=str)
    xpt = lambda k: pd.read_sas(io.BytesIO(get(k)), format="xport")
    people, id_map = clean_people(read("people_pack/people.csv"))
    inter, bad = clean_interactions(read("people_pack/interactions.csv"), id_map)
    labs = clean_labs(xpt("nhanes/CBC_L.xpt"), xpt("nhanes/DEMO_L.xpt"))
    events = clean_events([json.loads(get(k)) for k in keys("openfda/")])
    gate(people, inter, labs, events)
    for df, table in [(people, "people"), (inter, "interactions"), (bad, "quarantine"),
                      (labs, "labs"), (events, "openfda_events")]:
        load_table(df, f"silver.{table}")


if __name__ == "__main__":
    main()
