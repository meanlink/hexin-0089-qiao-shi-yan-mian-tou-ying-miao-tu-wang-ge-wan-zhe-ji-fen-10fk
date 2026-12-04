from core.errors import DomainError
from domain import boards, copy_store, witness


def sign(conn,item,receipt,actor):
    previous=copy_store.copy(conn,item)
    boards.board(conn,previous["board_code"],lock=True)
    row=copy_store.copy(conn,item)
    if row["state"]!="witnessed":
        raise DomainError(409,"A copy needs a physical mark witness before signing back")
    revision=witness.active_for_copy(conn,row)
    inspection=conn.execute("SELECT * FROM copy_witnesses WHERE copy_id=%s",(item,)).fetchone()
    if inspection["checked_mark"]!=revision["registry_mark"] or inspection["witness"]==actor:
        raise DomainError(409,"A separate custodian must recheck the current physical mark")
    conn.execute("INSERT INTO copy_returns(copy_id,return_code,custodian) VALUES (%s,%s,%s)",(item,receipt,actor))
    conn.execute("UPDATE field_copies SET state='signed' WHERE id=%s",(item,))
    return copy_store.detail(conn,item)
