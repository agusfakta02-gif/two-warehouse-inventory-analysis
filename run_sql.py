"""Load the CSV files into SQLite and run analysis.sql."""
import sqlite3
from pathlib import Path
import pandas as pd

HERE = Path(__file__).parent

def connect():
    con = sqlite3.connect(":memory:")
    for t in ("products", "monthly_sales", "stock_on_hand"):
        pd.read_csv(HERE / "data" / f"{t}.csv").to_sql(t, con, index=False)
    con.executescript((HERE / "analysis.sql").read_text())
    return con

if __name__ == "__main__":
    con = connect()
    q = lambda s: print(pd.read_sql(s, con).to_string(index=False), "\n")
    q("SELECT warehouse, SUM(stock_value) stock_value, SUM(excess_units*unit_cost) excess_value FROM inventory GROUP BY 1")
    q("SELECT warehouse, status, COUNT(*) items FROM inventory GROUP BY 1,2")
    q("SELECT abc_class, COUNT(*) products, SUM(revenue) revenue FROM abc GROUP BY 1")
    q("SELECT *, transfer_units*unit_cost value FROM transfers ORDER BY value DESC")
    q("SELECT product_name, warehouse, abc_class, ROUND(months_cover,1) cover, excess_units*unit_cost excess_value FROM inventory ORDER BY 5 DESC LIMIT 10")
