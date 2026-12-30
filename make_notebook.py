"""Build an executed, stdlib-only notebook from the local SQLite model."""
import json, io, contextlib
from pathlib import Path
cells = []
env = {}
count = 0
def md(s):
    cells.append({"cell_type": "markdown", "metadata": {}, "source": s.splitlines(keepends=True)})
def run(s):
    global count
    count += 1
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(s, env)
    cells.append({"cell_type": "code", "metadata": {}, "execution_count": count, "source": s.splitlines(keepends=True), "outputs": [{"output_type": "stream", "name": "stdout", "text": buf.getvalue().splitlines(keepends=True)}]})
md("# Olist delivery reliability: reproducible analysis\n\nHistorical portfolio case. Run `python3 build.py` first, then run cells top to bottom from the project directory. Outputs below were captured locally by a Python standard-library harness, not a Jupyter kernel. The same cells can be rerun in Jupyter with Python 3. No pandas is required. See README for source, license, definitions and limitations.")
md("## Connect and validate the grain\n\nOne `order_fact` row represents one order. Eligible = delivered with actual and estimated timestamps. Late = actual strictly after estimate.")
run('''import sqlite3
from pathlib import Path
assert Path("olist.sqlite").exists(), "Run build.py from the project directory first"
db = sqlite3.connect("olist.sqlite")
db.row_factory = sqlite3.Row
totals = db.execute("SELECT COUNT(*) n, COUNT(DISTINCT order_id) ids, SUM(delivered) delivered, SUM(eligible) eligible, SUM(late) late FROM order_fact").fetchone()
print(dict(totals))
assert totals["n"] == totals["ids"] == 99441
assert totals["eligible"] == 96470 and totals["late"] == 7826
print(f"Late rate: {100*totals['late']/totals['eligible']:.2f}%")
''')
md("## Delivery time and reviews\n\nTimes use delivered orders with nonnegative recorded duration. Quantiles use linear interpolation. Reviews are averaged per order first; only eligible rated orders enter the group comparison.")
run('''days = sorted(r[0] for r in db.execute("SELECT delivery_days FROM order_fact WHERE delivered=1 AND delivery_days IS NOT NULL"))
def quantile(v, p):
    x = (len(v)-1)*p
    lo = int(x)
    hi = min(lo+1, len(v)-1)
    return v[lo] + (v[hi]-v[lo])*(x-lo)
print(f"Duration n={len(days):,}; median={quantile(days,.5):.2f} days; p90={quantile(days,.9):.2f} days")
reviews = db.execute("SELECT late, COUNT(*) n, AVG(review_score) score FROM order_fact WHERE eligible=1 AND review_score IS NOT NULL GROUP BY late ORDER BY late").fetchall()
for r in reviews:
    print(f"{'Late' if r['late'] else 'On time'}: n={r['n']:,}, mean={r['score']:.3f}")
print(f"Late minus on-time mean: {reviews[1]['score']-reviews[0]['score']:.3f} points")
''')
md("## State segments\n\nSort by eligible volume, not only by rate; small denominators can produce unstable rates.")
run('''states = db.execute("SELECT state, COUNT(*) n, SUM(late) late FROM order_fact WHERE eligible=1 GROUP BY state ORDER BY n DESC LIMIT 10").fetchall()
for r in states:
    print(f"{r['state']:>3}  eligible={r['n']:>6,}  late={r['late']:>5,}  rate={100*r['late']/r['n']:>5.1f}%")
''')
md("## Category slice and reconciliation\n\nThe bridge has distinct order–category pairs. An order may be in multiple categories; category totals are non-additive. The example intersects state and category.")
run('''slice_ = db.execute("SELECT COUNT(*) n, SUM(f.late) late FROM order_fact f JOIN order_category c ON c.order_id=f.order_id WHERE f.eligible=1 AND f.state='RJ' AND c.category='bed_bath_table'").fetchone()
print(f"RJ / bed_bath_table: {slice_['late']:,} late / {slice_['n']:,} eligible = {100*slice_['late']/slice_['n']:.2f}%")
assert (slice_["n"], slice_["late"]) == (1357, 224)
print("Matches the tested dashboard slice.")
''')
md("## Monthly context\n\nPurchase month is not delivery month. This table excludes months with fewer than 1,000 eligible orders for readability, not as a completeness guarantee.")
run('''months = db.execute("SELECT purchase_month month, COUNT(*) n, SUM(late) late FROM order_fact WHERE eligible=1 GROUP BY purchase_month HAVING COUNT(*)>=1000 ORDER BY purchase_month").fetchall()
for r in months:
    print(f"{r['month']}  n={r['n']:>6,}  late={r['late']:>5,}  rate={100*r['late']/r['n']:>5.1f}%")
db.close()
''')
md("## Interpretation\n\nReview differences are descriptive, not causal. Missing reviews, changing promises, geography, item mix and selection may confound comparisons. Check completeness and denominators before action. See `DECISION_MEMO.md` for a proposed investigation and `outputs/dashboard.html` for interactive visuals. Quality checks and the model are in `outputs/quality.json` and `model.sql`.")
notebook = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python", "version": "3"}}, "nbformat": 4, "nbformat_minor": 4}
Path("analysis.ipynb").write_text(json.dumps(notebook, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Wrote analysis.ipynb with {count} executed code cells")
