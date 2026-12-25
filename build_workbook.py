"""Build the Excel workbook. Results are live formulas driven by the Rules sheet."""
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from run_sql import connect

HERE = Path(__file__).parent
prod = pd.read_csv(HERE/"data/products.csv"); sales = pd.read_csv(HERE/"data/monthly_sales.csv")
stock = pd.read_csv(HERE/"data/stock_on_hand.csv")
moves = pd.read_sql("SELECT *, transfer_units*unit_cost v FROM transfers ORDER BY v DESC", connect())
wb = Workbook()
F = lambda **k: Font(name="Arial", size=k.pop("size", 10), **k)
HEAD = PatternFill("solid", fgColor="1F3A5F"); INPUT = PatternFill("solid", fgColor="FFF9D6")
line = Border(bottom=Side(style="thin", color="D9D9D9"))
IDR = '#,##0;(#,##0);"-"'; INT = '#,##0;(#,##0);"-"'

def header(ws, r, names, c0=1):
    for i, n in enumerate(names):
        c = ws.cell(r, c0+i, n); c.font = F(bold=True, color="FFFFFF"); c.fill = HEAD
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="left" if i == 0 else "center")
    ws.row_dimensions[r].height = 32

def put(ws, r, vals, fmts=None, bold=False, c0=1):
    for i, v in enumerate(vals):
        c = ws.cell(r, c0+i, v); c.font = F(bold=bold); c.border = line
        if fmts and fmts[i]: c.number_format = fmts[i]

def widths(ws, ws_): 
    for i, w in enumerate(ws_, 1): ws.column_dimensions[L(i)].width = w

S = wb.active; S.title = "Summary"
R = wb.create_sheet("Rules"); I = wb.create_sheet("Inventory"); T = wb.create_sheet("Transfers")
A = wb.create_sheet("ABC"); D = wb.create_sheet("Sales Data")
for ws in wb: ws.sheet_view.showGridLines = False

# Rules
R["A1"] = "Rules and assumptions"; R["A1"].font = F(bold=True, size=14)
R["A2"] = "Change the yellow cells; every other sheet recalculates."; R["A2"].font = F(color="666666")
header(R, 4, ["Rule", "Value", "Meaning"])
for r, (a, b, c, f) in enumerate([
    ("Maximum months of cover", 2, "Stock should sell out within this time; anything above is excess", "0.0"),
    ("Minimum months of cover", .5, "Below this, the item is a stock-out risk (assumption)", "0.0"),
    ("A class limit", .8, "Products that make up the first 80% of revenue", "0%"),
    ("B class limit", .95, "Products up to 95% of revenue; the rest are C", "0%")], 5):
    put(R, r, [a, b, c], [None, f, None]); R.cell(r, 2).fill = INPUT; R.cell(r, 2).font = F(color="0000FF")
for r, t in enumerate(["All data is SIMULATED (generate_data.py). No real company, supplier or customer data is used.",
    "Snapshot: end of November 2026. Sales history: December 2025 to November 2026.",
    "Average monthly demand = mean of the last 3 months, so a coming seasonal peak is not reflected.",
    "Stock is valued at unit cost. Currency: Indonesian rupiah (IDR).",
    "Transfer cost, supplier lead time and minimum order quantities are not included."], 11):
    R.cell(r, 1, t).font = F()
widths(R, [30, 12, 70])

# Sales data (wide)
wide = sales.pivot(index=["sku", "warehouse"], columns="month", values="units_sold").reset_index()
months = list(wide.columns[2:]); header(D, 1, ["SKU", "Warehouse"]+months)
for r, row in enumerate(wide.itertuples(index=False), 2):
    put(D, r, list(row), [None, None]+[INT]*12)
nd = len(wide)+1; D.freeze_panes = "C2"; widths(D, [12, 12]+[10]*12)

