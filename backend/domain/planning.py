from datetime import datetime, timezone

from psycopg.types.json import Jsonb

from domain import boards, copy_store, metric


HOLD_CRACK = "grid_crack_detected"
HOLD_UNCERTAIN = "embedded_neighborhood_is_uncertain"
MIN_HELDOUT_ACCURACY = 0.8
MIN_CELL_CONFIDENCE = 0.65


def _now():
    return datetime.now(timezone.utc)


def _mark_judgment(conn, item, generation, **fields):
    if not fields:
        return
    values = []
    for key, value in fields.items():
        if key == "training_refs" and value is not None:
            value = Jsonb(value)
        values.append(value)
    assignments = ", ".join(f"{key}=%s" for key in fields)
    conn.execute(
        f"UPDATE copy_judgments SET {assignments} WHERE copy_id=%s AND generation=%s",
        (*values, item, generation),
    )


def _training_batch(conn, item):
    """The annotation batch used by the initial judgment, pinned by reference
    list so every whole-copy re-judgment follows the first batch (初判那批)."""
    initial = conn.execute(
        "SELECT training_refs, training_digest FROM copy_judgments "
        "WHERE copy_id=%s AND generation=1", (item,),
    ).fetchone()
    if initial is not None and initial["training_refs"]:
        refs = list(initial["training_refs"])
        rows = conn.execute(
            "SELECT * FROM geometric_examples WHERE reference = ANY(%s) ORDER BY reference",
            (refs,),
        ).fetchall()
        if len(rows) == len(refs):
            return rows
    return conn.execute("SELECT * FROM geometric_examples ORDER BY reference").fetchall()


def plan(conn, item, generation=1, recheck_id=None):
    row = copy_store.copy(conn, item)
    boards.board(conn, row["board_code"], lock=True)
    row = copy_store.copy(conn, item)

    # Generation fence: a calculation that finishes after a newer supplementary
    # test was accepted is an old verdict and must never overwrite the current
    # readings/diagnoses or feed a signing decision (晚算完的旧判不能送签).
    if row["generation"] != generation:
        _mark_judgment(
            conn, item, generation,
            status="stale",
            reason=f"superseded by generation {row['generation']}",
            applied_at=_now(),
        )
        return {
            "copy_id": item,
            "generation": generation,
            "recheck_id": recheck_id,
            "state": row["state"],
            "processed": False,
            "superseded": True,
            "current_generation": row["generation"],
        }

    data = _training_batch(conn, item)
    cells = copy_store.reads(conn, item)
    try:
        grades, accuracy, digest = metric.predict(data, cells)
    except ValueError as error:
        conn.execute("UPDATE field_copies SET state='hold', feedback=%s WHERE id=%s",
                     (str(error), item))
        _mark_judgment(conn, item, generation, status="failed",
                       resulting_state="hold", reason=str(error),
                       applied_at=_now())
        return {"state": "hold", "reason": str(error), "generation": generation,
                "processed": True}

    # Whole-item re-adjudication: replace every cell verdict, not only the
    # re-measured cells, so the final 判读 covers the entire copy.
    conn.execute("DELETE FROM cell_diagnoses WHERE copy_id=%s", (item,))
    outcomes = []
    for cell, (kind, confidence, x, y) in zip(cells, grades, strict=True):
        conn.execute("INSERT INTO cell_diagnoses(copy_id,cell_no,crease,confidence,coordinate_x,coordinate_y) "
                     "VALUES (%s,%s,%s,%s,%s,%s)",
                     (item, cell["cell_no"], kind, confidence, x, y))
        outcomes.append({"cell": cell["cell_no"], "crease": kind,
                         "confidence": confidence, "embedding": [x, y]})

    has_crack = any(outcome["crease"] == "crack" for outcome in outcomes)
    failure = HOLD_CRACK if has_crack else None
    if accuracy < MIN_HELDOUT_ACCURACY or any(
        outcome["confidence"] < MIN_CELL_CONFIDENCE for outcome in outcomes
    ):
        failure = HOLD_UNCERTAIN
    status = "hold" if failure else "inspect"

    conn.execute(
        "UPDATE field_copies SET state=%s, feedback=%s, fit_digest=%s WHERE id=%s",
        (status, failure, digest, item),
    )
    _mark_judgment(
        conn, item, generation,
        status="applied", resulting_state=status, reason=failure,
        balanced_accuracy=accuracy, training_rows=len(data), training_digest=digest,
        training_refs=[sample["reference"] for sample in data],
        applied_at=_now(),
    )
    if recheck_id is not None:
        conn.execute("UPDATE field_rechecks SET status='applied' WHERE id=%s", (recheck_id,))

    return {
        "state": status,
        "reason": failure,
        "generation": generation,
        "recheck_id": recheck_id,
        "processed": True,
        "method": "Neighborhood Components Analysis + distance-weighted neighbors",
        "training_rows": len(data),
        "training_digest": digest,
        "digest": digest,
        "heldout_balanced_accuracy": accuracy,
        "cells": outcomes,
    }
