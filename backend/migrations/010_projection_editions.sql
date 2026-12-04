CREATE TABLE projection_boards (
    code text PRIMARY KEY,
    label text NOT NULL,
    cells integer NOT NULL CHECK(cells BETWEEN 9 AND 64)
);
CREATE TABLE grid_editions (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    board_code text NOT NULL REFERENCES projection_boards,
    revision integer NOT NULL CHECK(revision > 0),
    source_ref text NOT NULL UNIQUE,
    reference_ref text NOT NULL UNIQUE,
    registry_mark text NOT NULL UNIQUE,
    active boolean NOT NULL DEFAULT true,
    UNIQUE(board_code,revision),
    UNIQUE(id,board_code)
);
CREATE UNIQUE INDEX one_active_grid_drawing ON grid_editions(board_code) WHERE active;
