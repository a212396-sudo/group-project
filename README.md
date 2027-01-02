# City Care Hospital data pipeline (TTTC3213, Group 22)

NHANES 2021-2023 + openFDA + people pack -> MinIO (bronze) -> Postgres (silver) -> AI tags (pgvector) -> dbt (gold) -> Streamlit.

## Run in a fresh Codespace
1. Create the Codespace, then check `cp -n .env.example .env` and change every `change_me` value.
2. Put `people.csv` and `interactions.csv` (from the lecturer's people pack) in `data/raw/people_pack/`.
3. `docker compose up -d --build`
4. Airflow password: `docker compose exec airflow cat /opt/airflow/standalone_admin_password.txt`
5. `docker compose exec airflow airflow dags unpause city_care_hospital_pipeline`
6. `docker compose exec airflow airflow dags trigger city_care_hospital_pipeline`
7. Open port 8080 (user `admin`) and wait until all tasks are green.
8. `pip install -r requirements-dashboard.txt && streamlit run dashboard/app.py` (port 8501)

## Access control
Roles are created by `sql/init/01_init.sh`: `pipeline_admin_role` (bronze, silver, gold) and `doctor_role` (read gold only).

## AI check
`docker compose exec -w /opt/project airflow python eval/evaluate.py score` compares `eval/manual_labels.csv` with the model tags.

## Data sources
- CDC NHANES 2021-2023 (US public domain)
- openFDA drug adverse events (see https://open.fda.gov/license/)
- People pack: fake data from the lecturer, not in this repository
