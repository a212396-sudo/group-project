select distinct md5(sex || '|' || age_group || '|' || exam_period) as lab_group_key,
       sex, age_group, exam_period
from silver.labs
