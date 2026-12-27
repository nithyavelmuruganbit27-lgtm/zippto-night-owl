"""Create a local SQLite database for the supplied analysis SQL."""
from pathlib import Path
import sqlite3, json
import pandas as pd
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs'; DB=ROOT/'zippto_analysis.db'
with open(OUT/'summary.json',encoding='utf-8') as f: s=json.load(f)
if DB.exists(): DB.unlink()
con=sqlite3.connect(DB)
# Full-period delivered data and post-launch dataset
pd.read_csv(OUT/'cleaned_all_delivered_orders.csv.gz',compression='gzip').to_sql('clean_delivered_orders',con,index=False)
pd.read_csv(OUT/'post_launch_dashboard.csv.gz',compression='gzip').to_sql('post_launch_orders',con,index=False)
raw_summary=pd.DataFrame([{'raw_rows':s['raw_rows'],'unique_order_ids':s['unique_rows_after_dedup'],'utc_rows':s['raw_utc_rows']}])
raw_summary.to_sql('raw_orders_summary',con,index=False)
raw_dir=ROOT/'data'/'raw'
pd.read_csv(raw_dir/'experiment_assignment.csv').to_sql('experiment_assignment',con,index=False)
con.execute('CREATE INDEX idx_post_customer ON post_launch_orders(customer_id)')
con.execute('CREATE INDEX idx_post_city ON post_launch_orders(city_clean)')
con.commit(); con.close()
print(f'Created {DB}')
