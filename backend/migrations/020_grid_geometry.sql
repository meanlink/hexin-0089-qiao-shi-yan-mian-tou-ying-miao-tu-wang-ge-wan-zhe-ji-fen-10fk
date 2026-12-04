CREATE TABLE geometric_examples (
    reference text PRIMARY KEY,
    angle_deg double precision NOT NULL CHECK(angle_deg BETWEEN 0 AND 60),
    gap_mm double precision NOT NULL CHECK(gap_mm BETWEEN 0 AND 20),
    edge_offset_mm double precision NOT NULL CHECK(edge_offset_mm BETWEEN 0 AND 24),
    continuity double precision NOT NULL CHECK(continuity BETWEEN 0 AND 1),
    crease text NOT NULL CHECK(crease IN ('intact','fold','crack'))
);
CREATE TABLE field_copies (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code text NOT NULL UNIQUE,
    board_code text NOT NULL,
    edition_id bigint NOT NULL,
    submitted_by bigint NOT NULL REFERENCES users,
    job_id bigint UNIQUE REFERENCES jobs,
    state text NOT NULL DEFAULT 'queued' CHECK(state IN ('queued','hold','inspect','witnessed','signed')),
    feedback text,
    fit_digest text,
    FOREIGN KEY(edition_id,board_code) REFERENCES grid_editions(id,board_code)
);
CREATE TABLE field_cells (
    copy_id bigint NOT NULL REFERENCES field_copies,
    cell_no integer NOT NULL CHECK(cell_no BETWEEN 1 AND 64),
    angle_deg double precision NOT NULL CHECK(angle_deg BETWEEN 0 AND 60),
    gap_mm double precision NOT NULL CHECK(gap_mm BETWEEN 0 AND 20),
    edge_offset_mm double precision NOT NULL CHECK(edge_offset_mm BETWEEN 0 AND 24),
    continuity double precision NOT NULL CHECK(continuity BETWEEN 0 AND 1),
    PRIMARY KEY(copy_id,cell_no)
);
