CREATE TABLE cell_diagnoses (
    copy_id bigint NOT NULL,
    cell_no integer NOT NULL,
    crease text NOT NULL CHECK(crease IN ('intact','fold','crack')),
    confidence double precision NOT NULL CHECK(confidence BETWEEN 0 AND 1),
    coordinate_x double precision NOT NULL,
    coordinate_y double precision NOT NULL,
    PRIMARY KEY(copy_id,cell_no),
    FOREIGN KEY(copy_id,cell_no) REFERENCES field_cells
);
