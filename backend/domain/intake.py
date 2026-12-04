from core.errors import DomainError
from core.jobs import enqueue
from domain import boards
from domain.contracts import CopyIn


def begin(conn,body: CopyIn,actor):
    board=boards.board(conn,body.board_code,lock=True)
    revision=boards.active(conn,body.board_code)
    if (body.source_ref,body.reference_ref)!=(revision["source_ref"],revision["reference_ref"]):
        raise DomainError(409,"The source map and reference grid must both be from the active drawing revision")
    if any(cell.cell_no>board["cells"] for cell in body.cells):
        raise DomainError(409,"A sampled grid cell lies outside the projection board")
    row=conn.execute("INSERT INTO field_copies(code,board_code,edition_id,submitted_by) VALUES (%s,%s,%s,%s) RETURNING id",
                     (body.code,body.board_code,revision["id"],actor)).fetchone()
    with conn.cursor() as cursor:
        cursor.executemany("INSERT INTO field_cells(copy_id,cell_no,angle_deg,gap_mm,edge_offset_mm,continuity) "
                           "VALUES (%s,%s,%s,%s,%s,%s)",
                           [(row["id"],c.cell_no,c.angle_deg,c.gap_mm,c.edge_offset_mm,c.continuity) for c in body.cells])
    job=enqueue(conn,"classify_grid_creases",{"copy_id":row["id"],"generation":1})
    conn.execute("UPDATE field_copies SET job_id=%s, generation=1 WHERE id=%s",(job["id"],row["id"]))
    judgment=conn.execute(
        "INSERT INTO copy_judgments(copy_id,generation,recheck_id,job_id,kind,status) "
        "VALUES (%s,1,NULL,%s,'initial','pending') RETURNING id",
        (row["id"],job["id"]),
    ).fetchone()
    conn.execute("UPDATE field_copies SET current_judgment_id=%s WHERE id=%s",(judgment["id"],row["id"]))
    return {"copy_id":row["id"],"job_id":job["id"],"generation":1,"judgment_id":judgment["id"]}
