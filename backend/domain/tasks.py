from core.errors import DomainError
from domain.planning import plan


def run(conn,kind,payload):
    if kind=="classify_grid_creases":
        return plan(conn,payload["copy_id"])
    raise DomainError(400,"Unknown worker calculation")
