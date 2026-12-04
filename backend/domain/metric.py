from hashlib import sha256
import json

import numpy as np
from sklearn.metrics import balanced_accuracy_score
from sklearn.neighbors import KNeighborsClassifier, NeighborhoodComponentsAnalysis
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def vector(row):
    return [row["angle_deg"],row["gap_mm"],row["edge_offset_mm"],row["continuity"]]


def pipeline():
    return make_pipeline(
        StandardScaler(),
        NeighborhoodComponentsAnalysis(n_components=2,init="pca",random_state=89,max_iter=250,tol=1e-5),
        KNeighborsClassifier(n_neighbors=5,weights="distance"),
    )


def predict(data, samples):
    if len(data)<45 or len({row["crease"] for row in data})!=3:
        raise ValueError("Calibrate with all three types of projected shape")
    x=np.asarray([vector(r) for r in data])
    y=np.asarray([r["crease"] for r in data])
    trial=np.arange(len(data))%5==0
    tested=pipeline().fit(x[~trial],y[~trial])
    accuracy=float(balanced_accuracy_score(y[trial],tested.predict(x[trial])))
    main=pipeline().fit(x,y)
    target=[vector(r) for r in samples]
    scores=main.predict_proba(target)
    classes=main.classes_
    basis=main[:-1].transform(target)
    estimates=[(str(classes[np.argmax(prob)]),float(max(prob)),float(coord[0]),float(coord[1]))
               for prob,coord in zip(scores,basis,strict=True)]
    digest=sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()
    return estimates,accuracy,digest
