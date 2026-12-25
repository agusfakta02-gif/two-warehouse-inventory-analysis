-- Two-warehouse inventory analysis (SQLite). All data is simulated.
-- Business rules: stock should sell out within 2 months; below 0.5 month is a stock-out risk.
-- Snapshot: end of November 2026.

-- 1. Rules in one place, so they can be changed without touching the queries
DROP VIEW IF EXISTS rules;
CREATE VIEW rules AS
SELECT 2.0 AS max_cover, 0.5 AS min_cover, 0.80 AS a_cut, 0.95 AS b_cut;

-- 2. ABC class: A = products that make up the first 80% of revenue, B = next 15%, C = the rest
DROP VIEW IF EXISTS abc;
CREATE VIEW abc AS
WITH rev AS (
    SELECT p.sku, SUM(s.units_sold * p.unit_price) AS revenue
    FROM products p JOIN monthly_sales s ON s.sku = p.sku
    GROUP BY p.sku
), ranked AS (
    SELECT sku, revenue,
           (SUM(revenue) OVER (ORDER BY revenue DESC) - revenue) * 1.0
             / SUM(revenue) OVER () AS share_before
    FROM rev
)
SELECT sku, revenue,
       CASE WHEN share_before < (SELECT a_cut FROM rules) THEN 'A'
            WHEN share_before < (SELECT b_cut FROM rules) THEN 'B'
            ELSE 'C' END AS abc_class
FROM ranked;

-- 3. Months of cover, status and excess for each product in each warehouse
DROP VIEW IF EXISTS inventory;
CREATE VIEW inventory AS
WITH demand AS (
    SELECT sku, warehouse, SUM(units_sold) / 3.0 AS avg_units
    FROM monthly_sales
    WHERE month >= '2026-09'            -- last 3 months
    GROUP BY sku, warehouse
)
SELECT k.sku, p.product_name, p.category, a.abc_class, k.warehouse,
       k.units_on_hand, d.avg_units, p.unit_cost,
       k.units_on_hand * p.unit_cost AS stock_value,
       k.units_on_hand / NULLIF(d.avg_units, 0) AS months_cover,
       CASE WHEN k.units_on_hand > r.max_cover * d.avg_units THEN 'Overstock'
            WHEN k.units_on_hand < r.min_cover * d.avg_units THEN 'Low stock'
            ELSE 'Healthy' END AS status,
       CAST(MAX(0, k.units_on_hand - r.max_cover * d.avg_units) AS INTEGER) AS excess_units
FROM stock_on_hand k
JOIN products p ON p.sku = k.sku
JOIN abc a      ON a.sku = k.sku
JOIN demand d   ON d.sku = k.sku AND d.warehouse = k.warehouse
CROSS JOIN rules r;

-- 4. Transfers: move excess to the other warehouse when it is low, up to 2 months of cover there
DROP VIEW IF EXISTS transfers;
CREATE VIEW transfers AS
SELECT f.sku, f.product_name, f.abc_class,
       f.warehouse AS from_wh, t.warehouse AS to_wh,
       MIN(f.excess_units,
           CAST(r.max_cover * t.avg_units - t.units_on_hand AS INTEGER)) AS transfer_units,
       f.unit_cost
FROM inventory f
JOIN inventory t ON t.sku = f.sku AND t.warehouse <> f.warehouse
CROSS JOIN rules r
WHERE f.status = 'Overstock' AND t.status = 'Low stock';

-- 5. Example questions
-- How much money is tied up above the 2-month limit, per warehouse?
SELECT warehouse, SUM(stock_value) AS stock_value,
       SUM(excess_units * unit_cost) AS excess_value
FROM inventory GROUP BY warehouse;

-- Which transfers should happen first?
SELECT *, transfer_units * unit_cost AS transfer_value
FROM transfers ORDER BY transfer_value DESC;
