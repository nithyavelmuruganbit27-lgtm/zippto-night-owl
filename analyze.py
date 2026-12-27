import pandas as pd, numpy as np, json, re, os
from scipy import stats
from pathlib import Path
P=Path(__file__).resolve().parent
DATA=P/'data'; RAW=DATA/'raw'; OUT=P/'outputs'
OUT.mkdir(exist_ok=True)
if not (RAW/'orders.csv').exists():
    import zipfile
    RAW.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(DATA/'zippto_night_owl_v1.1.zip') as z: z.extractall(RAW)
out=OUT
raw=pd.read_csv(RAW/'orders.csv', dtype={'order_id':str,'customer_id':str,'store_id':str,'rider_id':str,'city':str,'created_at':str,'source_system':str,'status':str})
raw_rows=len(raw)
# Timestamp handling: legacy_pos rows are UTC (Z suffix); app rows are already local IST.
legacy=raw.source_system.eq('legacy_pos') | raw.created_at.str.endswith('Z', na=False)
raw['created_at_ist']=pd.Series(pd.NaT, index=raw.index, dtype='datetime64[ns]')
raw.loc[~legacy,'created_at_ist']=pd.to_datetime(raw.loc[~legacy,'created_at'], errors='coerce').to_numpy()
raw.loc[legacy,'created_at_ist']=pd.to_datetime(raw.loc[legacy,'created_at'], utc=True).dt.tz_convert('Asia/Kolkata').dt.tz_localize(None).to_numpy()
raw['city_clean']=raw.city.astype(str).str.strip().str.lower().map({
 'bengaluru':'Bengaluru','bangalore':'Bengaluru','blr':'Bengaluru',
 'mumbai':'Mumbai','bombay':'Mumbai','gurugram':'Gurugram','gurgaon':'Gurugram',
 'hyderabad':'Hyderabad','hyd':'Hyderabad'})