# ABC
header(A, 1, ["SKU", "Product", "Category", "Unit cost (IDR)", "Unit price (IDR)", "Units sold, 12 mo", "Revenue, 12 mo (IDR)", "Revenue share before item", "ABC class"])
np_ = len(prod)+1
for r, p in enumerate(prod.itertuples(index=False), 2):
    put(A, r, [p.sku, p.product_name, p.category, p.unit_cost, p.unit_price,
        f"=SUMPRODUCT(('Sales Data'!$A$2:$A${nd}=A{r})*'Sales Data'!$C$2:$N${nd})", f"=E{r}*F{r}",
        f'=SUMIF($G$2:$G${np_},">"&G{r})/SUM($G$2:$G${np_})',
        f'=IF(H{r}<Rules!$B$7,"A",IF(H{r}<Rules!$B$8,"B","C"))'], [None]*3+[IDR, IDR, INT, IDR, "0.0%", None])
    A.cell(r, 9).alignment = Alignment(horizontal="center")
A.freeze_panes = "C2"; A.auto_filter.ref = f"A1:I{np_}"; widths(A, [11, 24, 13, 13, 13, 13, 18, 15, 9])

# Inventory
header(I, 1, ["SKU", "Product", "Category", "ABC", "Warehouse", "Units on hand", "Avg monthly units (3 mo)", "Months of cover",
              "Status", "Unit cost (IDR)", "Stock value (IDR)", "Excess units", "Excess value (IDR)", "Transfer out (units)", "Transfer value (IDR)"])
n = len(stock)+1
lk = lambda col, r: f"=INDEX(ABC!${col}$2:${col}${np_},MATCH(A{r},ABC!$A$2:$A${np_},0))"
for r, s in enumerate(stock.itertuples(index=False), 2):
    o = r+1 if s.warehouse == "WH-A" else r-1   # row of the same product in the other warehouse
    assert stock.sku[o-2] == s.sku
    put(I, r, [s.sku, lk("B", r), lk("C", r), lk("I", r), s.warehouse, s.units_on_hand,
        f"=(SUMIFS('Sales Data'!$L$2:$L${nd},'Sales Data'!$A$2:$A${nd},A{r},'Sales Data'!$B$2:$B${nd},E{r})"
        f"+SUMIFS('Sales Data'!$M$2:$M${nd},'Sales Data'!$A$2:$A${nd},A{r},'Sales Data'!$B$2:$B${nd},E{r})"
        f"+SUMIFS('Sales Data'!$N$2:$N${nd},'Sales Data'!$A$2:$A${nd},A{r},'Sales Data'!$B$2:$B${nd},E{r}))/3",
        f'=IF(G{r}=0,"n/a",F{r}/G{r})',
        f'=IF(F{r}>Rules!$B$5*G{r},"Overstock",IF(F{r}<Rules!$B$6*G{r},"Low stock","Healthy"))',
        lk("D", r), f"=F{r}*J{r}", f"=INT(MAX(0,F{r}-Rules!$B$5*G{r}))", f"=L{r}*J{r}",
        f'=IF(AND(I{r}="Overstock",I{o}="Low stock"),MIN(L{r},INT(Rules!$B$5*G{o}-F{o})),0)', f"=N{r}*J{r}"],
        [None]*5+[INT, "#,##0.0", "0.0", None, IDR, IDR, INT, IDR, INT, IDR])
for v, fg, bg in (("Overstock", "7A4A00", "FFE8CC"), ("Low stock", "8A1C1C", "FBD9D9")):
    I.conditional_formatting.add(f"I2:I{n}", CellIsRule(operator="equal", formula=[f'"{v}"'], font=Font(color=fg), fill=PatternFill("solid", bgColor=bg)))
I.freeze_panes = "C2"; I.auto_filter.ref = f"A1:O{n}"; widths(I, [11, 24, 13, 7, 12, 11, 14, 11, 12, 12, 17, 10, 16, 12, 16])

