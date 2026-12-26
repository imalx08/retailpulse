"""ETL: UCI Online Retail (Excel) -> cleaned SQLite database, stored compressed.
Usage: python etl.py "path/to/Online Retail.xlsx" """
import gzip, shutil, sqlite3, sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).parent
DB, PACKED = HERE / "retail.db", HERE / "data" / "retail.db.gz"

def clean(df):
    q = {"raw_rows": len(df), "duplicate_rows": int(df.duplicated().sum())}
    df = df.drop_duplicates()
    fee = ~df.StockCode.str.match(r"^\d{5}")          # postage, bank charges, manual entries
    q["non_product_rows"] = int(fee.sum()); df = df[~fee]
    bad = (df.UnitPrice <= 0) | ((df.Quantity < 0) & ~df.InvoiceNo.str.startswith("C"))
    q["invalid_price_or_adjustment_rows"] = int(bad.sum()); df = df[~bad]
    q["rows_without_customer_id"] = int(df.CustomerID.isna().sum())   # kept: still real sales
    q["clean_rows"] = len(df)
    df = df.assign(status=df.InvoiceNo.str.startswith("C").map({True: "Cancelled", False: "Completed"}),
                   qty=df.Quantity.abs(), amount=df.Quantity.abs() * df.UnitPrice,
                   order_date=df.InvoiceDate.dt.strftime("%Y-%m-%d"))
    return df, q

def build(xlsx):
    df, q = clean(pd.read_excel(xlsx, dtype={"InvoiceNo": str, "StockCode": str}))
    orders = df.groupby("InvoiceNo", as_index=False).agg(customer_id=("CustomerID", "first"),
        country=("Country", "first"), order_date=("order_date", "first"),
        status=("status", "first"), amount=("amount", "sum")).rename(columns={"InvoiceNo": "order_id"})
    orders["customer_id"] = orders.customer_id.astype("Int64")
    items = df.groupby(["InvoiceNo", "StockCode"], as_index=False).agg(qty=("qty", "sum"), amount=("amount", "sum"))
    items.columns = ["order_id", "product_id", "qty", "amount"]
    products = df.groupby("StockCode", as_index=False).Description.first()
    products.columns = ["product_id", "name"]
    DB.unlink(missing_ok=True)
    db = sqlite3.connect(DB)
    db.executescript("""
      CREATE TABLE orders(order_id TEXT PRIMARY KEY, customer_id INTEGER, country TEXT, order_date TEXT, status TEXT, amount REAL);
      CREATE TABLE products(product_id TEXT PRIMARY KEY, name TEXT);
      CREATE TABLE order_items(order_id TEXT REFERENCES orders, product_id TEXT REFERENCES products, qty INTEGER, amount REAL);
      CREATE TABLE quality(metric TEXT, value INTEGER);""")
    for name, t in (("orders", orders), ("products", products), ("order_items", items)):
        t.to_sql(name, db, if_exists="append", index=False)
    db.executemany("INSERT INTO quality VALUES(?,?)", q.items())
    db.commit(); db.execute("VACUUM"); db.close()
    PACKED.parent.mkdir(exist_ok=True)
    with open(DB, "rb") as a, gzip.open(PACKED, "wb") as b: shutil.copyfileobj(a, b)
    print(q)

def ensure_db():
    """Unpack the committed database, so the app runs without the Excel file."""
    if not DB.exists():
        with gzip.open(PACKED, "rb") as a, open(DB, "wb") as b: shutil.copyfileobj(a, b)

if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else HERE / "Online Retail.xlsx")
