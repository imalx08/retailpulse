"""All analysis SQL. {w} is a WHERE clause built only from fixed, parameterised conditions."""
BASE = """WITH f AS (SELECT * FROM orders {w}), d AS (SELECT * FROM f WHERE status='Completed'),
 c AS (SELECT * FROM d WHERE customer_id IS NOT NULL) """
NET = "SUM(CASE WHEN status='Completed' THEN amount ELSE -amount END)"

KPI = BASE + """SELECT COALESCE(SUM(CASE WHEN status='Completed' THEN amount END),0) gross,
 COALESCE(SUM(CASE WHEN status='Cancelled' THEN amount END),0) cancelled,
 COALESCE(""" + NET + """,0) net, COALESCE(SUM(status='Completed'),0) orders,
 COALESCE(AVG(CASE WHEN status='Completed' THEN amount END),0) aov,
 COUNT(DISTINCT CASE WHEN status='Completed' THEN customer_id END) customers,
 (SELECT 100.0*AVG(n>1) FROM (SELECT COUNT(*) n FROM orders WHERE status='Completed'
   AND customer_id IN (SELECT customer_id FROM c) GROUP BY customer_id)) repeat_rate,
 100.0*AVG(status='Cancelled') cancel_rate FROM f"""
MONTHLY = BASE + "SELECT substr(order_date,1,7) month, " + NET + " net, 100.0*AVG(status='Cancelled') cancel_rate FROM f GROUP BY 1 ORDER BY 1"
COUNTRY = BASE + "SELECT country, " + NET + " net FROM f GROUP BY 1 ORDER BY 2 DESC"
WEEKDAY = BASE + "SELECT CAST(strftime('%w',order_date) AS INT) day, COUNT(*) orders FROM d GROUP BY 1 ORDER BY 1"
PRODUCTS = BASE + """SELECT p.name product, SUM(CASE WHEN f.status='Completed' THEN i.qty ELSE -i.qty END) units,
 SUM(CASE WHEN f.status='Completed' THEN i.amount ELSE -i.amount END) net
 FROM f JOIN order_items i USING(order_id) JOIN products p USING(product_id)
 GROUP BY i.product_id ORDER BY net DESC LIMIT 10"""
# RFM: quintile scores with window functions; monetary is completed sales minus cancellations
RFM = BASE + """, r AS (SELECT customer_id, MIN(country) country,
   CAST(julianday((SELECT MAX(order_date) FROM c))-julianday(MAX(CASE WHEN status='Completed' THEN order_date END)) AS INT) recency,
   SUM(status='Completed') frequency, ROUND(""" + NET + """,2) monetary
   FROM f WHERE customer_id IS NOT NULL GROUP BY customer_id HAVING frequency>0 AND monetary>0),
 s AS (SELECT *, NTILE(5) OVER(ORDER BY recency DESC, customer_id) rs,
   NTILE(5) OVER(ORDER BY monetary, customer_id) ms FROM r)
 SELECT customer_id, country, recency, frequency, monetary, CASE
   WHEN rs>=4 AND frequency>=4 AND ms>=4 THEN 'Champions'
   WHEN rs>=3 AND frequency>=3 THEN 'Loyal'
   WHEN rs>=4 THEN 'New or promising'
   WHEN rs<=2 AND (frequency>=3 OR ms>=4) THEN 'At risk'
   WHEN rs<=2 THEN 'Lost' ELSE 'Needs attention' END segment FROM s ORDER BY monetary DESC"""
# Cohort retention: share of each first-purchase month still buying N months later
COHORT = BASE + """, a AS (SELECT DISTINCT customer_id, substr(order_date,1,7) m,
   CAST(substr(order_date,1,4) AS INT)*12+CAST(substr(order_date,6,2) AS INT) n FROM c),
 first AS (SELECT customer_id, MIN(n) f, MIN(m) cohort FROM a GROUP BY 1)
 SELECT cohort, n-f month_no, COUNT(*) active, (SELECT MAX(n) FROM a)-f observable
 FROM a JOIN first USING(customer_id) WHERE n-f<=6 GROUP BY cohort, month_no ORDER BY cohort, month_no"""