# dedupe order_id across all transaction types after normalizing timestamps/cities
raw=raw.sort_values(['order_id','source_system']).drop_duplicates('order_id', keep='first').copy()
dedup_removed=raw_rows-len(raw)
# test exclusion
non_test=raw[~raw.is_test.astype(bool)].copy()
# Delivered order rows and refund rows separate
orders=non_test[non_test.status.eq('DELIVERED')].copy()
refunds=non_test[non_test.status.eq('REFUNDED')].copy()
refunds['base_order_id']=refunds.order_id.str.replace(r'-R$','',regex=True)
refunds['refund_gmv']=refunds.gmv.abs()
refund_agg=refunds.groupby('base_order_id').refund_gmv.sum()
orders['refund_gmv']=orders.order_id.map(refund_agg).fillna(0)
orders['net_gmv']=orders.gmv-orders.refund_gmv
orders['hour']=orders.created_at_ist.dt.hour
orders['week_start']=orders.created_at_ist.dt.to_period('W-SUN').dt.start_time
orders['hour_band']=np.where(orders.hour.between(0,3),'Night',np.where(orders.hour.between(4,7),'Early morning',np.where(orders.hour.between(8,11),'Morning',np.where(orders.hour.between(12,16),'Afternoon',np.where(orders.hour.between(17,20),'Evening','Late evening')))))
launch=pd.Timestamp('2026-09-28 00:00:00')
post=orders[orders.created_at_ist>=launch].copy()
post['is_night']=post.hour.between(0,3)
post['period']=np.where(post.is_night,'Night','Day')
# Cost lookups
cost=json.load(open(RAW/'cost_sheet.json'))
rider_cost=pd.read_csv(RAW/'cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order.to_dict()
stores=pd.read_csv(RAW/'stores.csv')
stores['city_clean']=stores.city
night_stores=stores[stores.night_enabled.astype(bool)]
post['rider_cost']=post.hour.map(rider_cost)
post['packaging_cost']=float(cost['packaging_cost_per_order'])
post['goods_revenue']=(post.net_gmv-post.discount)*float(cost['gross_margin_on_goods'])
post['net_revenue']=post.goods_revenue+post.delivery_fee
post['variable_contribution']=post.net_revenue-post.rider_cost-post.packaging_cost
# All calendar nights since launch through final timestamp date, inclusive
nights=pd.date_range(launch.normalize(),post.created_at_ist.max().normalize(),freq='D')
night_days=len(nights)
# Allocate fixed night-store cost over all night orders including store-nights with zero orders.
fixed_per_store=float(cost['night_store_cost_per_store_per_night_inr'])*night_days
all_fixed=float(len(night_stores))*fixed_per_store
night_orders=post[post.is_night]
night_order_n=len(night_orders)
post['store_cost_allocated']=0.0
# Allocate each city's entire fixed night-store pool across that city's night orders.
# This includes every enabled store-night, even if a store has zero orders.
city_store_counts=night_stores.groupby('city_clean').size().to_dict()
city_night_counts=night_orders.groupby('city_clean').size().to_dict()
for city_name, n_orders in city_night_counts.items():
    fixed_city=city_store_counts.get(city_name,0)*fixed_per_store
    post.loc[post.is_night & post.city_clean.eq(city_name),'store_cost_allocated']=fixed_city/n_orders
post['contribution_margin']=post.variable_contribution-post.store_cost_allocated
night_orders=post[post.is_night]
# Metrics
summary={}
summary['raw_rows']=raw_rows
summary['raw_utc_rows']=int((pd.read_csv(RAW/'orders.csv',usecols=['source_system']).source_system=='legacy_pos').sum())
summary['duplicate_order_rows_removed']=dedup_removed
summary['unique_rows_after_dedup']=len(raw)
summary['test_rows_removed']=int(raw.is_test.astype(bool).sum())
summary['clean_delivered_orders_all_period']=len(orders)
summary['refund_rows_after_dedup_non_test']=len(refunds)
summary['refunds_linked_to_delivered']=int((orders.refund_gmv>0).sum())
summary['post_launch_delivered_orders']=len(post)
summary['launch_period_start_ist']=str(launch)
summary['last_order_ist']=str(post.created_at_ist.max())
summary['night_store_count']=len(night_stores)
summary['calendar_nights_since_launch']=night_days
summary['night_store_fixed_cost_total']=all_fixed
summary['night_orders_since_launch']=night_order_n
summary['night_order_share_pct']=100*post.is_night.mean()
summary['night_aov']=night_orders.gmv.mean()
summary['day_aov']=post.loc[~post.is_night,'gmv'].mean()
summary['night_on_time_pct']=100*(night_orders.delivered_minutes<=night_orders.promised_minutes).mean()
summary['day_on_time_pct']=100*(post.loc[~post.is_night,'delivered_minutes']<=post.loc[~post.is_night,'promised_minutes']).mean()
summary['night_cm_per_order']=night_orders.contribution_margin.mean()
summary['day_cm_per_order']=post.loc[~post.is_night,'contribution_margin'].mean()
night_customers=night_orders.groupby('customer_id').size()
summary['night_repeat_rate_pct']=100*(night_customers>=2).mean()
summary['night_refund_rate_pct']=100*night_orders.refund_gmv.sum()/night_orders.gmv.sum()
summary['day_refund_rate_pct']=100*post.loc[~post.is_night,'refund_gmv'].sum()/post.loc[~post.is_night,'gmv'].sum()
# City net GMV and night margins: allocate fixed cost for all enabled stores in each city across all nights
city_gmv=post.groupby('city_clean').agg(gmv=('gmv','sum'),refund_gmv=('refund_gmv','sum'),net_gmv=('net_gmv','sum'),orders=('order_id','count')).sort_values('net_gmv',ascending=False)
city_gmv.to_csv(out/'city_net_gmv.csv')
city_night=night_orders.groupby('city_clean').agg(night_orders=('order_id','count'),net_revenue=('net_revenue','sum'),rider_cost=('rider_cost','sum'),packaging_cost=('packaging_cost','sum'),variable_contribution=('variable_contribution','sum'),net_gmv=('net_gmv','sum')).join(night_stores.groupby('city_clean').size().rename('night_enabled_stores'))
city_night['night_enabled_stores']=city_night.night_enabled_stores.fillna(0)
city_night['fixed_store_cost']=city_night.night_enabled_stores*fixed_per_store
city_night['total_contribution']=city_night.variable_contribution-city_night.fixed_store_cost
city_night['cm_per_night_order']=city_night.total_contribution/city_night.night_orders
city_night.to_csv(out/'city_night_margin.csv')
# Period/hour band & city economics
by_band=post.groupby('hour_band').agg(orders=('order_id','count'),gmv=('gmv','sum'),net_gmv=('net_gmv','sum'),discount=('discount','sum'),delivery_fees=('delivery_fee','sum'),net_revenue=('net_revenue','sum'),rider_cost=('rider_cost','sum'),packaging_cost=('packaging_cost','sum'),variable_contribution=('variable_contribution','sum'),margin=('contribution_margin','sum')).reset_index()
by_band['cm_per_order']=by_band.margin/by_band.orders
by_band.to_csv(out/'economics_by_hour_band.csv',index=False)
city_econ=post.groupby('city_clean').agg(orders=('order_id','count'),gmv=('gmv','sum'),net_gmv=('net_gmv','sum'),net_revenue=('net_revenue','sum'),rider_cost=('rider_cost','sum'),packaging_cost=('packaging_cost','sum'),variable_contribution=('variable_contribution','sum'),margin=('contribution_margin','sum')).reset_index()
city_econ['cm_per_order']=city_econ.margin/city_econ.orders
city_econ.to_csv(out/'economics_by_city.csv',index=False)
city_band=post.groupby(['city_clean','hour_band']).agg(orders=('order_id','count'),gmv=('gmv','sum'),net_gmv=('net_gmv','sum'),net_revenue=('net_revenue','sum'),rider_cost=('rider_cost','sum'),packaging_cost=('packaging_cost','sum'),store_cost=('store_cost_allocated','sum'),margin=('contribution_margin','sum')).reset_index()
city_band['cm_per_order']=city_band.margin/city_band.orders
city_band.to_csv(out/'economics_by_city_hour_band.csv',index=False)
# M3 answer table with query names (SQL file contains actual query IDs)
# Experiment metrics at assigned-user level
assign=pd.read_csv(RAW/'experiment_assignment.csv')
exp=post.merge(assign[['customer_id','experiment_group']],on='customer_id',how='inner')
exp_night=exp[exp.is_night].copy()
user_night=exp_night.groupby(['customer_id','experiment_group']).agg(night_orders=('order_id','count'),night_gmv=('gmv','sum'),night_refunds=('refund_gmv','sum'),night_revenue=('net_revenue','sum'),night_margin=('contribution_margin','sum')).reset_index()
user=user_night.copy()
# Include zero-order assigned users
user=assign[['customer_id','experiment_group']].merge(user,on=['customer_id','experiment_group'],how='left').fillna({'night_orders':0,'all_orders':0,'night_gmv':0,'night_refunds':0,'night_revenue':0,'night_margin':0,'night_order_count':0})
user['converted_night']=(user.night_orders>0).astype(int)
# AOV calculated per night order across group, user-level metrics for significance use per assigned user total gmv / order count ratio separately
exp_summary=[]
for g,df in user.groupby('experiment_group'):
    exp_summary.append({'group':g,'assigned_users':len(df),'night_converting_users':int(df.converted_night.sum()),'night_conversion_pct':100*df.converted_night.mean(),'night_orders':int(df.night_orders.sum()),'night_orders_per_assigned_user':df.night_orders.mean(),'night_aov':(df.night_gmv.sum()/df.night_orders.sum()) if df.night_orders.sum() else np.nan,'night_margin_per_assigned_user':df.night_margin.mean(),'night_margin_per_order':(df.night_margin.sum()/df.night_orders.sum()) if df.night_orders.sum() else np.nan})
exp_summary=pd.DataFrame(exp_summary).set_index('group')
exp_summary.to_csv(out/'experiment_summary.csv')
# Welch CI difference means, two-sided p; bootstrap ratio CI for AOV (customer-cluster bootstrap)
def welch(a,b):
    a=np.asarray(a,dtype=float); b=np.asarray(b,dtype=float)
    diff=a.mean()-b.mean(); se=np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
    df=(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))**2/((a.var(ddof=1)/len(a))**2/(len(a)-1)+(b.var(ddof=1)/len(b))**2/(len(b)-1))
    crit=stats.t.ppf(.975,df); t=diff/se if se else 0
    return diff,diff-crit*se,diff+crit*se,2*stats.t.sf(abs(t),df)