# Transfers
T["A1"] = "Suggested transfers between warehouses"; T["A1"].font = F(bold=True, size=14)
T["A2"] = "Largest value first, under the default rules. If you change the rules, filter 'Transfer out' > 0 on the Inventory sheet for the new list."
T["A2"].font = F(color="666666")
header(T, 4, ["SKU", "Product", "ABC", "From", "To", "Units", "Value (IDR)", "Cover at destination now (mo)", "Cover after transfer (mo)"])
rows = {(s.sku, s.warehouse): i+2 for i, s in enumerate(stock.itertuples())}
for r, m in enumerate(moves.itertuples(), 5):
    a, b = rows[m.sku, m.from_wh], rows[m.sku, m.to_wh]
    put(T, r, [m.sku, f"=Inventory!B{a}", f"=Inventory!D{a}", m.from_wh, m.to_wh, f"=Inventory!N{a}", f"=Inventory!O{a}",
               f"=Inventory!H{b}", f"=(Inventory!F{b}+F{r})/Inventory!G{b}"], [None]*5+[INT, IDR, "0.0", "0.0"])
e = 4+len(moves); put(T, e+1, ["Total", None, None, None, None, f"=SUM(F5:F{e})", f"=SUM(G5:G{e})", None, None], [None]*5+[INT, IDR, None, None], True)
widths(T, [11, 24, 7, 10, 10, 10, 18, 17, 17])

# Summary
rg = lambda c: f"Inventory!${c}$2:${c}${n}"
S["A1"] = "Inventory health across two warehouses"; S["A1"].font = F(bold=True, size=16)
S["A2"] = "Simulated data. Snapshot: end of November 2026. Values in IDR at unit cost."; S["A2"].font = F(color="666666")
header(S, 4, ["Key figure", "Value"])
for r, (a, b, f) in enumerate([("Total stock value", f"=SUM({rg('K')})", IDR), ("Excess above the cover limit", f"=SUM({rg('M')})", IDR),
    ("Excess as share of stock", "=IF(B5=0,0,B6/B5)", "0.0%"), ("Covered by transfers, no new purchase", f"=SUM({rg('O')})", IDR),
    ("Excess left after transfers", "=B6-B8", IDR)], 5): put(S, r, [a, b], [None, f])
def block(r0, title, col, keys):
    header(S, r0, [title, "Stock value", "Excess value", "Excess share", "Overstock lines", "Low stock lines"])
    for r, k in enumerate(keys, r0+1):
        put(S, r, [k, f"=SUMIFS({rg('K')},{rg(col)},A{r})", f"=SUMIFS({rg('M')},{rg(col)},A{r})", f"=IF(B{r}=0,0,C{r}/B{r})",
            f'=COUNTIFS({rg(col)},A{r},{rg("I")},"Overstock")', f'=COUNTIFS({rg(col)},A{r},{rg("I")},"Low stock")'], [None, IDR, IDR, "0.0%", INT, INT])
    a, z = r0+1, r0+len(keys)
    put(S, z+1, ["Total"]+[f"=SUM({c}{a}:{c}{z})" if c != "D" else f"=IF(B{z+1}=0,0,C{z+1}/B{z+1})" for c in "BCDEF"], [None, IDR, IDR, "0.0%", INT, INT], True)
    return z+3
r = block(12, "Warehouse", "E", ["WH-A", "WH-B"]); r = block(r, "ABC class", "D", ["A", "B", "C"])
cats = list(prod.category.unique()); c0 = r; r = block(r, "Category", "C", cats)
S.cell(r, 1, "A line is one product in one warehouse.").font = F(color="666666")
ch = BarChart(); ch.type = "bar"; ch.title = "Excess stock value by category (IDR)"; ch.legend = None; ch.gapWidth = 60
ch.add_data(Reference(S, min_col=3, min_row=c0+1, max_row=c0+len(cats))); ch.set_categories(Reference(S, min_col=1, min_row=c0+1, max_row=c0+len(cats)))
ch.series[0].graphicalProperties.solidFill = "257DE0"; ch.roundedCorners = False; ch.title.overlay = False
ch.x_axis.delete = ch.y_axis.delete = False; ch.x_axis.scaling.orientation = "maxMin"
ch.y_axis.number_format = '#,##0,,"M"'; ch.y_axis.majorGridlines = None; ch.height = 9; ch.width = 17
S.add_chart(ch, "H4"); widths(S, [38, 18, 18, 13, 12, 12, 3])
for ws in wb:
    ws.page_setup.orientation = "landscape"; ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
wb.save(HERE/"inventory_analysis.xlsx")
