import os

import pandas as pd
import psycopg2
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
st.set_page_config(page_title="City Care Triage", layout="wide")


@st.cache_data(ttl=60)
def query(sql):
    conn = psycopg2.connect(host="localhost", port=5432, dbname=os.environ["POSTGRES_DB"],
                            user="doctor_role", password=os.environ["DOCTOR_PASSWORD"])
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
            return pd.DataFrame(cur.fetchall(), columns=[c[0] for c in cur.description])
    finally:
        conn.close()


labs = query("""SELECT f.*, g.sex, g.age_group, g.exam_period
                FROM gold.fct_lab_results f JOIN gold.dim_lab_group g USING (lab_group_key)""")
events = query("SELECT * FROM gold.fct_adverse_events")
visits = query("""SELECT f.interaction_type, f.date_day, l.state
                  FROM gold.fct_interactions f JOIN gold.dim_location l USING (location_key)""")

st.title("City Care Hospital: Blood Test Triage")
st.caption("NHANES 2021-2023 (US survey participants, not City Care patients). Gold tables only.")
t1, t2, t3 = st.tabs(["Blood tests", "Drug reaction topics", "Patient interactions"])

with t1:
    for col in ["sex", "age_group", "exam_period"]:
        options = sorted(labs[col].unique())
        labs = labs[labs[col].isin(st.sidebar.multiselect(col, options, default=options))]
    a, b, c = st.columns(3)
    a.metric("Tests", len(labs))
    b.metric("Abnormal or critical", int((labs.risk_status != "NORMAL").sum()))
    c.metric("Critical", int((labs.risk_status == "CRITICAL").sum()))
    st.subheader("See these first")
    queue = labs[labs.risk_status != "NORMAL"].sort_values("priority_score", ascending=False)
    st.dataframe(queue[["patient_key", "sex", "age_group", "exam_period", "haemoglobin",
                        "wbc", "platelets", "risk_status", "priority_score"]].head(100), hide_index=True)
    st.subheader("Percent outside safe range, by age group and sex")
    rate = labs.assign(out=(labs.risk_status != "NORMAL") * 100).pivot_table(
        index="age_group", columns="sex", values="out", aggfunc="mean")
    st.bar_chart(rate, stack=False)
    st.subheader("By exam period")
    st.dataframe(labs.groupby(["exam_period", "risk_status"]).size().unstack(fill_value=0))

with t2:
    st.caption("OpenFDA reports tagged by AI. Background context, not linked to any patient.")
    st.bar_chart(events.topic.value_counts())
    topic = st.selectbox("Topic", sorted(events.topic.unique()))
    st.dataframe(events[events.topic == topic][["date_day", "reaction_text", "drugs", "similarity"]],
                 hide_index=True)

with t3:
    st.caption("Fake people pack data")
    st.bar_chart(visits.groupby(["state", "interaction_type"]).size().unstack(fill_value=0))
