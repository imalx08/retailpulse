
"""Flask backend. Run: python etl.py && python app.py"""
import csv, io, os, sqlite3
from datetime import date, timedelta
from flask import Flask, Response, jsonify, render_template, request, abort
import queries as Q

app = Flask(__name__)
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "retail.db")
if not os.path.exists(DB):
    import etl
    etl.build()

def run(sql, params=()):
    db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    try: return [dict(r) for r in db.execute(sql, params)]
    finally: db.close()

def where(dates=True):
    conds, params = [], []
    for key, cond in (("city", "city=?"), ("category", "category=?"), ("start", "order_date>=?"), ("end", "order_date<=?")):
        v = request.args.get(key)
        if not v or (not dates and key in ("start", "end")): continue
        if key in ("start", "end"):
            try: date.fromisoformat(v)
            except ValueError: abort(400, "Dates must be YYYY-MM-DD")
        conds.append(cond); params.append(v)
    return ("WHERE " + " AND ".join(conds)) if conds else "", params

@app.get("/")
def home(): return render_template("index.html")

@app.get("/api/meta")
def meta():
    return jsonify(cities=[r["city"] for r in run("SELECT DISTINCT city FROM customers ORDER BY 1")],
        categories=[r["category"] for r in run("SELECT DISTINCT category FROM products ORDER BY 1")],
        range=run("SELECT MIN(order_date) start, MAX(order_date) end FROM orders")[0],
        quality={r["metric"]: r["value"] for r in run("SELECT * FROM quality")})

def previous_kpi(w, p):
    """KPIs for the equally long period just before the From date, if the data covers it."""
    start = request.args.get("start")
    if not start: return None
    span = run("SELECT MIN(order_date) a, MAX(order_date) b FROM orders")[0]
    s = date.fromisoformat(start)
    e = date.fromisoformat(request.args.get("end") or span["b"])
    ps = s - (e - s) - timedelta(1)
    if e < s or ps.isoformat() < span["a"]: return None
    args = [v for v in p if v not in (start, request.args.get("end"))]
    cw, _ = where(dates=False)
    w2 = (cw + " AND " if cw else "WHERE ") + "order_date>=? AND order_date<?"
    return run(Q.KPI.format(w=w2), args + [ps.isoformat(), start])[0]

@app.get("/api/dashboard")
def dashboard():
    w, p = where()
    q = lambda sql: run(sql.format(w=w), p)
    # Cohorts need full history, or returning buyers look new. Dates only pick which cohorts to show.
    cw, cp = where(dates=False)
    start, end = request.args.get("start", "")[:7], request.args.get("end", "")[:7] or "9999-12"
    cohort = [r for r in run(Q.COHORT.format(w=cw), cp) if start <= r["cohort"] <= end]
    segments = {}
    for r in q(Q.RFM):
        s = segments.setdefault(r["segment"], {"segment": r["segment"], "customers": 0, "revenue": 0})
        s["customers"] += 1; s["revenue"] += r["monetary"]
    return jsonify(previous=previous_kpi(w, p), kpi=q(Q.KPI)[0], monthly=q(Q.MONTHLY), category=q(Q.CATEGORY), city=q(Q.CITY),
        delivery=q(Q.DELIVERY), products=q(Q.PRODUCTS), cohort=cohort,
        segments=sorted(segments.values(), key=lambda s: -s["revenue"]))

@app.get("/api/export")
def export():
    w, p = where()
    seg = request.args.get("segment")
    rows = [r for r in run(Q.RFM.format(w=w), p) if not seg or r["segment"] == seg]
    out = io.StringIO()
    writer = csv.DictWriter(out, "customer_id city recency frequency monetary segment".split())
    writer.writeheader(); writer.writerows(rows)
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=customer_segments.csv"})

if __name__ == "__main__":
    app.run(port=5000)
