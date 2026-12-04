"""Supplementary (re-measurement) tests for a field copy.

A recheck only carries the cells the TA wants to measure again. Each carried
cell references the reading version it was based on; the whole batch is
accepted only when every referenced cell is still at that version. Concurrent
submissions touching different cells both succeed because the board row lock
serializes the check-and-update and only overlapping version bases conflict.
"""

from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from core.errors import DomainError
from core.jobs import enqueue
from domain import boards, copy_store
from domain.contracts import RecheckIn


def lock_copy(conn, item: int):
    row = conn.execute("SELECT * FROM field_copies WHERE id=%s FOR UPDATE", (item,)).fetchone()
    if row is None:
        raise DomainError(404, "Geometric field copy not found")
    return row


def _cell_payload(cell, base_version: int, new_version: int) -> dict:
    return {
        "cell_no": cell.cell_no,
        "base_version": base_version,
        "version": new_version,
        "new_version": new_version,
        "angle_deg": cell.angle_deg,
        "gap_mm": cell.gap_mm,
        "edge_offset_mm": cell.edge_offset_mm,
        "continuity": cell.continuity,
    }


def _registration(conn, recheck_row) -> dict:
    cells = conn.execute(
        "SELECT cell_no, base_version, new_version, angle_deg, gap_mm, "
        "edge_offset_mm, continuity FROM field_recheck_cells "
        "WHERE recheck_id=%s ORDER BY cell_no",
        (recheck_row["id"],),
    ).fetchall()
    return {
        "recheck_id": recheck_row["id"],
        "id": recheck_row["id"],
        "copy_id": recheck_row["copy_id"],
        "generation": recheck_row["generation"],
        "job_id": recheck_row["job_id"],
        "status": recheck_row["status"],
        "idempotency_key": recheck_row["idempotency_key"],
        "note": recheck_row["note"],
        "created_at": recheck_row["created_at"],
        "replayed": True,
        "cells": [dict(cell) for cell in cells],
    }


def submit(conn, item: int, body: RecheckIn, actor: int, header_key: str | None = None):
    copy = copy_store.copy(conn, item)  # 404 when the item does not exist
    # Same lock order as witness/sign/plan: board row first, then copy row.
    boards.board(conn, copy["board_code"], lock=True)
    row = lock_copy(conn, item)

    if row["state"] == "signed":
        raise DomainError(409, "A signed copy is sealed; supplementary tests are not accepted")

    idem_key = body.idempotency_key or header_key
    if idem_key:
        existing = conn.execute(
            "SELECT * FROM field_rechecks WHERE copy_id=%s AND idempotency_key=%s",
            (item, idem_key),
        ).fetchone()
        if existing is not None:
            return _registration(conn, existing)

    # Validate every cell and its base version before writing anything so a
    # single stale cell rejects the entire submission (整份退回).
    checked = []
    for cell in body.cells:
        current = conn.execute(
            "SELECT version FROM field_cells WHERE copy_id=%s AND cell_no=%s FOR UPDATE",
            (item, cell.cell_no),
        ).fetchone()
        if current is None:
            raise DomainError(
                409, f"Cell {cell.cell_no} is not part of this field copy"
            )
        base_version = cell.version if cell.version is not None else current["version"]
        if base_version != current["version"]:
            raise DomainError(
                409,
                f"Cell {cell.cell_no} reading version {base_version} has already been "
                f"updated (current version {current['version']}); reject the whole "
                f"supplementary test and resubmit against the current readings",
            )
        checked.append((cell, base_version, current["version"] + 1))

    generation = row["generation"] + 1
    recheck = conn.execute(
        "INSERT INTO field_rechecks(copy_id, actor, generation, idempotency_key, note, status) "
        "VALUES (%s,%s,%s,%s,%s,'accepted') RETURNING *",
        (item, actor, generation, idem_key, body.note),
    ).fetchone()
    recheck_id = recheck["id"]

    with conn.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO field_recheck_cells(recheck_id,copy_id,cell_no,base_version,new_version,"
            "angle_deg,gap_mm,edge_offset_mm,continuity) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            [
                (recheck_id, item, cell.cell_no, base, new_version,
                 cell.angle_deg, cell.gap_mm, cell.edge_offset_mm, cell.continuity)
                for cell, base, new_version in checked
            ],
        )

    for cell, base_version, new_version in checked:
        updated = conn.execute(
            "UPDATE field_cells SET angle_deg=%s, gap_mm=%s, edge_offset_mm=%s, "
            "continuity=%s, version=%s WHERE copy_id=%s AND cell_no=%s AND version=%s",
            (cell.angle_deg, cell.gap_mm, cell.edge_offset_mm, cell.continuity,
             new_version, item, cell.cell_no, base_version),
        )
        if updated.rowcount != 1:  # pragma: no cover - guarded by FOR UPDATE above
            raise DomainError(409, f"Cell {cell.cell_no} version changed during submission")

    # Accepting the supplement immediately invalidates the previous physical
    # witness; keep it in history so the item query can still trace it.
    witness = conn.execute(
        "SELECT * FROM copy_witnesses WHERE copy_id=%s", (item,)
    ).fetchone()
    if witness is not None:
        conn.execute(
            "INSERT INTO copy_witness_history(copy_id,sheet_code,checked_mark,witness,"
            "checked_at,generation,voided_by,reason,recheck_id) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,'supplementary_test_accepted',%s)",
            (item, witness["sheet_code"], witness["checked_mark"], witness["witness"],
             witness["checked_at"], witness["generation"], actor, recheck_id),
        )
        conn.execute("DELETE FROM copy_witnesses WHERE copy_id=%s", (item,))

    job = enqueue(
        conn, "classify_grid_creases",
        {"copy_id": item, "generation": generation, "recheck_id": recheck_id},
    )
    conn.execute("UPDATE field_rechecks SET job_id=%s WHERE id=%s", (job["id"], recheck_id))

    judgment = conn.execute(
        "INSERT INTO copy_judgments(copy_id,generation,recheck_id,job_id,kind,status) "
        "VALUES (%s,%s,%s,%s,'recheck','pending') RETURNING id",
        (item, generation, recheck_id, job["id"]),
    ).fetchone()

    # The copy is back in calculation: the new generation owns the next verdict.
    conn.execute(
        "UPDATE field_copies SET generation=%s, state='queued', feedback=NULL, "
        "job_id=%s, current_judgment_id=%s WHERE id=%s",
        (generation, job["id"], judgment["id"], item),
    )

    return {
        "recheck_id": recheck_id,
        "id": recheck_id,
        "copy_id": item,
        "generation": generation,
        "job_id": job["id"],
        "judgment_id": judgment["id"],
        "status": "queued",
        "replayed": False,
        "cells": [_cell_payload(cell, base, new_version) for cell, base, new_version in checked],
    }


