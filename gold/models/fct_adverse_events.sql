select e.event_id, e.received_date as date_day, t.topic, t.similarity,
       e.reaction_text, e.drugs
from silver.openfda_events e
join silver.event_topics t using (event_id)
