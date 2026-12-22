-- 1. Create the two roles
CREATE ROLE pipeline_admin_role WITH LOGIN PASSWORD 'change_me_admin_pass';
CREATE ROLE doctor_role WITH LOGIN PASSWORD 'change_me_doctor_pass';

-- 2. Give pipeline_admin_role full access across Bronze, Silver, and Gold
GRANT ALL PRIVILEGES ON SCHEMA bronze, silver, gold TO pipeline_admin_role;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA bronze, silver, gold TO pipeline_admin_role;

-- 3. Restrict doctor_role strictly to READ-ONLY on Gold schema
REVOKE ALL ON SCHEMA bronze, silver FROM doctor_role;
GRANT USAGE ON SCHEMA gold TO doctor_role;
GRANT SELECT ON ALL TABLES IN SCHEMA gold TO doctor_role;

-- 4. Ensure future tables created in Gold are also readable by doctors
ALTER DEFAULT PRIVILEGES IN SCHEMA gold
GRANT SELECT ON TABLES TO doctor_role;