def recheck_brief(conn, row) -> dict:
    cells = conn.execute(
        "SELECT cell_no, base_version, new_version, angle_deg, gap_mm, edge_offset_mm, "
        "continuity FROM field_recheck_cells WHERE recheck_id=%s ORDER BY cell_no",
        (row["id"],),
    ).fetchall()
    judgment = conn.execute(
        "SELECT id, copy_id, generation, recheck_id, job_id, kind, status, resulting_state, "
        "reason, balanced_accuracy, training_rows, training_digest, created_at, applied_at "
        "FROM copy_judgments WHERE recheck_id=%s",
        (row["id"],),
    ).fetchone()
    data = dict(row)
    data["cells"] = [dict(cell) for cell in cells]
    data["judgment"] = dict(judgment) if judgment is not None else None
    return data


def list_for_copy(conn, item: int) -> list[dict]:
    copy_store.copy(conn, item)
    rows = conn.execute(
        "SELECT * FROM field_rechecks WHERE copy_id=%s ORDER BY id", (item,)
    ).fetchall()
    return [recheck_brief(conn, row) for row in rows]


def get_for_copy(conn, item: int, recheck_id: int) -> dict:
    row = conn.execute(
        "SELECT * FROM field_rechecks WHERE id=%s AND copy_id=%s",
        (recheck_id, item),
    ).fetchone()
    if row is None:
        raise DomainError(404, "Supplementary test not found for this field copy")
    return _detail_with_job(conn, row)


def get_standalone(conn, recheck_id: int) -> dict:
    row = conn.execute("SELECT * FROM field_rechecks WHERE id=%s", (recheck_id,)).fetchone()
    if row is None:
        raise DomainError(404, "Supplementary test not found")
    return _detail_with_job(conn, row)


def _detail_with_job(conn, row) -> dict:
    data = recheck_brief(conn, row)
    if row["job_id"] is not None:
        job = conn.execute(
            "SELECT id, kind, status, result, error, created_at, completed_at "
            "FROM jobs WHERE id=%s",
            (row["job_id"],),
        ).fetchone()
        data["job"] = dict(job) if job is not None else None
    return data


def replay_response(result: dict) -> JSONResponse:
    return JSONResponse(
        status_code=200 if result.get("replayed") else 202,
        content=jsonable_encoder(result),
    )
