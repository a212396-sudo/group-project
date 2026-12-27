SELECT
    interaction_id,
    person_key,
    UPPER(TRIM(state)) AS state_clean,
    UPPER(TRIM(district)) AS district_clean,
    DATE_TRUNC('month', interaction_date)::date AS month_key,
    interaction_type,
    amount_myr
FROM silver.silver_interactions;