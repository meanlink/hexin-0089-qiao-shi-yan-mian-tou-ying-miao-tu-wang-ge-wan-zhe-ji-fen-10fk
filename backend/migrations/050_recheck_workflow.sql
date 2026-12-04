-- 补测（只重测指定格）与按代际 fencing 的判读流程。
-- 每一格的当前读数带版本号；补测提交必须携带各格基于的原读数版本，
-- 任一格版本已被更新则整份退回（应用层在板行锁 + 格行锁内比对）。

ALTER TABLE field_cells
    ADD COLUMN IF NOT EXISTS version integer NOT NULL DEFAULT 1;

ALTER TABLE field_copies
    ADD COLUMN IF NOT EXISTS generation integer NOT NULL DEFAULT 1;

-- 补测登记单：一次提交只包含助教指定的若干格；幂等键保证超时重试不重复登记。
CREATE TABLE IF NOT EXISTS field_rechecks (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    copy_id bigint NOT NULL REFERENCES field_copies,
    actor bigint NOT NULL REFERENCES users,
    generation integer NOT NULL,
    job_id bigint REFERENCES jobs,
    idempotency_key text,
    note text,
    status text NOT NULL DEFAULT 'accepted' CHECK (status IN ('accepted', 'applied', 'voided')),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (copy_id, idempotency_key)
);
CREATE INDEX IF NOT EXISTS field_rechecks_copy ON field_rechecks(copy_id, id);

-- 补测包含的格及其版本对照：base_version 为提交时所依据的原读数版本，
-- new_version 为本次收下后该格的新读数版本。
CREATE TABLE IF NOT EXISTS field_recheck_cells (
    recheck_id bigint NOT NULL REFERENCES field_rechecks ON DELETE CASCADE,
    copy_id bigint NOT NULL REFERENCES field_copies,
    cell_no integer NOT NULL CHECK (cell_no BETWEEN 1 AND 64),
    base_version integer NOT NULL CHECK (base_version >= 1),
    new_version integer NOT NULL CHECK (new_version >= 1),
    angle_deg double precision NOT NULL CHECK (angle_deg BETWEEN 0 AND 60),
    gap_mm double precision NOT NULL CHECK (gap_mm BETWEEN 0 AND 20),
    edge_offset_mm double precision NOT NULL CHECK (edge_offset_mm BETWEEN 0 AND 24),
    continuity double precision NOT NULL CHECK (continuity BETWEEN 0 AND 1),
    PRIMARY KEY (recheck_id, cell_no),
    FOREIGN KEY (copy_id, cell_no) REFERENCES field_cells(copy_id, cell_no)
);

-- 每一代判读（初判 + 每次补测后的整件重判）各一行，
-- 把补测单、计算任务、训练样本批次指纹和落盘状态对上。
CREATE TABLE IF NOT EXISTS copy_judgments (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    copy_id bigint NOT NULL REFERENCES field_copies,
    generation integer NOT NULL,
    recheck_id bigint REFERENCES field_rechecks,
    job_id bigint REFERENCES jobs,
    kind text NOT NULL DEFAULT 'initial' CHECK (kind IN ('initial', 'recheck')),
    status text NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'applied', 'stale', 'failed')),
    resulting_state text CHECK (resulting_state IN ('queued', 'hold', 'inspect', 'witnessed', 'signed')),
    reason text,
    balanced_accuracy double precision,
    training_rows integer,
    training_digest text,
    training_refs jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    applied_at timestamptz,
    UNIQUE (copy_id, generation)
);
CREATE INDEX IF NOT EXISTS copy_judgments_copy ON copy_judgments(copy_id, generation DESC);

ALTER TABLE field_copies
    ADD COLUMN IF NOT EXISTS current_judgment_id bigint REFERENCES copy_judgments(id);

-- 见证按读数代际标记；补测收下即作废旧见证，旧见证保留在历史表中可查。
ALTER TABLE copy_witnesses
    ADD COLUMN IF NOT EXISTS generation integer NOT NULL DEFAULT 1;

CREATE TABLE IF NOT EXISTS copy_witness_history (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    copy_id bigint NOT NULL REFERENCES field_copies,
    sheet_code text NOT NULL,
    checked_mark text NOT NULL,
    witness bigint NOT NULL REFERENCES users,
    checked_at timestamptz NOT NULL,
    generation integer NOT NULL,
    voided_by bigint REFERENCES users,
    voided_at timestamptz NOT NULL DEFAULT now(),
    reason text NOT NULL,
    recheck_id bigint REFERENCES field_rechecks
);
CREATE INDEX IF NOT EXISTS copy_witness_history_copy ON copy_witness_history(copy_id, id);
