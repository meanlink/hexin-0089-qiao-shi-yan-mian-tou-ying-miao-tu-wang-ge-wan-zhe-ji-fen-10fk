from core.errors import DomainError
from domain.planning import plan


def run(conn,kind,payload):
    if kind=="classify_grid_creases":
        return plan(
            conn,
            payload["copy_id"],
            generation=int(payload.get("generation", 1)),
            recheck_id=payload.get("recheck_id"),
        )
    raise DomainError(400,"Unknown worker calculation")
