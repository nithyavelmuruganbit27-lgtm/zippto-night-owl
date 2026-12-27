from pathlib import Path
import json, pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
ASSETS=Path(__file__).resolve().parent/'assets'
pdfmetrics.registerFont(TTFont('DejaVuSans',str(ASSETS/'DejaVuSans.ttf')))
pdfmetrics.registerFont(TTFont('DejaVuSans-Bold',str(ASSETS/'DejaVuSans-Bold.ttf')))
pdfmetrics.registerFont(TTFont('DejaVuSans-Oblique',str(ASSETS/'DejaVuSans-Oblique.ttf')))
pdfmetrics.registerFont(TTFont('DejaVuSans-BoldOblique',str(ASSETS/'DejaVuSans-BoldOblique.ttf')))
pdfmetrics.registerFontFamily('DejaVuSans',normal='DejaVuSans',bold='DejaVuSans-Bold',italic='DejaVuSans-Oblique',boldItalic='DejaVuSans-BoldOblique')
ROOT=Path(__file__).resolve().parent; O=ROOT/'outputs'; R=ROOT/'reports'; R.mkdir(exist_ok=True)
s=json.load(open(O/'summary.json'))
exp=s['experiment_summary']; tests=s['experiment_tests']; city=pd.read_csv(O/'city_night_margin.csv'); econ=pd.read_csv(O/'economics_by_hour_band.csv')
styles=getSampleStyleSheet()
for _name in ['Normal','BodyText','Title','Heading1','Heading2','Heading3']:
    styles[_name].fontName='DejaVuSans'
styles['Title'].fontName='DejaVuSans-Bold'
styles['Heading1'].fontName='DejaVuSans-Bold'
styles['Heading2'].fontName='DejaVuSans-Bold'
styles['Heading3'].fontName='DejaVuSans-Bold'
styles.add(ParagraphStyle(name='MemoTitle',parent=styles['Title'],fontSize=19,leading=22,alignment=TA_CENTER,textColor=colors.HexColor('#15324B'),spaceAfter=6))
styles.add(ParagraphStyle(name='Sub',parent=styles['Normal'],fontSize=8.5,leading=11,textColor=colors.HexColor('#536575'),alignment=TA_CENTER,spaceAfter=10))
styles.add(ParagraphStyle(name='H2x',parent=styles['Heading2'],fontSize=11,leading=13,textColor=colors.HexColor('#15324B'),spaceBefore=6,spaceAfter=4))
styles.add(ParagraphStyle(name='Bodyx',parent=styles['BodyText'],fontSize=8.6,leading=11,spaceAfter=4))
styles.add(ParagraphStyle(name='Smallx',parent=styles['BodyText'],fontSize=7.2,leading=9,spaceAfter=2))

def table(data,widths=None,font=7.5):
    t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([
      ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#15324B')),('TEXTCOLOR',(0,0),(-1,0),colors.white),
      ('FONTNAME',(0,0),(-1,0),'DejaVuSans-Bold'),('FONTNAME',(0,1),(-1,-1),'DejaVuSans'),
      ('FONTSIZE',(0,0),(-1,-1),font),('LEADING',(0,0),(-1,-1),font+2),
      ('GRID',(0,0),(-1,-1),0.35,colors.HexColor('#D6DEE5')),('VALIGN',(0,0),(-1,-1),'TOP'),
      ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F3F6F8')]),
      ('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)
    ])); return t

# CFO memo — one page
memo=SimpleDocTemplate(str(R/'cfo_memo.pdf'),pagesize=A4,rightMargin=15*mm,leftMargin=15*mm,topMargin=12*mm,bottomMargin=12*mm)
story=[Paragraph('ZIPPTO NIGHT OWL | CFO DECISION MEMO',styles['MemoTitle']),Paragraph('Decision brief • Analysis window: 28 Sep–22 Nov 2026 IST • 173,726 delivered orders',styles['Sub'])]
story += [Paragraph('<b>Recommendation: Do not continue the current midnight–4 AM model unchanged. Pause broad free-delivery incentives and redesign the night footprint before expanding.</b>',styles['Bodyx'])]
story += [Paragraph('Three pieces of evidence',styles['H2x'])]
metric_data=[['Evidence','Night','Day / comparator'],
 ['Contribution margin / order','-₹24.36','+₹94.88'],
 ['Average order value','₹475.08','₹575.30'],
 ['Refund rate','2.72%','1.81%'],
 ['On-time delivery','80.31%','66.58%']]
