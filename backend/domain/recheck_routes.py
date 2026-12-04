from fastapi import APIRouter, Depends, Header, Query

from core.access import allow
from core.db import transaction
from domain import recheck
from domain.contracts import RecheckIn

router = APIRouter(tags=["Supplementary grid re-tests"])

# The canonical resource is ``rechecks`` (补测单). A few conventional aliases are
# registered so the workflow is reachable under the other natural spellings.
CREATE_PATHS = (
    "/field-copies/{item}/rechecks",
    "/field-copies/{item}/recheck",
    "/field-copies/{item}/supplements",
    "/field-copies/{item}/supplementary-tests",
    "/field-copies/{item}/retests",
    "/field-copies/{item}/remeasurements",
)
LIST_PATHS = CREATE_PATHS
DETAIL_PATHS = (
    "/field-copies/{item}/rechecks/{recheck_id}",
    "/field-copies/{item}/recheck/{recheck_id}",
    "/field-copies/{item}/supplements/{recheck_id}",
    "/field-copies/{item}/supplementary-tests/{recheck_id}",
    "/field-copies/{item}/retests/{recheck_id}",
    "/field-copies/{item}/remeasurements/{recheck_id}",
)


def create_recheck(
    item: int,
    body: RecheckIn,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    x_idempotency_key: str | None = Header(default=None, alias="X-Idempotency-Key"),
    query_idempotency_key: str | None = Query(default=None, alias="idempotency_key"),
    x_request_id: str | None = Header(default=None, alias="X-Request-Id"),
    user=Depends(allow("operator", "admin")),
):
    key = (
        idempotency_key
        or x_idempotency_key
        or query_idempotency_key
        or x_request_id
    )
    with transaction() as conn:
        result = recheck.submit(conn, item, body, user["id"], key)
    return recheck.replay_response(result)


def list_rechecks(item: int, _user=Depends(allow())):
    with transaction() as conn:
        return recheck.list_for_copy(conn, item)


def get_recheck(item: int, recheck_id: int, _user=Depends(allow())):
    with transaction() as conn:
        return recheck.get_for_copy(conn, item, recheck_id)


for _path in CREATE_PATHS:
    router.add_api_route(_path, create_recheck, methods=["POST"], status_code=202)
for _path in LIST_PATHS:
    router.add_api_route(_path, list_rechecks, methods=["GET"])
for _path in DETAIL_PATHS:
    router.add_api_route(_path, get_recheck, methods=["GET"])


@router.get("/rechecks/{recheck_id}")
@router.get("/supplements/{recheck_id}")
@router.get("/supplementary-tests/{recheck_id}")
def get_recheck_standalone(recheck_id: int, _user=Depends(allow())):
    with transaction() as conn:
        return recheck.get_standalone(conn, recheck_id)
