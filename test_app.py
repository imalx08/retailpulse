import csv, io
from app import app, run
c = app.test_client()
get = lambda q="": c.get("/api/dashboard" + q).json

def test_totals_reconcile():
    d = get(); net = d["kpi"]["net"]
    assert abs(d["kpi"]["gross"] - d["kpi"]["cancelled"] - net) < 1
    for key in ("monthly", "country"):
        assert abs(sum(r["net"] for r in d[key]) - net) < 1, key
    assert sum(r["orders"] for r in d["weekday"]) == d["kpi"]["orders"]

def test_filters_and_empty():
    assert [r["country"] for r in get("?country=France")["country"]] == ["France"]
    assert get("?start=2030-01-01")["kpi"]["orders"] == 0

def test_bad_input():
    assert c.get("/api/dashboard?start=abc").status_code == 400
    assert get("?country=x' OR '1'='1")["kpi"]["orders"] == 0

def test_export():
    rows = list(csv.DictReader(io.StringIO(c.get("/api/export?segment=Loyal").text)))
    assert rows and all(r["segment"] == "Loyal" for r in rows)

def test_cohorts_and_previous_period():
    assert get("?start=2011-06-01")["cohort"] == [r for r in get()["cohort"] if r["cohort"] >= "2011-06"]
    assert get()["previous"] is None and get("?start=2011-09-01")["previous"]["orders"] > 0
