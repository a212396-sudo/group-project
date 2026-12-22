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

    # Replace the 'echo' commands below with your teammates' real script paths later
    t1_ingest_cdc = BashOperator(
        task_id="bronze_ingest_cdc",
        bash_command='echo "Running Azfar CDC NHANES ingestion script..."',
    )

    t2_ingest_openfda = BashOperator(
        task_id="bronze_ingest_openfda",
        bash_command='echo "Running Azfar OpenFDA API ingestion script..."',
    )

    t3_silver_clean = BashOperator(
        task_id="silver_clean_and_pdpa",
        bash_command='echo "Running Nurin Silver cleaning and PDPA hashing..."',
    )

    # Tip: Change 'exit 0' to 'exit 1' to test and screenshot the pipeline stopping on failure!
    t4_quality_gate = BashOperator(
        task_id="silver_quality_gate",
        bash_command='echo "Running Nurin automated data quality checks..." && exit 0',
    )

    t5_dbt_gold = BashOperator(
        task_id="gold_dbt_run_and_test",
        bash_command='echo "Running Haleez dbt run && dbt test on Gold layer..."',
    )

    t6_ai_enrichment = BashOperator(
        task_id="ai_pgvector_enrichment",
        bash_command='echo "Running Haleez pgvector embedding and topic tagging..."',
    )

    # Task dependencies: Gold & AI will NOT run if silver_quality_gate fails
    [t1_ingest_cdc, t2_ingest_openfda] >> t3_silver_clean >> t4_quality_gate >> t5_dbt_gold >> t6_ai_enrichment