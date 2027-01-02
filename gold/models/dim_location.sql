select distinct md5(state || '|' || district) as location_key, state, district
from silver.interactions
