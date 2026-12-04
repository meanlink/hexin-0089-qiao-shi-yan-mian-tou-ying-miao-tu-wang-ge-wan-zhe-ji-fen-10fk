from domain.demo import calibration


def seed(conn):
    conn.execute("INSERT INTO projection_boards(code,label,cells) VALUES ('BOARD-STONE','景观课灰岩模拟投影板',25) "
                 "ON CONFLICT DO NOTHING")
    exists=conn.execute("SELECT 1 FROM grid_editions WHERE board_code='BOARD-STONE' AND revision=1").fetchone()
    if exists is None:
        conn.execute(
            "INSERT INTO grid_editions(board_code,revision,source_ref,reference_ref,registry_mark) "
            "VALUES ('BOARD-STONE',1,'SRC-ROCK-1','REF-ROCK-1','MARK-STONE-1')",
        )
    with conn.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO geometric_examples(reference,angle_deg,gap_mm,edge_offset_mm,continuity,crease) "
            "VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",calibration(),
        )
