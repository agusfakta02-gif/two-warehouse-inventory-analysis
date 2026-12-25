"""Static charts for the portfolio page."""
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from run_sql import connect
HERE = Path(__file__).parent; (HERE/"charts").mkdir(exist_ok=True)
plt.rcParams.update({"font.family": ["Liberation Sans", "DejaVu Sans"], "font.size": 12, "text.color": "#191919"})
con = connect(); BLUE, ORANGE, GREY = "#257de0", "#f47230", "#666666"

def frame(title, sub, h):
    fig, ax = plt.subplots(figsize=(10, h), dpi=160)
    fig.text(.03, .94, title, fontsize=17, weight="bold", va="top"); fig.text(.03, .94-.42/h, sub, color=GREY, va="top", fontsize=11.5)
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(length=0); ax.set_xticks([]); return fig, ax

d = pd.read_sql("SELECT product_name||'  ·  '||warehouse n, excess_units*unit_cost/1e6 v FROM inventory ORDER BY v DESC LIMIT 10", con)[::-1]
tot = pd.read_sql("SELECT SUM(excess_units*unit_cost)/1e6 v FROM inventory", con).v[0]
fig, ax = frame(f"Ten product lines hold {d.v.sum()/tot:.0%} of all excess stock", "Stock value above 2 months of cover, IDR million. Simulated data, end of November 2026.", 6)
ax.barh(d.n, d.v, color=BLUE, height=.62)
for i, v in enumerate(d.v): ax.text(v+.8, i, f"{v:.1f}", va="center")
ax.set_xlim(0, d.v.max()*1.1); fig.subplots_adjust(left=.3, right=.97, top=.8, bottom=.04); fig.savefig(HERE/"charts/top_excess.png"); plt.close()

t = pd.read_sql("""SELECT t.product_name||'  ·  '||t.from_wh||' → '||t.to_wh n, i.months_cover b,
 (i.units_on_hand+t.transfer_units)/i.avg_units a FROM transfers t JOIN inventory i ON i.sku=t.sku AND i.warehouse=t.to_wh
 ORDER BY t.transfer_units*t.unit_cost DESC""", con)[::-1]
fig, ax = frame("Transfers refill the low warehouse without buying", "Months of cover at the receiving warehouse. Largest transfer value at the top. Simulated data.", 6)
y = range(len(t)); ax.hlines(y, t.b, t.a, color="#cfcfcf", lw=2, zorder=1)
ax.scatter(t.b, y, s=80, color=ORANGE, label="Before", zorder=2); ax.scatter(t.a, y, s=80, color=BLUE, label="After", zorder=2)
for i, (b, a) in enumerate(zip(t.b, t.a)):
    ax.text(b-.05, i, f"{b:.1f}", ha="right", va="center"); ax.text(a+.05, i, f"{a:.1f}", va="center")
ax.set_yticks(list(y), t.n); ax.set_xlim(-.05, 2.25)
ax.legend(loc="lower right", bbox_to_anchor=(1, 1), ncol=2, frameon=False)
fig.subplots_adjust(left=.38, right=.97, top=.78, bottom=.04); fig.savefig(HERE/"charts/transfers.png")
