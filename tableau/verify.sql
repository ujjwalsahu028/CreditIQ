WITH scores AS (
 SELECT p, count(*) n, sum(y) d FROM evaluation GROUP BY p
), ranks AS (
 SELECT *, sum(d) OVER (ORDER BY p DESC) hits,
 sum(n) OVER (ORDER BY p DESC) seen,
 sum(n-d) OVER (ORDER BY p) - (n-d)*0.5 below
 FROM scores
)
SELECT count(*), sum(y), avg(p), avg((p-y)*(p-y)),
 sum(p < :t), sum(y*(p >= :t))*1.0/nullif(sum(p >= :t),0),
 sum(y*(p >= :t))*1.0/sum(y),
 (SELECT sum(d*below) FROM ranks)/sum(y)/sum(1-y),
 (SELECT sum(1.0*d*hits/seen) FROM ranks)/sum(y),
 sum(CASE WHEN p < :t THEN p ELSE 0 END)*:ead*:lgd
FROM evaluation
