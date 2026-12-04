from core.errors import DomainError
from domain import boards, copy_store, witness


def sign(conn,item,receipt,actor):
    previous=copy_store.copy(conn,item)
    boards.board(conn,previous["board_code"],lock=True)
    row=copy_store.copy(conn,item)
    if row["state"]!="witnessed":
        raise DomainError(409,"A copy needs a physical mark witness before signing back")

    inspection=conn.execute("SELECT * FROM copy_witnesses WHERE copy_id=%s",(item,)).fetchone()
    if inspection is None:
        raise DomainError(409,"The physical mark witness is missing or has been invalidated")

    # A supplementary test accepted after the witness voids that witness; a
    # late old verdict belongs to an older generation and cannot be signed.
    if inspection["generation"] != row["generation"]:
        raise DomainError(409,"The witness belongs to a superseded reading generation; re-witness the current judgment")
    judgment=witness.current_judgment(conn,row)
    if judgment["resulting_state"] != "inspect":
        raise DomainError(409,"Cracks or insufficient confidence suspend signing and archiving")

    # Re-verify the physical seal against the CURRENT drawing pair at sign time:
    # if the original image or reference image edition was replaced, stop sign.
    revision=witness.active_for_copy(conn,row)
    if inspection["checked_mark"] != revision["registry_mark"]:
        raise DomainError(409,"The mark does not match the current drawing revision; signing is stopped")
    if inspection["witness"]==actor:
        raise DomainError(409,"A separate custodian must recheck the current physical mark")

    conn.execute("INSERT INTO copy_returns(copy_id,return_code,custodian) VALUES (%s,%s,%s)",(item,receipt,actor))
    conn.execute("UPDATE field_copies SET state='signed' WHERE id=%s",(item,))
    return copy_store.detail(conn,item)
