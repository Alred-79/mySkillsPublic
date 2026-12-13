-- Daily usage rollup for the analytics dashboard. Runs every morning against BigQuery.
-- `events` is partitioned by DATE(event_ts) and clustered by merchant_id.

SELECT *
FROM `shopfeed.analytics.events`
WHERE merchant_id IN (SELECT merchant_id FROM `shopfeed.analytics.active_merchants`);

-- Weekly revenue by merchant, run on demand:
-- SELECT merchant_id, SUM(amount) AS revenue
-- FROM `shopfeed.analytics.events`
-- WHERE DATE(event_ts) BETWEEN CURRENT_DATE() - 7 AND CURRENT_DATE()
-- GROUP BY merchant_id;
