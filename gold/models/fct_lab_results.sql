select patient_key,
       md5(sex || '|' || age_group || '|' || exam_period) as lab_group_key,
       haemoglobin, wbc, platelets, risk_status, priority_score
from silver.labs
