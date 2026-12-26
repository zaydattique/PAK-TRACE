insert into evidence_custody_events
    (evidence_id, to_handler, action, notes, actor_id, created_at)
select old.evidence_id, old.handler_name, old.action, old.notes, old.actor_id, old.created_at
from custody_events old
where not exists (
    select 1
    from evidence_custody_events current
    where current.evidence_id = old.evidence_id
      and current.action = old.action
      and current.actor_id is not distinct from old.actor_id
      and current.created_at = old.created_at
);
