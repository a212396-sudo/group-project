#!/bin/bash
set -e
psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" \
  -v admin_pw="$PIPELINE_ADMIN_PASSWORD" -v doctor_pw="$DOCTOR_PASSWORD" <<'SQL'
CREATE EXTENSION IF NOT EXISTS vector;
CREATE SCHEMA bronze;
CREATE SCHEMA silver;
CREATE SCHEMA gold;

CREATE ROLE pipeline_admin_role LOGIN PASSWORD :'admin_pw';
CREATE ROLE doctor_role LOGIN PASSWORD :'doctor_pw';

GRANT ALL ON SCHEMA bronze, silver, gold TO pipeline_admin_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA bronze, silver, gold
  GRANT ALL ON TABLES TO pipeline_admin_role;

GRANT USAGE ON SCHEMA gold TO doctor_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA gold GRANT SELECT ON TABLES TO doctor_role;

CREATE DATABASE airflow;
SQL
