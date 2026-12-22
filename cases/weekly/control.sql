-- Grain: one row per (snapshot, deal), one flag per (basis, stage).
-- No activity table can multiply a balance. Include zero contributions.
WITH corners AS (
  SELECT deal, period, basis,
         CASE WHEN included = 1 AND closing BETWEEN :lo AND :hi THEN cents ELSE 0 END AS value
  FROM positions JOIN definitions USING (stage)
), by_deal AS (
  SELECT deal,
    SUM(CASE WHEN period='previous' AND basis='old' THEN value ELSE 0 END) AS po,
    SUM(CASE WHEN period='previous' AND basis='new' THEN value ELSE 0 END) AS pn,
    SUM(CASE WHEN period='current'  AND basis='old' THEN value ELSE 0 END) AS co,
    SUM(CASE WHEN period='current'  AND basis='new' THEN value ELSE 0 END) AS cn
  FROM corners
  GROUP BY deal HAVING COUNT(*)=4
)
SELECT deal, po, pn, co, cn, co-po, cn-co, pn-po, cn-pn, (cn-co)-(pn-po)
FROM by_deal ORDER BY deal;
