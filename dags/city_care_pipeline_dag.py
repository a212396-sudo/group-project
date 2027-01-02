from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator


def task(name, command):
    return BashOperator(task_id=name, bash_command=command, cwd="/opt/project")


with DAG(
    dag_id="city_care_hospital_pipeline",
    schedule="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 3, "retry_delay": timedelta(minutes=2)},
) as dag:
    ingest = [task(f"bronze_{s}", f"python bronze/ingest.py {s}") for s in ["cdc", "openfda", "people"]]
    profile = task("profile_raw", "python silver/profile.py")
    silver = task("silver_clean_and_gate", "python silver/clean.py")
    ai = task("ai_embed_and_tag", "python ai/tag.py")
    run = task("gold_dbt_run", "dbt run --project-dir gold")
    test = task("gold_dbt_test", "dbt test --project-dir gold")

    ingest >> profile >> silver >> ai >> run >> test
