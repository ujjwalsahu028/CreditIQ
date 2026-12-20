-- outcome
SELECT outcome, count(*) AS clients, sum(outcome) AS events, avg(outcome) AS rate,
 avg(limit_bal) AS mean_limit, avg(utilization) AS mean_utilization
FROM clients GROUP BY outcome ORDER BY outcome;
-- status
SELECT status, count(*) AS clients, sum(outcome) AS events, avg(outcome) AS rate,
 avg(limit_bal) AS mean_limit, avg(utilization) AS mean_utilization
FROM clients GROUP BY status ORDER BY status;
-- late_months
SELECT late_months, count(*) AS clients, sum(outcome) AS events, avg(outcome) AS rate,
 avg(limit_bal) AS mean_limit, avg(utilization) AS mean_utilization
FROM clients GROUP BY late_months ORDER BY late_months;
-- util_band
SELECT util_band, count(*) AS clients, sum(outcome) AS events, avg(outcome) AS rate,
 avg(limit_bal) AS mean_limit, avg(utilization) AS mean_utilization
FROM clients GROUP BY util_band ORDER BY util_band;
-- limit_band
SELECT limit_band, count(*) AS clients, sum(outcome) AS events, avg(outcome) AS rate,
 avg(limit_bal) AS mean_limit, avg(utilization) AS mean_utilization
FROM clients GROUP BY limit_band ORDER BY limit_band;
-- payment_band
SELECT payment_band, count(*) AS clients, sum(outcome) AS events, avg(outcome) AS rate,
 avg(limit_bal) AS mean_limit, avg(utilization) AS mean_utilization
FROM clients GROUP BY payment_band ORDER BY payment_band;
-- worst
SELECT worst, count(*) AS clients, sum(outcome) AS events, avg(outcome) AS rate,
 avg(limit_bal) AS mean_limit, avg(utilization) AS mean_utilization
FROM clients GROUP BY worst ORDER BY worst;
-- balance_sign
SELECT balance_sign, count(*) AS clients, sum(outcome) AS events, avg(outcome) AS rate,
 avg(limit_bal) AS mean_limit, avg(utilization) AS mean_utilization
FROM clients GROUP BY balance_sign ORDER BY balance_sign;
-- late_recent
SELECT late_recent, count(*) AS clients, sum(outcome) AS events, avg(outcome) AS rate,
 avg(limit_bal) AS mean_limit, avg(utilization) AS mean_utilization
FROM clients GROUP BY late_recent ORDER BY late_recent;
-- severe
SELECT severe, count(*) AS clients, sum(outcome) AS events, avg(outcome) AS rate,
 avg(limit_bal) AS mean_limit, avg(utilization) AS mean_utilization
FROM clients GROUP BY severe ORDER BY severe;
-- over_limit
SELECT over_limit, count(*) AS clients, sum(outcome) AS events, avg(outcome) AS rate,
 avg(limit_bal) AS mean_limit, avg(utilization) AS mean_utilization
FROM clients GROUP BY over_limit ORDER BY over_limit;
-- active_payments
SELECT active_payments, count(*) AS clients, sum(outcome) AS events, avg(outcome) AS rate,
 avg(limit_bal) AS mean_limit, avg(utilization) AS mean_utilization
FROM clients GROUP BY active_payments ORDER BY active_payments;
