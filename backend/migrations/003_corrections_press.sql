-- Late density corrections and press starts share one registration sequence so
-- their mutual order is auditable (更正与开印按登记先后处理).
CREATE SEQUENCE registry_seq;
CREATE TABLE density_corrections (
    seq bigint PRIMARY KEY DEFAULT nextval('registry_seq'),
    dataset_id uuid NOT NULL REFERENCES datasets(id),
    observation_id text NOT NULL,
    density double precision NOT NULL CHECK (density BETWEEN 0 AND 5),
    created_by uuid NOT NULL REFERENCES users(id),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE press_starts (
    seq bigint PRIMARY KEY DEFAULT nextval('registry_seq'),
    dataset_id uuid NOT NULL REFERENCES datasets(id),
    run_id uuid NOT NULL REFERENCES runs(id),
    channels jsonb NOT NULL CHECK (jsonb_typeof(channels) = 'array'),
    holdout_density_mae double precision NOT NULL,
    correction_seq bigint NOT NULL,
    created_by uuid NOT NULL REFERENCES users(id),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX corrections_dataset ON density_corrections (dataset_id, seq);
CREATE INDEX press_starts_dataset ON press_starts (dataset_id, seq DESC);
