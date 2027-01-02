select interaction_id, person_key, interaction_date as date_day,
       md5(state || '|' || district) as location_key,
       interaction_type, channel, amount_myr
from silver.interactions
