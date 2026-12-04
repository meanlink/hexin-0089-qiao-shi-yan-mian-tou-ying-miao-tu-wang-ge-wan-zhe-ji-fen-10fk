CREATE TABLE copy_witnesses (
    copy_id bigint PRIMARY KEY REFERENCES field_copies,
    sheet_code text NOT NULL UNIQUE,
    checked_mark text NOT NULL REFERENCES grid_editions(registry_mark),
    witness bigint NOT NULL REFERENCES users,
    checked_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE copy_returns (
    copy_id bigint PRIMARY KEY REFERENCES copy_witnesses,
    return_code text NOT NULL UNIQUE,
    custodian bigint NOT NULL REFERENCES users,
    returned_at timestamptz NOT NULL DEFAULT now()
);
