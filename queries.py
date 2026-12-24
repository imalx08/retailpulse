"""All analysis SQL. {w} is a WHERE clause built only from fixed, parameterised conditions."""
BASE = """WITH f AS (SELECT * FROM sales {w}),
 o AS (SELECT order_id, customer_id, city, order_date, status, delivery_days, SUM(revenue) revenue, SUM(profit) profit
   FROM f GROUP BY order_id),
 d AS (SELECT * FROM o WHERE status='Delivered'), l AS (SELECT * FROM f WHERE status='Delivered') """

KPI = BASE + """SELECT COALESCE(SUM(revenue),0) revenue, COALESCE(SUM(profit),0) profit, COUNT(*) orders,
 COALESCE(AVG(revenue),0) aov, COUNT(DISTINCT customer_id) customers,
 (SELECT 100.0*AVG(n>1) FROM (SELECT COUNT(DISTINCT order_id) n FROM orders WHERE status='Delivered'
   AND customer_id IN (SELECT customer_id FROM d) GROUP BY customer_id)) repeat_rate,
 (SELECT 100.0*SUM(status='Returned')/NULLIF(SUM(status!='Cancelled'),0) FROM o) return_rate FROM d"""

MONTHLY = BASE + "SELECT substr(order_date,1,7) month, SUM(revenue) revenue, SUM(profit) profit FROM d GROUP BY 1 ORDER BY 1"
CATEGORY = BASE + "SELECT category, SUM(revenue) revenue, 100.0*SUM(profit)/SUM(revenue) margin FROM l GROUP BY 1 ORDER BY 2 DESC"
CITY = BASE + "SELECT city, SUM(revenue) revenue FROM d GROUP BY 1 ORDER BY 2 DESC"
DELIVERY = BASE + """SELECT delivery_days days, 100.0*AVG(status='Returned') return_rate, COUNT(*) orders
 FROM o WHERE status!='Cancelled' GROUP BY 1 ORDER BY 1"""
PRODUCTS = BASE + """SELECT product, category, SUM(qty) units, SUM(revenue) revenue,
 100.0*SUM(profit)/SUM(revenue) margin FROM l GROUP BY product_id ORDER BY revenue DESC LIMIT 8"""

# RFM: quintile scores with window functions, recency measured from the latest order in the filter
RFM = BASE + """, r AS (SELECT customer_id, city, CAST(julianday((SELECT MAX(order_date) FROM d))-julianday(MAX(order_date)) AS INT) recency,
   COUNT(*) frequency, ROUND(SUM(revenue),2) monetary FROM d GROUP BY customer_id),
 s AS (SELECT *, NTILE(5) OVER(ORDER BY recency DESC, customer_id) rs,
   NTILE(5) OVER(ORDER BY monetary, customer_id) ms FROM r)
 SELECT customer_id, city, recency, frequency, monetary, CASE
   WHEN rs>=4 AND frequency>=4 AND ms>=4 THEN 'Champions'
   WHEN rs>=3 AND frequency>=3 THEN 'Loyal'
   WHEN rs>=4 THEN 'New or promising'
   WHEN rs<=2 AND (frequency>=3 OR ms>=4) THEN 'At risk'
   WHEN rs<=2 THEN 'Lost' ELSE 'Needs attention' END segment FROM s ORDER BY monetary DESC"""

# Cohort retention: % of each first-purchase month still buying N months later
COHORT = BASE + """, a AS (SELECT DISTINCT customer_id, substr(order_date,1,7) m,
   CAST(substr(order_date,1,4) AS INT)*12+CAST(substr(order_date,6,2) AS INT) n FROM d),
 first AS (SELECT customer_id, MIN(n) f, MIN(m) cohort FROM a GROUP BY 1)
 SELECT cohort, n-f month_no, COUNT(*) active, (SELECT MAX(n) FROM a)-f observable
 FROM a JOIN first USING(customer_id) WHERE n-f<=6 GROUP BY cohort, month_no ORDER BY cohort, month_no"""
