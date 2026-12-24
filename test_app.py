import csv, io, sqlite3
from app import app, run
c = app.test_client()

def test_totals_reconcile():
    d = c.get("/api/dashboard").json
    total = d["kpi"]["revenue"]
    for key in ("monthly", "category", "city", "segments"):
        assert abs(sum(r["revenue"] for r in d[key]) - total) < 1, key
    assert sum(s["customers"] for s in d["segments"]) == d["kpi"]["customers"]

def test_filters_and_empty():
    d = c.get("/api/dashboard?city=Chennai&category=Home").json
    assert [r["city"] for r in d["city"]] == ["Chennai"]
    empty = c.get("/api/dashboard?start=2030-01-01")
    assert empty.status_code == 200 and empty.json["kpi"]["orders"] == 0

def test_bad_input():
    assert c.get("/api/dashboard?start=abc").status_code == 400
    assert c.get("/api/dashboard?city=x' OR '1'='1").json["kpi"]["orders"] == 0

def test_export():
    rows = list(csv.DictReader(io.StringIO(c.get("/api/export?segment=Loyal").text)))
    assert rows and all(r["segment"] == "Loyal" for r in rows)

def test_cohort_bounds():
    assert all(r["month_no"] <= r["observable"] for r in c.get("/api/dashboard").json["cohort"])

def test_date_filter_keeps_true_cohorts():
    full = c.get("/api/dashboard").json["cohort"]
    june = c.get("/api/dashboard?start=2026-06-01").json["cohort"]
    assert june == [r for r in full if r["cohort"] >= "2026-06"]

def test_previous_period_and_cancelled():
    assert c.get("/api/dashboard").json["previous"] is None
    assert c.get("/api/dashboard?start=2026-06-01&city=Delhi").json["previous"]["orders"] > 0
    assert run("SELECT COUNT(*) n FROM orders WHERE status='Cancelled' AND delivery_days IS NOT NULL")[0]["n"] == 0
