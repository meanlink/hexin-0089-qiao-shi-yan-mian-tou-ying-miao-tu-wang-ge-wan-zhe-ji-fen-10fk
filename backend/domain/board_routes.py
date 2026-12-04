from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import boards
from domain.contracts import EditionIn

router=APIRouter(prefix="/boards",tags=["Projection surfaces and drawing editions"])


@router.get("/{code}")
def detail(code: str,_=Depends(allow())):
    with transaction() as conn:
        return boards.detail(conn,code)


@router.post("/{code}/editions",status_code=201)
def revise(code: str,body: EditionIn,_=Depends(allow("admin"))):
    with transaction() as conn:
        return boards.revise(conn,code,body)
