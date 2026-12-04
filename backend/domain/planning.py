from domain import boards, copy_store, metric


def plan(conn,item):
    row=copy_store.copy(conn,item)
    boards.board(conn,row["board_code"],lock=True)
    row=copy_store.copy(conn,item)
    if row["state"]!="queued":
        return {"state":row["state"],"processed":False}
    data=conn.execute("SELECT * FROM geometric_examples ORDER BY reference").fetchall()
    cells=copy_store.reads(conn,item)
    try:
        grades,accuracy,digest=metric.predict(data,cells)
    except ValueError as error:
        conn.execute("UPDATE field_copies SET state='hold',feedback=%s WHERE id=%s",(str(error),item))
        return {"state":"hold","reason":str(error)}
    outcomes=[]
    for cell,(kind,confidence,x,y) in zip(cells,grades,strict=True):
        conn.execute("INSERT INTO cell_diagnoses(copy_id,cell_no,crease,confidence,coordinate_x,coordinate_y) "
                     "VALUES (%s,%s,%s,%s,%s,%s)",(item,cell["cell_no"],kind,confidence,x,y))
        outcomes.append({"cell":cell["cell_no"],"crease":kind,"confidence":confidence,"embedding":[x,y]})
    failure="grid_crack_detected" if any(row["crease"]=="crack" for row in outcomes) else None
    if accuracy<0.8 or any(row["confidence"]<0.65 for row in outcomes):
        failure="embedded_neighborhood_is_uncertain"
    status="hold" if failure else "inspect"
    conn.execute("UPDATE field_copies SET state=%s,feedback=%s,fit_digest=%s WHERE id=%s",(status,failure,digest,item))
    return {"state":status,"reason":failure,"method":"Neighborhood Components Analysis + distance-weighted neighbors",
            "training_rows":len(data),"heldout_balanced_accuracy":accuracy,"digest":digest,"cells":outcomes}
