from pathlib import Path
import json
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / 'outputs' / 'post_launch_dashboard.csv.gz'
SUMMARY_PATH = ROOT / 'outputs' / 'summary.json'

st.set_page_config(page_title='Zippto Night Owl | CFO Dashboard', page_icon='🦉', layout='wide')
st.title('🦉 Zippto Night Owl')
st.caption('Late-night order economics | Post-launch analysis from 28 Sep 2026, IST')

@st.cache_data(show_spinner='Loading cleaned order data…')
def load_data():
    if not DATA_PATH.exists():
        st.error('Dashboard data is missing. Run `python analyze.py` from the project root first.')
        st.stop()
    d = pd.read_csv(DATA_PATH, compression='gzip', parse_dates=['created_at_ist','week_start'])
    with open(SUMMARY_PATH, encoding='utf-8') as f:
        summary = json.load(f)
    return d, summary

df, summary = load_data()

st.sidebar.header('Explore the business')
cities = sorted(df['city_clean'].dropna().unique())
bands = ['Night','Early morning','Morning','Afternoon','Evening','Late evening']
weeks = sorted(df['week_start'].dt.strftime('%Y-%m-%d').unique())
groups = ['free_delivery','control']
sel_city = st.sidebar.multiselect('City', cities, default=cities)
sel_band = st.sidebar.multiselect('Hour band', bands, default=bands)
sel_week = st.sidebar.multiselect('Week starting (IST)', weeks, default=weeks)
sel_group = st.sidebar.multiselect('Experiment group', groups, default=groups)

f = df[df.city_clean.isin(sel_city) & df.hour_band.isin(sel_band) & df.week_start.dt.strftime('%Y-%m-%d').isin(sel_week) & df.experiment_group.isin(sel_group)].copy()
if f.empty:
    st.warning('No orders match the selected filters. Widen one or more filters.')
    st.stop()

orders = len(f)
gmv = f.gmv.sum()
aov = f.gmv.mean()
margin = f.contribution_margin.sum()/orders
on_time = 100*(f.delivered_minutes <= f.promised_minutes).mean()
customer_orders = f.groupby('customer_id').size()
repeat = 100*(customer_orders.ge(2).mean()) if len(customer_orders) else 0

c1,c2,c3,c4,c5,c6 = st.columns(6)
c1.metric('Delivered orders', f'{orders:,.0f}')
c2.metric('GMV', f'₹{gmv/100000:.2f}L')
c3.metric('AOV', f'₹{aov:,.0f}')
c4.metric('Contribution / order', f'₹{margin:,.2f}')
c5.metric('On-time', f'{on_time:.1f}%')
c6.metric('Repeat rate', f'{repeat:.1f}%')

st.divider()
left,right = st.columns(2)
with left:
    st.subheader('Orders and contribution margin by week')
    weekly = f.groupby('week_start').agg(orders=('order_id','count'), margin=('contribution_margin','sum')).reset_index()
    fig = px.bar(weekly, x='week_start', y='orders', title='Delivered orders by week')
    st.plotly_chart(fig, use_container_width=True)
    fig2 = px.line(weekly, x='week_start', y='margin', markers=True, title='Total contribution margin by week (₹)')
    st.plotly_chart(fig2, use_container_width=True)
with right:
    st.subheader('Economics by hour band')
    by_band = f.groupby('hour_band').agg(orders=('order_id','count'), cm_per_order=('contribution_margin','mean'), gmv=('gmv','sum')).reindex(bands).dropna().reset_index()
    fig3 = px.bar(by_band, x='hour_band', y='cm_per_order', color='cm_per_order', title='Contribution margin per order by hour band (₹)')
    fig3.add_hline(y=0, line_dash='dash')
    st.plotly_chart(fig3, use_container_width=True)
    st.subheader('City performance')
    by_city = f.groupby('city_clean').agg(orders=('order_id','count'), cm_per_order=('contribution_margin','mean')).reset_index()
    fig4 = px.bar(by_city, x='city_clean', y='cm_per_order', title='Contribution margin per order by city (₹)')
    fig4.add_hline(y=0, line_dash='dash')
    st.plotly_chart(fig4, use_container_width=True)

st.divider()
st.subheader('Night vs day: CFO view')
period = f.groupby('period').agg(orders=('order_id','count'), gmv=('gmv','sum'), aov=('gmv','mean'), cm_per_order=('contribution_margin','mean'), on_time_pct=('delivered_minutes',lambda x: 100*(x <= f.loc[x.index,'promised_minutes']).mean()), refunds=('refund_gmv','sum')).reset_index()
period['refund_rate_pct'] = 100*period.refunds / period.gmv
st.dataframe(period.round(2), use_container_width=True, hide_index=True)

st.subheader('Experiment readout')
exp = pd.read_csv(ROOT/'outputs'/'experiment_summary.csv', index_col=0)
st.dataframe(exp.round(3), use_container_width=True)
weekly_exp = pd.read_csv(ROOT/'outputs'/'experiment_weekly.csv', parse_dates=['week'])
fig5 = px.line(weekly_exp, x='week', y='night_orders_per_assigned_user', color='experiment_group', markers=True, title='Night orders per assigned user by week')
st.plotly_chart(fig5, use_container_width=True)

st.divider()
st.subheader('Order-level drill-down')
show_cols = ['order_id','customer_id','city_clean','created_at_ist','hour_band','period','experiment_group','gmv','discount','delivery_fee','refund_gmv','net_revenue','rider_cost','packaging_cost','store_cost_allocated','contribution_margin','promised_minutes','delivered_minutes']
st.caption(f'Showing up to 500 of {len(f):,} filtered orders.')
st.dataframe(f[show_cols].sort_values('created_at_ist',ascending=False).head(500), use_container_width=True, hide_index=True)

st.caption('Definitions: night = 00:00–03:59 IST; since launch = 28 Sep 2026 onward. Refunds are linked to parent orders. Night store costs are allocated across all night orders, with zero-order store-nights included in the fixed-cost pool.')
