from core.errors import DomainError
from domain.contracts import EditionIn


def board(conn,code,*,lock=False):
    sql="SELECT * FROM projection_boards WHERE code=%s"
    if lock:
        sql+=" FOR UPDATE"
    row=conn.execute(sql,(code,)).fetchone()
    if row is None:
        raise DomainError(404,"Projection grid board not found")
    return row


def active(conn,code):
    found=conn.execute("SELECT * FROM grid_editions WHERE board_code=%s AND active",(code,)).fetchone()
    if found is None:
        raise DomainError(409,"Projection board has no current drawing pair")
    return found


def detail(conn,code):
    row=board(conn,code)
    row["editions"]=conn.execute("SELECT * FROM grid_editions WHERE board_code=%s ORDER BY revision DESC LIMIT 20",
                                 (code,)).fetchall()
    return row


def revise(conn,code,body: EditionIn):
    board(conn,code,lock=True)
    current=active(conn,code)
    conn.execute("UPDATE grid_editions SET active=false WHERE id=%s",(current["id"],))
    return conn.execute(
        "INSERT INTO grid_editions(board_code,revision,source_ref,reference_ref,registry_mark) "
        "VALUES (%s,%s,%s,%s,%s) RETURNING *",
        (code,current["revision"]+1,body.source_ref,body.reference_ref,body.registry_mark),
    ).fetchone()