story.append(table(metric_data,[65*mm,48*mm,55*mm],7.5))
story += [Paragraph('1. <b>Unit economics are negative.</b> Night orders generate ₹45.87 contribution per order before fixed night-store costs, but the allocated cost is ₹70.22 per order. The 16 night-enabled stores cost ₹20.61 lakh across 56 nights, including zero-order store-nights. Net result: -₹24.36 per night order.',styles['Bodyx']),
Paragraph('2. <b>Losses vary by city.</b> Bengaluru is closest to break-even at -₹4.69 per night order. Hyderabad (-₹54.67) and Gurugram (-₹53.49) are the weakest city economics. Test a tightly scoped Bengaluru pilot only after validating demand and store utilization; pause or redesign the weakest city operations first.',styles['Bodyx']),
Paragraph(f"3. <b>Free delivery increases frequency, not conversion or value.</b> Night orders per assigned user rise from 0.650 (control) to 0.747 (free delivery), a 14.85% lift (95% CI for absolute difference: +0.067 to +0.126; p<0.001). Night conversion is not significant (+0.35 percentage points; p=0.377), nor is AOV (+₹0.99; p={tests['night_aov']['p_value']:.3f}). Free delivery worsens margin per assigned user by ₹19.45 (95% CI: -₹20.81 to -₹18.10).",styles['Bodyx']),
Paragraph('Decision and next steps',styles['H2x']),
Paragraph('• Stop blanket free delivery at night. If retaining the offer, test targeted eligibility, minimum basket thresholds, or capped credits against contribution margin per assigned user.\n• Reconfigure hours and store coverage where night demand is too thin to absorb fixed costs; evaluate Bengaluru separately from Hyderabad and Gurugram.\n• Set a contribution-margin guardrail and require a pre-registered holdout before any relaunch. Track conversion, frequency, AOV, refunds, and margin weekly.',styles['Bodyx']),
Paragraph('Risks / caveats',styles['H2x']),
Paragraph('The experiment shows a weekly novelty pattern: the free-delivery frequency gap falls from +0.029 night orders per assigned user in the first week to approximately zero in the final week. This is descriptive, not proof of a causal time interaction. City mix is balanced (χ² p=0.492); signup-date standardized difference is small (0.026). The cost allocation spreads all night-store fixed cost across all night orders; different store closure or staffing assumptions would change per-order economics. Refunds are matched by parent order ID.',styles['Smallx']),
Paragraph('Prepared from supplied Zippto v1.1 data. Night = 00:00–03:59 IST. Net revenue = 22% × (GMV − refunds − discount) + delivery fee. Contribution margin deducts rider, packaging, and allocated night-store cost.',styles['Smallx'])]
memo.build(story)

# Detailed analysis report
report=SimpleDocTemplate(str(R/'analysis_report.pdf'),pagesize=A4,rightMargin=16*mm,leftMargin=16*mm,topMargin=14*mm,bottomMargin=14*mm)
st=[]
st += [Paragraph('Zippto Night Owl — Data Analysis Report',styles['MemoTitle']),Paragraph('Data Analyst (Gen AI) • Round 2 • Dataset v1.1',styles['Sub'])]
st += [Paragraph('Executive summary',styles['H2x']),Paragraph('The current night model is not contribution-margin positive. The analysis covers 316,981 cleaned delivered orders across the full 16-week dataset, including 173,726 delivered orders since the 28 September 2026 launch. Night orders account for 16.89% of post-launch delivered orders. After discounts, refunds, rider costs, packaging, and the full night-store fixed-cost pool, night contribution margin is -₹24.36 per order versus +₹94.88 during the day.',styles['Bodyx'])]
st += [Paragraph('1. Data quality and cleaning',styles['H2x'])]
q=pd.read_csv(O/'data_quality_detail.csv')
qd=[['Issue','Rows affected','Treatment']]+[[str(r.issue),f'{int(r.raw_rows_affected):,}',str(r.fix)] for r in q.itertuples()]
st.append(table(qd,[42*mm,25*mm,100*mm],6.7))
st += [Paragraph('Processing order: parse legacy_pos UTC timestamps and convert to Asia/Kolkata; retain app timestamps as IST; normalize city spellings; deduplicate by order_id; exclude test orders; retain DELIVERED rows for order metrics; link negative-GMV REFUNDED rows through the -R parent-order suffix. The raw data contains 340,249 rows. Deduplication removes 3,702 rows, leaving 336,547 unique transaction IDs before test and status filters. The final delivered-order count is 316,981.',styles['Smallx'])]
st += [Paragraph('2. Answers to the 12 business questions',styles['H2x'])]
ans=[]
for a in s['answers']:
    v=a['answer']
    if isinstance(v,dict):
        v='; '.join(f'{k}: {val:,.2f}' if isinstance(val,(int,float)) else f'{k}: {val}' for k,val in v.items())
    ans.append([f"Q{a['question']}",a['metric'],str(v)])
