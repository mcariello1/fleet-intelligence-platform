CREATE SCHEMA restricted;
CREATE SCHEMA telemetry;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
CREATE TABLE restricted.batches (
    batch_id uuid PRIMARY KEY,
    source_id uuid NOT NULL,
    stream_id uuid NOT NULL,
    cursor_start text,
    cursor_end text NOT NULL,
    adapter_version text NOT NULL,
    normalization_version text NOT NULL,
    payload bytea[] NOT NULL,
    checksum text NOT NULL CHECK (length(checksum) = 64),
    received_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    completed_at timestamptz,
    CHECK (cardinality(payload) BETWEEN 1 AND 1000)
);
CREATE TABLE restricted.checkpoints (
    stream_id uuid PRIMARY KEY,
    source_id uuid NOT NULL,
    cursor_value text NOT NULL,
    batch_id uuid NOT NULL REFERENCES restricted.batches(batch_id)
);
CREATE TABLE restricted.outcomes (
    batch_id uuid NOT NULL REFERENCES restricted.batches(batch_id),
    ordinal integer NOT NULL CHECK (ordinal >= 0),
    event_id uuid,
    content_hash text,
    document jsonb,
    status text NOT NULL CHECK (status IN ('pending','accepted','duplicate','rejected','conflict')),
    error_code text,
    PRIMARY KEY (batch_id, ordinal)
);
CREATE TABLE telemetry.events (
    source_id uuid NOT NULL,
    event_id uuid NOT NULL,
    timestamp_utc timestamptz NOT NULL,
    robot_id uuid NOT NULL,
    mission_id uuid NOT NULL,
    content_hash text NOT NULL CHECK (length(content_hash) = 64),
    document jsonb NOT NULL CHECK (document->>'schema_version' = '1.0'),
    raw_batch_id uuid NOT NULL,
    raw_ordinal integer NOT NULL,
    ingested_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (source_id, event_id),
    FOREIGN KEY (raw_batch_id, raw_ordinal) REFERENCES restricted.outcomes(batch_id, ordinal)
);
CREATE INDEX events_time ON telemetry.events(timestamp_utc);
CREATE INDEX events_robot_time ON telemetry.events(robot_id, timestamp_utc);
CREATE INDEX events_mission_time ON telemetry.events(mission_id, timestamp_utc);
CREATE VIEW restricted.quarantine AS
    SELECT batch_id, ordinal, status, error_code FROM restricted.outcomes
    WHERE status IN ('rejected','conflict');
GRANT USAGE ON SCHEMA restricted, telemetry TO fleet_ingest;
GRANT SELECT, INSERT ON restricted.batches TO fleet_ingest;
GRANT UPDATE (completed_at) ON restricted.batches TO fleet_ingest;
GRANT SELECT, INSERT, UPDATE ON restricted.checkpoints, restricted.outcomes TO fleet_ingest;
GRANT SELECT ON restricted.quarantine TO fleet_ingest;
GRANT SELECT, INSERT ON telemetry.events TO fleet_ingest;
GRANT USAGE ON SCHEMA telemetry TO fleet_intelligence;
GRANT SELECT ON telemetry.events TO fleet_intelligence;
