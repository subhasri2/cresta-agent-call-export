-- Per-agent call duration metrics for a single UTC calendar day.
-- Parameters: start_ts (inclusive), end_ts (exclusive)

SELECT
    agent_id,
    avg(call_duration_sec) AS avg_call_duration_sec,
    quantile(0.9)(call_duration_sec) AS p90_call_duration_sec,
    count() AS call_count
FROM conversations
WHERE call_start >= {start_ts:DateTime}
  AND call_start < {end_ts:DateTime}
GROUP BY agent_id
ORDER BY agent_id;
