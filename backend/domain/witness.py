from core.errors import DomainError
from domain import boards, copy_store
from domain.contracts import WitnessIn


def active_for_copy(conn,row):
    revision=boards.active(conn,row["board_code"])
    if revision["id"]!=row["edition_id"]:
        raise DomainError(409,"The physical copy cites an obsolete drawing pair")
    return revision


def record(conn,item,body: WitnessIn,actor):
    previous=copy_store.copy(conn,item)
    boards.board(conn,previous["board_code"],lock=True)
    row=copy_store.copy(conn,item)
    if row["state"]!="inspect":
        raise DomainError(409,"Only a mapped copy without cracks can receive a physical witness")
    revision=active_for_copy(conn,row)
    if revision["registry_mark"]!=body.checked_mark:
        raise DomainError(409,"The mark on the copy does not match the active drawing revision")
    conn.execute("INSERT INTO copy_witnesses(copy_id,sheet_code,checked_mark,witness) VALUES (%s,%s,%s,%s)",
                 (item,body.sheet_code,body.checked_mark,actor))
    conn.execute("UPDATE field_copies SET state='witnessed' WHERE id=%s",(item,))
    return copy_store.detail(conn,item)
