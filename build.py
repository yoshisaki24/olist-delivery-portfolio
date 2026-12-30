from pathlib import Path
import csv, json, sqlite3, statistics
ROOT = Path(__file__).resolve().parent
RAW = ROOT / 'data' / 'raw'
OUT = ROOT / 'outputs'
OUT.mkdir(exist_ok=True)
db = sqlite3.connect(ROOT / 'olist.sqlite')
files = {'orders':'olist_orders_dataset.csv', 'customers':'olist_customers_dataset.csv', 'items':'olist_order_items_dataset.csv', 'payments':'olist_order_payments_dataset.csv', 'reviews':'olist_order_reviews_dataset.csv', 'products':'olist_products_dataset.csv', 'translation':'product_category_name_translation.csv', 'sellers':'olist_sellers_dataset.csv'}
counts = {}
for table, filename in files.items():
    with (RAW / filename).open(encoding='utf-8-sig', newline='') as f:
        reader = csv.reader(f)
        columns = next(reader)
        db.execute(f'DROP TABLE IF EXISTS "{table}"')
        db.execute(f'CREATE TABLE "{table}" (' + ','.join('"'+c+'" TEXT' for c in columns) + ')')
        insert = f'INSERT INTO "{table}" VALUES (' + ','.join('?' for _ in columns) + ')'
        n = 0
        for row in reader:
            db.execute(insert, [x if x != '' else None for x in row])
            n += 1
        counts[table] = n
db.commit()
for table, col in [('orders','order_id'),('customers','customer_id'),('items','order_id'),('products','product_id'),('reviews','order_id'),('payments','order_id'),('translation','product_category_name')]:
    db.execute(f'CREATE INDEX IF NOT EXISTS idx_{table}_{col} ON {table}({col})')
db.executescript((ROOT / 'model.sql').read_text())
db.commit()
def scalar(q):
    return db.execute(q).fetchone()[0]
checks = {'raw_rows':counts, 'order_duplicate_keys':scalar('SELECT COUNT(*)-COUNT(DISTINCT order_id) FROM orders'), 'fact_rows':scalar('SELECT COUNT(*) FROM order_fact'), 'fact_duplicate_keys':scalar('SELECT COUNT(*)-COUNT(DISTINCT order_id) FROM order_fact'), 'unmatched_order_customers':scalar('SELECT COUNT(*) FROM orders o LEFT JOIN customers c ON o.customer_id=c.customer_id WHERE c.customer_id IS NULL'), 'unmatched_item_products':scalar('SELECT COUNT(*) FROM items i LEFT JOIN products p ON i.product_id=p.product_id WHERE p.product_id IS NULL'), 'delivered_missing_actual':scalar("SELECT COUNT(*) FROM orders WHERE order_status='delivered' AND order_delivered_customer_date IS NULL"), 'delivered_missing_estimate':scalar("SELECT COUNT(*) FROM orders WHERE order_status='delivered' AND order_estimated_delivery_date IS NULL"), 'delivery_before_purchase':scalar("SELECT COUNT(*) FROM orders WHERE julianday(order_delivered_customer_date)<julianday(order_purchase_timestamp)"), 'invalid_review_scores':scalar("SELECT COUNT(*) FROM reviews WHERE review_score IS NULL OR CAST(review_score AS INTEGER) NOT BETWEEN 1 AND 5")}
assert checks['order_duplicate_keys']==0 and checks['fact_duplicate_keys']==0 and checks['fact_rows']==counts['orders']
(OUT / 'quality.json').write_text(json.dumps(checks, indent=2))
queries = {
 'monthly': "SELECT purchase_month, SUM(delivered) delivered, SUM(eligible) eligible, SUM(CASE WHEN late=1 THEN 1 ELSE 0 END) late, ROUND(100.0*SUM(CASE WHEN late=1 THEN 1 ELSE 0 END)/NULLIF(SUM(eligible),0),2) late_pct FROM order_fact GROUP BY purchase_month ORDER BY purchase_month",
 'state': "SELECT state, SUM(eligible) eligible, SUM(CASE WHEN late=1 THEN 1 ELSE 0 END) late, ROUND(100.0*SUM(CASE WHEN late=1 THEN 1 ELSE 0 END)/NULLIF(SUM(eligible),0),2) late_pct FROM order_fact GROUP BY state ORDER BY late DESC",
 'category': "SELECT c.category, COUNT(*) eligible, SUM(f.late) late, ROUND(100.0*SUM(f.late)/COUNT(*),2) late_pct, RANK() OVER (ORDER BY 1.0*SUM(f.late)/COUNT(*) DESC) rate_rank FROM order_category c JOIN order_fact f ON f.order_id=c.order_id WHERE f.eligible=1 GROUP BY c.category ORDER BY late DESC",
 'review_comparison': "SELECT CASE late WHEN 1 THEN 'Late' ELSE 'On time' END delivery, COUNT(*) orders_with_score, ROUND(AVG(review_score),3) avg_order_review_score FROM order_fact WHERE eligible=1 AND review_score IS NOT NULL GROUP BY late ORDER BY late"
}
for name, query in queries.items():
    cur = db.execute(query)
    with (OUT / (name+'.csv')).open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([x[0] for x in cur.description])
        writer.writerows(cur)
categories = {}
for order_id, category in db.execute('SELECT order_id, category FROM order_category'):
    categories.setdefault(order_id, []).append(category)
rows = []
for oid, month, state, eligible, late, days, score in db.execute('SELECT order_id,purchase_month,state,eligible,late,delivery_days,review_score FROM order_fact WHERE delivered=1'):
    rows.append([month or 'Unknown', state, eligible, late, round(days,3) if days is not None else None, round(score,3) if score is not None else None, categories.get(oid,['Unknown'])])
html = (ROOT / 'dashboard_template.html').read_text(encoding='utf-8')
html = html.replace('__DATA__', json.dumps(rows, ensure_ascii=False).replace('</','<\\/'))
(OUT / 'dashboard.html').write_text(html, encoding='utf-8')
print('Built', len(rows), 'delivered orders; checks:', checks)
db.close()
