from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator

default_args = {
    "owner": "maizatul_asyikien",
    "depends_on_past": False,
    "retries": 3,
    "retry_delay": timedelta(minutes=2),
}

with DAG(
    dag_id="city_care_hospital_pipeline",
    default_args=default_args,
    description="End-to-end pipeline: Bronze -> Silver -> Quality Gate -> Gold -> AI",
    schedule="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["tttc3213", "group22", "capstone"],
) as dag:

    # Bronze Layer (Azfar)
    t1_ingest_cdc = BashOperator(
        task_id="bronze_ingest_cdc",
        bash_command="python3 bronze/ingest_cdc_nhanes.py",
    )

    t2_ingest_openfda = BashOperator(
        task_id="bronze_ingest_openfda",
        bash_command="python3 bronze/ingest_openfda.py",
    )

    t3_store_bronze = BashOperator(
        task_id="bronze_store_people_pack",
        bash_command="python3 bronze/store_bronze.py",
    )

    # Silver Layer & Automated Quality/PDPA Gate (Nurin)
    # If any quality or PDPA check fails inside clean_silver.py, it raises an error
    # and automatically stops Gold and AI tasks from running.
    t4_silver_clean = BashOperator(
        task_id="silver_clean_and_pdpa_gate",
        bash_command="python3 silver/clean_silver.py",
    )

    # Gold Layer (Haleez)
    t5_dbt_gold = BashOperator(
        task_id="gold_dbt_run_and_test",
        bash_command="dbt run && dbt test",
    )

    # AI Enrichment (Haleez)
    t6_ai_enrichment = BashOperator(
        task_id="ai_pgvector_enrichment",
        bash_command="python3 ai/embed_openfda_pgvector.py",
    )

    # Task dependencies: Gold & AI will NOT run if silver_clean_and_pdpa_gate fails
    [t1_ingest_cdc, t2_ingest_openfda, t3_store_bronze] >> t4_silver_clean >> t5_dbt_gold >> t6_ai_enrichment
