# Two-Warehouse Inventory Analysis

**Which stock ties up cash, and which shortages can be fixed without buying more?**

> All data in this project is simulated. Product names, prices and volumes are fictional.

## Business problem
A distributor keeps 52 products in two warehouses. Its rule is that stock should sell out within two months. Some items pile up in one warehouse while the other is about to run out of the same item.

## Data
- 12 months of sales, December 2025 to November 2026 (1,248 rows)
- Stock on hand for 104 product lines (one product in one warehouse) at the end of November 2026
- Unit cost and selling price per product

## Method
1. Ranked products by revenue (ABC analysis).
2. Calculated months of cover: stock divided by average monthly sales over the last three months.
3. Flagged lines above 2 months as overstock and below 0.5 month as low stock.
4. Matched overstock in one warehouse with low stock of the same product in the other.

The SQL result and the Excel formulas were built separately and agree on all 104 lines.

## Findings
- **IDR 394 million, 31% of stock value, sits above the two-month limit.**
- Ten product lines hold 76% of that excess. Batteries lead the list.
- 17 lines are low on stock. Ten of them can be refilled from the other warehouse.

![Top excess stock](charts/top_excess.png)
![Effect of transfers](charts/transfers.png)

## Recommendations
1. Make the ten transfers first. They use IDR 104 million of excess stock.
2. Pause orders for the ten largest excess lines until cover is back under two months.
3. Reorder the seven low-stock lines that the other warehouse cannot supply.

## Limits
Demand is a three-month average, so upcoming seasonal peaks are not included. Transfer cost, supplier lead time and minimum order sizes are also left out. A demand forecast is the next step.

## Files
| File | Purpose |
|---|---|
| `inventory_analysis.xlsx` | Workbook with live formulas; change the limits on the Rules sheet |
| `analysis.sql` | ABC, cover and transfer queries (SQLite) |
| `run_sql.py` | Loads the data and runs the queries |
| `generate_data.py` | Creates the simulated data |
| `build_workbook.py`, `make_charts.py` | Build the workbook and charts |

**Tools:** SQL, Excel, Python (pandas, matplotlib)
