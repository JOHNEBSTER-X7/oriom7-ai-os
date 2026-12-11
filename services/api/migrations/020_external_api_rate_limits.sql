-- Shared throttling state for external academic APIs.
-- arXiv requires no more than one API request every three seconds across all
-- machines controlled by an API client. A PostgreSQL advisory lock serialises
-- ORIOM7 instances sharing this database.
CREATE TABLE IF NOT EXISTS external_api_rate_limits (
  provider_id TEXT PRIMARY KEY,
  last_request_at TIMESTAMPTZ
);
INSERT INTO external_api_rate_limits(provider_id,last_request_at)
VALUES('arxiv',NULL)
ON CONFLICT(provider_id) DO NOTHING;