free=user[user.experiment_group=='free_delivery']; ctrl=user[user.experiment_group=='control']
experiments={}
for metric in ['converted_night','night_orders','night_margin']:
    d,lo,hi,pv=welch(free[metric],ctrl[metric]); experiments[metric]={'free_mean':free[metric].mean(),'control_mean':ctrl[metric].mean(),'diff':d,'ci95_low':lo,'ci95_high':hi,'p_value':pv}
# AOV result is completed below with a customer-cluster bootstrap.
experiments['night_aov']={'free_mean':free.night_gmv.sum()/free.night_orders.sum(),'control_mean':ctrl.night_gmv.sum()/ctrl.night_orders.sum(),'diff':free.night_gmv.sum()/free.night_orders.sum()-ctrl.night_gmv.sum()/ctrl.night_orders.sum(),'ci95_low':None,'ci95_high':None,'p_value':None}
# weekly novelty trend, weekly night orders per assigned user by assignment group
post_exp=post.merge(assign,on='customer_id',how='inner')
post_exp['week']=post_exp.created_at_ist.dt.to_period('W-SUN').dt.start_time
weekly=post_exp[post_exp.is_night].groupby(['week','experiment_group']).size().rename('night_orders').reset_index()
weekly=weekly.merge(assign.groupby('experiment_group').size().rename('assigned_users'),on='experiment_group')
weekly['night_orders_per_assigned_user']=weekly.night_orders/weekly.assigned_users
weekly.to_csv(out/'experiment_weekly.csv',index=False)
# Randomization balance by customer signup city/date available
cust=pd.read_csv(RAW/'customers.csv')
rand=assign.merge(cust,on='customer_id',how='left')
randtab=rand.groupby('experiment_group').agg(assigned_users=('customer_id','count'),city_mix=('city',lambda x: x.value_counts().to_dict()),signup_date_mean=('signup_date',lambda x: pd.to_datetime(x).astype('int64').mean())).reset_index()
randtab.to_csv(out/'randomization_balance.csv',index=False)
# Full answers
city_order=city_gmv.reset_index()
most_neg=city_night.cm_per_night_order.idxmin()
answers=[
(1,'Cleaned delivered orders, all 16 weeks',len(orders),'SELECT COUNT(*) FROM clean_delivered_orders;'),
(2,'Net GMV by city since launch (ranked)',city_gmv.net_gmv.to_dict(),'SELECT city_clean AS city, ROUND(SUM(net_gmv),2) AS net_gmv_inr FROM post_launch_orders GROUP BY city_clean ORDER BY net_gmv_inr DESC;'),
(3,'Night orders share since launch (%)',summary['night_order_share_pct'],'SELECT ROUND(100.0*SUM(CASE WHEN hour BETWEEN 0 AND 3 THEN 1 ELSE 0 END)/COUNT(*),2) FROM post_launch_orders;'),
(4,'AOV night / day (GMV)',{'Night':summary['night_aov'],'Day':summary['day_aov']},'SELECT period, ROUND(AVG(gmv),2) FROM post_launch_orders GROUP BY period;'),
(5,'On-time % night / day',{'Night':summary['night_on_time_pct'],'Day':summary['day_on_time_pct']},'SELECT period, ROUND(100.0*AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1.0 ELSE 0.0 END),2) FROM post_launch_orders GROUP BY period;'),
(6,'Contribution margin per order night / day',{'Night':summary['night_cm_per_order'],'Day':summary['day_cm_per_order']},'SELECT period, ROUND(AVG(contribution_margin),2) FROM post_launch_orders GROUP BY period;'),
(7,'City with most negative night contribution margin/order',most_neg,"SELECT city_clean, ROUND(AVG(contribution_margin),2) FROM post_launch_orders WHERE period='Night' GROUP BY city_clean ORDER BY 2 ASC LIMIT 1;"),
(8,'Night repeat rate (%)',summary['night_repeat_rate_pct'],"WITH night_customer_counts AS (SELECT customer_id, COUNT(*) AS night_orders FROM post_launch_orders WHERE period='Night' GROUP BY customer_id) SELECT ROUND(100.0*AVG(CASE WHEN night_orders>=2 THEN 1.0 ELSE 0.0 END),2) FROM night_customer_counts;"),
(9,'Refund rate night / day (%)',{'Night':summary['night_refund_rate_pct'],'Day':summary['day_refund_rate_pct']},'SELECT period, ROUND(100.0*SUM(refund_gmv)/SUM(gmv),2) FROM post_launch_orders GROUP BY period;'),
(10,'Duplicate order rows removed',dedup_removed,'SELECT raw_rows-unique_order_ids FROM raw_orders_summary;'),
(11,'Raw rows with UTC timestamps',summary['raw_utc_rows'],'SELECT utc_rows FROM raw_orders_summary;'),
(12,'Night orders per assigned user; lift',{'free_delivery':float(exp_summary.loc['free_delivery','night_orders_per_assigned_user']),'control':float(exp_summary.loc['control','night_orders_per_assigned_user']),'lift_pct':100*(exp_summary.loc['free_delivery','night_orders_per_assigned_user']/exp_summary.loc['control','night_orders_per_assigned_user']-1)},"WITH user_night_orders AS (SELECT a.customer_id,a.experiment_group,COUNT(p.order_id) AS night_orders FROM experiment_assignment a LEFT JOIN post_launch_orders p ON p.customer_id=a.customer_id AND p.period='Night' GROUP BY a.customer_id,a.experiment_group), group_rates AS (SELECT experiment_group,AVG(1.0*night_orders) AS night_orders_per_assigned_user FROM user_night_orders GROUP BY experiment_group) SELECT experiment_group,night_orders_per_assigned_user,100.0*(MAX(CASE WHEN experiment_group='free_delivery' THEN night_orders_per_assigned_user END) OVER ()/MAX(CASE WHEN experiment_group='control' THEN night_orders_per_assigned_user END) OVER ()-1) AS lift_pct FROM group_rates;")]
# Randomization balance checks: city distribution and signup-date standardized difference
from scipy.stats import chi2_contingency
cust=pd.read_csv(RAW/'customers.csv')
rand=assign.merge(cust[['customer_id','city','signup_date']],on='customer_id',how='left')
city_tab=pd.crosstab(rand.experiment_group,rand.city)
city_chi,city_p,_,_=chi2_contingency(city_tab)
signup=pd.to_datetime(rand.signup_date).astype('int64')/86400e9
free_signup=signup[rand.experiment_group.eq('free_delivery')]; control_signup=signup[rand.experiment_group.eq('control')]
pooled=np.sqrt((free_signup.var(ddof=1)+control_signup.var(ddof=1))/2)
signup_smd=(free_signup.mean()-control_signup.mean())/pooled
# Customer-cluster bootstrap for AOV difference and two-sided bootstrap p-value
rng=np.random.default_rng(7); B=1000; batch=100
fa=free[['night_orders','night_gmv']].to_numpy(); ca=ctrl[['night_orders','night_gmv']].to_numpy()
obs_aov=fa[:,1].sum()/fa[:,0].sum()-ca[:,1].sum()/ca[:,0].sum()
boot=np.empty(B)
for lo in range(0,B,batch):
    n=min(batch,B-lo)
    fi=fa[rng.integers(0,len(fa),(n,len(fa)))]
    ci=ca[rng.integers(0,len(ca),(n,len(ca)))]
    boot[lo:lo+n]=fi[:,:,1].sum(axis=1)/fi[:,:,0].sum(axis=1)-ci[:,:,1].sum(axis=1)/ci[:,:,0].sum(axis=1)
