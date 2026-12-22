import streamlit as st
import pandas as pd

st.set_page_config(page_title="City Care Hospital - Clinical Dashboard", layout="wide")

st.title("City Care Hospital — Critical Blood Test Triage")
st.caption("Data Source: Gold Layer Only (PDPA Compliant - Anonymized Patient Keys)")

# Dummy data matching expected Gold schema (replace with PostgreSQL query later)
@st.cache_data
def load_gold_data():
    return pd.DataFrame({
        "person_key": ["a1b2c3d4", "e5f6g7h8", "i9j0k1l2", "m3n4o5p6", "q7r8s9t0"],
        "state": ["Selangor", "W.P. Kuala Lumpur", "Johor", "Selangor", "Pulau Pinang"],
        "hemoglobin": [7.2, 13.8, 8.1, 14.2, 6.9],
        "wbc": [14.5, 6.2, 3.1, 7.0, 16.8],
        "platelets": [85, 250, 92, 220, 60],
        "risk_flag": ["CRITICAL", "NORMAL", "CRITICAL", "NORMAL", "CRITICAL"],
        "ai_reaction_topic": [
            "Severe Blood Anomaly",
            "No Adverse Reaction",
            "Severe Blood Anomaly",
            "Mild Side Effect",
            "Severe Blood Anomaly",
        ],
    })

df = load_gold_data()

# Sidebar filters
st.sidebar.header("Filter Patients")
selected_state = st.sidebar.multiselect("State", df["state"].unique(), default=df["state"].unique())
selected_risk = st.sidebar.multiselect("Risk Flag", df["risk_flag"].unique(), default=df["risk_flag"].unique())

filtered_df = df[(df["state"].isin(selected_state)) & (df["risk_flag"].isin(selected_risk))]

# KPI Summary Cards
col1, col2, col3 = st.columns(3)
col1.metric("Total Blood Tests", len(filtered_df))
critical_count = (filtered_df["risk_flag"] == "CRITICAL").sum()
col2.metric("Critical Patients", int(critical_count))
severe_ai = (filtered_df["ai_reaction_topic"] == "Severe Blood Anomaly").sum()
col3.metric("Severe Drug Reaction Tags (AI)", int(severe_ai))

st.divider()

# Critical Patient Triage Table
st.subheader("Patient Triage Table (Prioritize Critical Cases)")
st.dataframe(filtered_df.sort_values(by="risk_flag", ascending=True), use_container_width=True)

# Simple Chart: Abnormal Results by State
st.subheader("Blood Test Count by State & Risk Flag")
chart_data = filtered_df.groupby(["state", "risk_flag"]).size().unstack(fill_value=0)
st.bar_chart(chart_data)