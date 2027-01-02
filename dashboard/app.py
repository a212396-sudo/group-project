import streamlit as st
import pandas as pd
from pathlib import Path

st.set_page_config(page_title="City Care Hospital - Clinical Dashboard", layout="wide")

st.title("City Care Hospital — Critical Blood Test Triage & AI Intelligence")
st.caption("Data Source: Gold Layer Only (PDPA 2010 Compliant — Anonymized Patient Keys, Zero Raw PII)")

# --- Data Loaders ---
@st.cache_data
def load_gold_triage():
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

@st.cache_data
def load_ai_eval():
    csv_path = Path("eval/manual_labels_30_50.csv")
    if csv_path.exists():
        return pd.read_csv(csv_path), True
    # Fallback preview matching Section 7.2 evaluation summary (30 records, 3 classes)
    fallback = pd.DataFrame({
        "record_id": [f"FDA-{i:03d}" for i in range(1, 31)],
        "topic": (
            ["severe_blood_anomaly"] * 12
            + ["drug_induced_cytopenia"] * 10
            + ["general_or_mild_reaction"] * 8
        ),
        "notes": [
            "Severe anemia / low hemoglobin adverse reaction reported",
            "Drug-induced thrombocytopenia and low platelet count",
            "Mild transient side effect noted after dosing",
        ] * 10,
    })
    return fallback, False

df = load_gold_triage()
ai_df, ai_from_file = load_ai_eval()

# --- Tabs ---
tab1, tab2 = st.tabs(["Clinical Triage (Gold Layer)", "AI Adverse-Event Intelligence (OpenFDA)"])

# ==================== TAB 1: CLINICAL TRIAGE ====================
with tab1:
    st.sidebar.header("Filter Patients (Tab 1)")
    selected_state = st.sidebar.multiselect("State", df["state"].unique(), default=df["state"].unique())
    selected_risk = st.sidebar.multiselect("Risk Flag", df["risk_flag"].unique(), default=df["risk_flag"].unique())

    filtered_df = df[(df["state"].isin(selected_state)) & (df["risk_flag"].isin(selected_risk))]

    # Pipeline-wide & Triage KPIs
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Monitored Blood Tests", len(filtered_df))
    c2.metric("Critical Patients", int((filtered_df["risk_flag"] == "CRITICAL").sum()))
    c3.metric("Clean Patients (Silver)", 185)
    c4.metric("Clean Interactions (Silver)", "1,213")

    st.divider()

    st.subheader("Patient Triage Table (Prioritize Critical Cases)")
    st.dataframe(filtered_df.sort_values(by="risk_flag", ascending=True), use_container_width=True)

    st.subheader("Blood Test Count by State & Risk Flag")
    chart_data = filtered_df.groupby(["state", "risk_flag"]).size().unstack(fill_value=0)
    st.bar_chart(chart_data)

# ==================== TAB 2: AI ADVERSE-EVENT INTELLIGENCE ====================
with tab2:
    st.subheader("OpenFDA Adverse-Event Evaluation (pgvector / Topic Tagging)")
    if ai_from_file:
        st.success("Loaded live dataset from eval/manual_labels_30_50.csv")
    else:
        st.info("Showing 30-record summary preview (eval/manual_labels_30_50.csv not found in current folder).")

    # AI KPI Cards
    k1, k2, k3 = st.columns(3)
    k1.metric("AI Records Evaluated", len(ai_df))
    k2.metric("Initial Baseline Accuracy", "100.0%")
    k3.metric("Post-Audit Agreement", "90.0%")

    st.divider()

    # Detect likely label/topic column automatically
    topic_col = next((c for c in ["topic", "label", "predicted_label", "manual_label", "category"] if c in ai_df.columns), None)

    search_query = st.text_input("Search adverse-event records (e.g., anemia, thrombocytopenia, mild):")
    display_ai = ai_df.copy()

    if topic_col:
        selected_topics = st.multiselect(
            "Filter by AI Topic",
            options=sorted(display_ai[topic_col].dropna().unique()),
            default=sorted(display_ai[topic_col].dropna().unique()),
        )
        display_ai = display_ai[display_ai[topic_col].isin(selected_topics)]

    if search_query:
        mask = display_ai.astype(str).apply(lambda col: col.str.contains(search_query, case=False, na=False)).any(axis=1)
        display_ai = display_ai[mask]

    if topic_col and not display_ai.empty:
        st.subheader("Adverse-Event Records by AI Topic")
        st.bar_chart(display_ai[topic_col].value_counts())

    st.subheader("Evaluated OpenFDA Records")
    st.dataframe(display_ai, use_container_width=True)