aov_ci=np.nanpercentile(boot,[2.5,97.5]).tolist()
aov_p=float(np.mean(np.abs(boot-np.median(boot))>=abs(obs_aov)))
experiments['night_aov']['ci95_low']=aov_ci[0]; experiments['night_aov']['ci95_high']=aov_ci[1]; experiments['night_aov']['p_value']=aov_p
summary['randomization_checks']={'city_chi_square_p':float(city_p),'signup_date_standardized_mean_difference':float(signup_smd),'city_counts':city_tab.to_dict()}
summary['experiment_tests']=experiments
summary['city_net_gmv']=city_gmv.net_gmv.to_dict(); summary['city_night_cm_per_order']=city_night.cm_per_night_order.to_dict(); summary['most_negative_night_margin_city']=most_neg
summary['experiment_summary']=exp_summary.to_dict(orient='index'); summary['experiment_tests']=experiments
summary['randomization_group_counts']=assign.experiment_group.value_counts().to_dict()
summary['answers']=[{'question':a,'metric':b,'answer':c,'sql':d} for a,b,c,d in answers]
json.dump(summary,open(out/'summary.json','w'),indent=2,default=lambda x: float(x) if isinstance(x,np.floating) else int(x) if isinstance(x,np.integer) else str(x))
# detailed data for dashboard
post.merge(assign[['customer_id','experiment_group']],on='customer_id',how='left').to_csv(out/'post_launch_dashboard.csv.gz',index=False,compression='gzip')
orders.to_csv(out/'cleaned_all_delivered_orders.csv.gz',index=False,compression='gzip')
# quality report
quality=pd.DataFrame([
('Raw order rows',raw_rows,'Input orders.csv row count'),('Duplicate order IDs removed',dedup_removed,'One transaction row retained per order_id after timestamp/city normalization'),('Raw UTC timestamp rows',summary['raw_utc_rows'],'source_system=legacy_pos; convert UTC to Asia/Kolkata'),('Test rows excluded',summary['test_rows_removed'],'is_test=True; 900 unique rows excluded after deduplication'),('Cancelled rows excluded',int((non_test.status=='CANCELLED').sum()),'CANCELLED rows excluded after deduplication and test-order removal'),('Refund rows retained for linkage',len(refunds),'REFUNDED rows; negative GMV linked via -R suffix'),('Clean delivered orders',len(orders),'DELIVERED only, deduplicated, non-test')],columns=['check','rows','treatment'])
quality.to_csv(out/'data_quality_log.csv',index=False)
city_alias_rows=int((raw.city.astype(str)!=raw.city_clean.astype(str)).sum())
quality_detail=pd.DataFrame([
('City spelling variants corrected',city_alias_rows,'Normalize case/whitespace and map Bangalore/BLR/Bombay/Gurgaon/Hyd aliases to canonical cities'),
('Raw rows flagged as test',int(pd.read_csv(RAW/'orders.csv',usecols=['is_test']).is_test.astype(bool).sum()),'917 raw rows flagged; 900 remain after order_id deduplication and are excluded'),
('UTC rows converted to IST',summary['raw_utc_rows'],'legacy_pos/Z-stamped rows converted from UTC to Asia/Kolkata before hour classification'),
('Refund transaction rows',int((pd.read_csv(RAW/'orders.csv',usecols=['status']).status=='REFUNDED').sum()),'Negative-GMV refund rows linked to parent order using -R suffix; excluded from order count and subtracted from GMV'),
('Cancelled rows excluded',int((non_test.status=='CANCELLED').sum()),'8,661 non-test cancelled rows after deduplication; excluded from delivered-order metrics'),
('Unmapped city values after normalization',int(raw.city_clean.isna().sum()),'Expected zero; investigate any nonzero value')],columns=['issue','raw_rows_affected','fix'])
quality_detail.to_csv(out/'data_quality_detail.csv',index=False)

print(json.dumps(summary,indent=2,default=str))
print('\nCITY GMV\n',city_gmv)
print('\nCITY NIGHT\n',city_night[['night_orders','night_enabled_stores','fixed_store_cost','cm_per_night_order']])
print('\nBANDS\n',by_band.to_string(index=False))
print('\nEXP\n',exp_summary)
print('\nTESTS\n',json.dumps(experiments,indent=2))
