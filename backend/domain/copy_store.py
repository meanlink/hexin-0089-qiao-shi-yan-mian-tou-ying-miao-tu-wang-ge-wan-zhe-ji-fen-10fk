from core.errors import DomainError


def copy(conn,item):
    row=conn.execute("SELECT * FROM field_copies WHERE id=%s",(item,)).fetchone()
    if row is None:
        raise DomainError(404,"Geometric field copy not found")
    return row


def lock_copy(conn,item):
    row=conn.execute("SELECT * FROM field_copies WHERE id=%s FOR UPDATE",(item,)).fetchone()
    if row is None:
        raise DomainError(404,"Geometric field copy not found")
    return row


def reads(conn,item):
    return conn.execute("SELECT * FROM field_cells WHERE copy_id=%s ORDER BY cell_no",(item,)).fetchall()


def rechecks(conn,item):
    batches=conn.execute("SELECT * FROM field_rechecks WHERE copy_id=%s ORDER BY id",(item,)).fetchall()
    result=[]
    for batch in batches:
        entry=dict(batch)
        entry["cells"]=conn.execute(
            "SELECT cell_no,base_version,new_version,angle_deg,gap_mm,edge_offset_mm,continuity "
            "FROM field_recheck_cells WHERE recheck_id=%s ORDER BY cell_no",(batch["id"],),
        ).fetchall()
        entry["judgment"]=conn.execute(
            "SELECT id,generation,recheck_id,job_id,kind,status,resulting_state,reason,"
            "balanced_accuracy,training_rows,training_digest,created_at,applied_at "
            "FROM copy_judgments WHERE recheck_id=%s",(batch["id"],),
        ).fetchone()
        result.append(entry)
    return result


def judgments(conn,item):
    return conn.execute(
        "SELECT id,copy_id,generation,recheck_id,job_id,kind,status,resulting_state,reason,"
        "balanced_accuracy,training_rows,training_digest,created_at,applied_at "
        "FROM copy_judgments WHERE copy_id=%s ORDER BY generation",(item,),
    ).fetchall()


def witness_history(conn,item):
    return conn.execute(
        "SELECT * FROM copy_witness_history WHERE copy_id=%s ORDER BY id",(item,),
    ).fetchall()


def detail(conn,item):
    row=copy(conn,item)
    row["edition"]=conn.execute("SELECT * FROM grid_editions WHERE id=%s",(row["edition_id"],)).fetchone()
    row["cells"]=reads(conn,item)
    row["diagnoses"]=conn.execute("SELECT * FROM cell_diagnoses WHERE copy_id=%s ORDER BY cell_no",(item,)).fetchall()
    row["witness"]=conn.execute("SELECT * FROM copy_witnesses WHERE copy_id=%s",(item,)).fetchone()
    row["witness_history"]=witness_history(conn,item)
    row["receipt"]=conn.execute("SELECT * FROM copy_returns WHERE copy_id=%s",(item,)).fetchone()
    row["rechecks"]=rechecks(conn,item)
    row["supplements"]=row["rechecks"]
    row["retests"]=row["rechecks"]
    row["judgments"]=judgments(conn,item)
    return row
