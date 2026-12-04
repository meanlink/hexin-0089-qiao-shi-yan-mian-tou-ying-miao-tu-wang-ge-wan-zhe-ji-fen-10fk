from core.errors import DomainError


def copy(conn,item):
    row=conn.execute("SELECT * FROM field_copies WHERE id=%s",(item,)).fetchone()
    if row is None:
        raise DomainError(404,"Geometric field copy not found")
    return row


def reads(conn,item):
    return conn.execute("SELECT * FROM field_cells WHERE copy_id=%s ORDER BY cell_no",(item,)).fetchall()


def detail(conn,item):
    row=copy(conn,item)
    row["edition"]=conn.execute("SELECT * FROM grid_editions WHERE id=%s",(row["edition_id"],)).fetchone()
    row["diagnoses"]=conn.execute("SELECT * FROM cell_diagnoses WHERE copy_id=%s ORDER BY cell_no",(item,)).fetchall()
    row["witness"]=conn.execute("SELECT * FROM copy_witnesses WHERE copy_id=%s",(item,)).fetchone()
    row["receipt"]=conn.execute("SELECT * FROM copy_returns WHERE copy_id=%s",(item,)).fetchone()
    return row
