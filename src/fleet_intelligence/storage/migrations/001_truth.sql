REVOKE ALL ON SCHEMA public FROM PUBLIC;
CREATE SCHEMA truth;
-- Empty storage boundary only; no simulator, fault labels or scorer implementation.
CREATE TABLE truth.records (case_id uuid PRIMARY KEY, payload jsonb NOT NULL);
GRANT USAGE ON SCHEMA truth TO fleet_scorer;
GRANT SELECT, INSERT ON truth.records TO fleet_scorer;
