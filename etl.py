"""ETL: simulate messy raw exports -> clean with pandas -> load into SQLite."""
import random, sqlite3
from datetime import date, timedelta
from pathlib import Path
import pandas as pd

random.seed(42)
CITIES = ["Hyderabad", "Vijayawada", "Bengaluru", "Chennai", "Mumbai", "Delhi"]
CATS = {"Electronics": (900, 6000), "Fashion": (300, 2500), "Home": (250, 3000),
        "Grocery": (60, 800), "Beauty": (150, 1500)}

NAMES = {
 "Electronics": "Earbuds,Smartwatch,Power bank,Speaker,Keyboard,Mouse,Webcam,Router,Charger,Monitor",
 "Fashion": "Kurta,Jeans,T-shirt,Saree,Sneakers,Jacket,Backpack,Sunglasses,Sandals,Shirt",
 "Home": "Mixer grinder,Bedsheet,Pressure cooker,Table lamp,Curtains,Water purifier,Wall clock,Cookware set,Storage box,Fan",
 "Grocery": "Basmati rice,Coffee,Dry fruits,Cooking oil,Tea,Honey,Atta,Spice box,Oats,Ghee",
 "Beauty": "Face wash,Sunscreen,Shampoo,Perfume,Lipstick,Trimmer,Body lotion,Serum,Hair oil,Kajal"}

def make_raw():
    prods = []
    for i in range(1, 51):
        cat = list(CATS)[i % 5]
        price = random.randint(*CATS[cat])
        n = NAMES[cat].split(",")[(i - 1) // 5]
        prods.append((i, n, cat, price, round(price * random.uniform(.55, .82), 2)))
    custs = [(i, random.choice(CITIES)) for i in range(1, 1201)]
    start, end, orders, items = date(2025, 1, 1), date(2026, 11, 30), [], []
    for cid, _ in custs:
        first = start + timedelta(random.randint(0, 690))
        d, loyal = first, random.random()
        while d <= end:
            days = random.choices(range(1, 11), [8, 18, 22, 18, 12, 8, 5, 4, 3, 2])[0]
            r = random.random()
            ret = .05 + max(0, days - 4) * .035   # simulated effect: slow delivery -> more returns
            status = "Cancelled" if r < .04 else "Returned" if r < .04 + ret else "Delivered"
            oid = len(orders) + 1
            orders.append((oid, cid, d.isoformat(), status, None if status == "Cancelled" else days))
            for p in random.sample(prods, random.choices([1, 2, 3], [70, 22, 8])[0]):
                items.append((oid, p[0], random.choice([1, 1, 1, 2, 3]), random.choice([0, 0, 5, 10, 15])))
            if random.random() > .35 + loyal * .55: break
            d += timedelta(random.randint(12, 100))
    o = pd.DataFrame(orders, columns="order_id customer_id order_date status delivery_days".split())
    i = pd.DataFrame(items, columns="order_id product_id qty discount_pct".split())
    c = pd.DataFrame(custs, columns=["customer_id", "city"])
    # inject real-world mess: bad casing/spaces, missing values, duplicates, impossible quantities
    for x in c.sample(150, random_state=1).index: c.loc[x, "city"] = f"  {c.city[x].upper()} "
    i.loc[i.sample(120, random_state=2).index, "discount_pct"] = None
    i.loc[i.sample(25, random_state=3).index, "qty"] = -1
    o = pd.concat([o, o.sample(80, random_state=4)], ignore_index=True)
    p = pd.DataFrame(prods, columns="product_id name category price cost".split())
    return c, p, o, i

def clean(c, o, i):
    report = {"raw_orders": len(o), "duplicates_removed": int(o.duplicated("order_id").sum()),
              "city_names_fixed": int((c.city != c.city.str.strip().str.title()).sum())}
    c = c.assign(city=c.city.str.strip().str.title())
    report["invalid_qty_dropped"] = int((i.qty <= 0).sum())
    i = i[i.qty > 0]
    report["missing_discounts_filled"] = int(i.discount_pct.isna().sum())
    i = i.fillna({"discount_pct": 0})
    o = o.drop_duplicates("order_id")
    o = o[o.order_id.isin(i.order_id)]   # drop orders left with no valid item
    report["clean_orders"] = len(o)
    return c, o, i, report

SCHEMA = """
CREATE TABLE customers(customer_id INTEGER PRIMARY KEY, city TEXT NOT NULL);
CREATE TABLE products(product_id INTEGER PRIMARY KEY, name TEXT, category TEXT, price REAL, cost REAL);
CREATE TABLE orders(order_id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers,
  order_date TEXT, status TEXT, delivery_days INTEGER);
CREATE TABLE order_items(order_id INTEGER REFERENCES orders, product_id INTEGER REFERENCES products,
  qty INTEGER CHECK(qty>0), discount_pct REAL, PRIMARY KEY(order_id, product_id));
CREATE TABLE quality(metric TEXT, value INTEGER);
CREATE INDEX ix_date ON orders(order_date);
CREATE INDEX ix_cust ON orders(customer_id);
CREATE VIEW sales AS SELECT o.*, i.product_id, i.qty, c.city, p.name product, p.category,
  i.qty*p.price*(1-i.discount_pct/100.0) revenue,
  i.qty*(p.price*(1-i.discount_pct/100.0)-p.cost) profit
  FROM order_items i JOIN orders o USING(order_id) JOIN customers c USING(customer_id) JOIN products p USING(product_id);
"""

HERE = Path(__file__).parent

def build(path=HERE / "retail.db"):
    c, p, o, i = make_raw()
    c.to_csv(HERE / "raw_customers.csv", index=False); o.to_csv(HERE / "raw_orders.csv", index=False); i.to_csv(HERE / "raw_order_items.csv", index=False)
    c, o, i, report = clean(c, o, i)
    with sqlite3.connect(path) as db:
        db.executescript("DROP VIEW IF EXISTS sales;DROP TABLE IF EXISTS order_items;DROP TABLE IF EXISTS orders;DROP TABLE IF EXISTS customers;"
                         "DROP TABLE IF EXISTS products;DROP TABLE IF EXISTS quality;" + SCHEMA)
        for name, df in (("customers", c), ("products", p), ("orders", o), ("order_items", i)):
            df.to_sql(name, db, if_exists="append", index=False)
        db.executemany("INSERT INTO quality VALUES(?,?)", report.items())
    print(report)

if __name__ == "__main__":
    build()