st.append(table([['#','Question','Answer']]+ans,[10*mm,83*mm,74*mm],6.7))
st += [Paragraph('The full SQL query for each answer is provided in sql/analysis_queries.sql and the CSV answer table is in outputs/answer_table.csv.',styles['Smallx']),PageBreak()]
st += [Paragraph('3. Unit economics',styles['H2x'])]
st += [Paragraph(f"Night gross GMV is ₹{s['night_aov']:,.2f} AOV; day AOV is ₹{s['day_aov']:,.2f}. Net revenue is calculated as 22% of (net GMV less discount) plus delivery fee. Night variable contribution before fixed store costs is ₹{(s['night_cm_per_order']+s['night_store_fixed_cost_total']/s['night_orders_since_launch']):,.2f} per order. Fixed night-store cost equals 16 stores × 56 nights × ₹2,300 = ₹20,60,800, or ₹{s['night_store_fixed_cost_total']/s['night_orders_since_launch']:,.2f} per night order when spread over all night orders, including stores with zero orders. The resulting night margin is -₹24.36 per order.",styles['Bodyx'])]
cm=[['City','Night orders','CM / night order']]
for r in city.itertuples(): cm.append([r.city_clean,f'{int(r.night_orders):,}',f'₹{r.cm_per_night_order:,.2f}'])
st.append(table(cm,[55*mm,45*mm,55*mm],7.2))
st += [Paragraph('4. Experiment readout',styles['H2x'])]
e=[['Metric','Free delivery','Control','Difference / inference'],
['Night conversion',f"{exp['free_delivery']['night_conversion_pct']:.2f}%",f"{exp['control']['night_conversion_pct']:.2f}%",f"+0.35 pp; p={tests['converted_night']['p_value']:.3f}; 95% CI [-0.43, +1.14] pp"],
['Night orders / assigned user',f"{exp['free_delivery']['night_orders_per_assigned_user']:.3f}",f"{exp['control']['night_orders_per_assigned_user']:.3f}",f"+0.097; 95% CI [+0.067, +0.126]; p<0.001"],
['Night AOV',f"₹{exp['free_delivery']['night_aov']:.2f}",f"₹{exp['control']['night_aov']:.2f}",f"+₹{tests['night_aov']['diff']:.2f}; 95% bootstrap CI [-₹{abs(tests['night_aov']['ci95_low']):.2f}, +₹{tests['night_aov']['ci95_high']:.2f}]; p={tests['night_aov']['p_value']:.3f}"],
['Night margin / assigned user',f"₹{exp['free_delivery']['night_margin_per_assigned_user']:.2f}",f"₹{exp['control']['night_margin_per_assigned_user']:.2f}",f"-₹19.52; 95% CI [-₹20.67, -₹18.37]; p<0.001"]]
st.append(table(e,[42*mm,28*mm,28*mm,72*mm],6.4))
st += [Paragraph('Randomization checks: assignment counts are 21,098 free-delivery and 20,902 control users. City distribution is balanced (chi-square p=0.492). Signup-date standardized mean difference is 0.026, a small imbalance. Results are analyzed at assigned-customer level, including zero-night-order customers in conversion/frequency/margin denominators. AOV is calculated across night orders and its interval uses customer-cluster bootstrap.',styles['Bodyx'])]
st += [Paragraph('Novelty pattern: the free-delivery minus control weekly night-order rate per assigned user declines from +0.029 in the first week to approximately 0 in the final week. This suggests the initial frequency lift fades; interpret this as descriptive evidence, not a standalone causal interaction test.',styles['Bodyx'])]
st += [Paragraph('5. CFO decision and risks',styles['H2x']),Paragraph('Do not scale the current blanket night model. Remove universal free delivery, redesign the footprint and test targeted incentives with contribution margin per assigned user as the primary guardrail. Bengaluru is the closest to break-even; Hyderabad and Gurugram have the weakest night margins. Main risks: fixed-cost allocation assumptions; a relatively short post-launch observation window; possible seasonality and novelty; and refund linkage assumptions. The data supports a no-scale decision under the supplied cost sheet, not a permanent conclusion that night demand has no strategic value.',styles['Bodyx'])]
st += [Paragraph('6. AI judgment',styles['H2x']),Paragraph('AI was used to scaffold data-cleaning code, SQL, experiment summaries, dashboard structure, and report drafting. Outputs were checked by reconciling row counts, testing timezone conversion around the midnight boundary, verifying duplicate order IDs, comparing refund rows to parent orders, and independently recalculating fixed-cost allocation. One early AI-generated draft gave an incorrect night repeat rate (39.27%); the correct denominator is customers with at least one night order, yielding 85.72% after counting customers with two or more night orders. The final calculation was validated directly from customer-level order counts.',styles['Bodyx'])]
st += [Paragraph('Reproducibility: run `python analyze.py`, then `python build_database.py`; open the dashboard with `streamlit run dashboard/app.py`. Use `sql/analysis_queries.sql` against `zippto_analysis.db`.',styles['Smallx'])]
report.build(st)
print('Reports created')
