# group-project

## Orchestration (Airflow)
- DAG file: `dags/city_care_pipeline_dag.py`
- Schedule: `@daily`
- Retries: `3` retries with a `2`-minute delay
- Quality Gate: Downstream Gold (`dbt`) and AI (`pgvector`) tasks are blocked if `silver_quality_gate` fails.

## Access Control (RBAC)
- SQL script: `sql/setup_rbac.sql`
- Roles:
  - `pipeline_admin_role`: Full access across `bronze`, `silver`, and `gold`.
  - `doctor_role`: Read-only (`SELECT`) access to the `gold` schema only.

## Dashboard (Streamlit)
To run the dashboard locally or in GitHub Codespaces:
```bash
pip install streamlit pandas
python3 -m streamlit run dashboard/app.py