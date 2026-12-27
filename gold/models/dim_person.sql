SELECT DISTINCT
    person_key,
    age_group,
    signup_month
FROM silver.silver_people
WHERE person_key IS NOT NULL;