from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import copy_store, intake, returns, witness
from domain.contracts import CopyIn, ReturnIn, WitnessIn

router=APIRouter(prefix="/field-copies",tags=["Grid geometry, physical mark and return"])


@router.post("",status_code=202)
def submit(body: CopyIn,user=Depends(allow("operator"))):
    with transaction() as conn:
        return intake.begin(conn,body,user["id"])


@router.get("/{item}")
def detail(item: int,_=Depends(allow())):
    with transaction() as conn:
        return copy_store.detail(conn,item)


@router.post("/{item}/witness")
def inspect(item: int,body: WitnessIn,user=Depends(allow("operator"))):
    with transaction() as conn:
        return witness.record(conn,item,body,user["id"])


@router.post("/{item}/return")
def sign(item: int,body: ReturnIn,user=Depends(allow("admin"))):
    with transaction() as conn:
        return returns.sign(conn,item,body.return_code,user["id"])
