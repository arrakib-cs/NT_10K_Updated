from pathlib import Path
import json
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
from src.utils.core import KEY, EVENTS, DOCS, FIGURES, TABLES, AUDIT, save, require, digest
from src.data.dictionary import register


def annual_table(d):
    require(d.FORM_FKEY.str.strip().str.upper().eq('NT 10-K').all(),'Quarterly contamination')
    a=d.groupby('notice_year').agg(notices=(KEY,'size'),firms=('gvkey','nunique'),
        negative=('negative_provided_delay','sum'),missing_text=('missing_narrative','sum'),
        proxy_regression=('eligible_econometrics','sum'),proxy_ml=('eligible_prediction','sum')).reset_index()
    require(a.notices.sum()==len(d),'Missing year')
    return a


def render(annual,delay,folder):
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,
                         'axes.spines.right':False,'axes.spines.left':False,'svg.hashsalt':'nt10k'})
    fig,axes=plt.subplots(1,2,figsize=(12,4.9),gridspec_kw={'width_ratios':[1.6,1]})
    left,right=axes
    left.bar(annual.notice_year,annual.notices,color='#16486a',width=.8)
    left.plot(annual.notice_year,annual.proxy_ml,color='#bc5514',lw=2,label='Forecast comparison subset')
    left.set_ylabel('Notices')
    left.set_title('A    Annual notices by filing year',loc='left',pad=14,fontweight='bold')
    left.set_xticks(annual.notice_year.iloc[::4])
    peak=annual.loc[annual.notices.idxmax()]
    left.text(peak.notice_year,peak.notices+12,f'{peak.notices:,}',ha='center')
    left.set_ylim(0,annual.notices.max()*1.18)
    left.legend(loc='upper right',frameon=False)
    right.barh(delay.bin,delay.notices,color=['#ad451d']+['#15746f']*(len(delay)-1))
    right.invert_yaxis()
    right.set_xlabel('Notices')
    right.set_title('B    Recorded delay in days',loc='left',pad=14,fontweight='bold')
    for y,count in enumerate(delay.notices):
        right.text(count+delay.notices.max()*.022,y,f'{count:,}',va='center',fontsize=9)
    right.set_xlim(0,delay.notices.max()*1.29)
    for ax,axis in zip(axes,['y','x']):
        ax.set_axisbelow(True)
        ax.grid(axis=axis,color='#dae3e5')
        ax.tick_params(length=0,pad=6)
        getattr(ax,axis+'axis').set_major_formatter(StrMethodFormatter('{x:,.0f}'))
    fig.suptitle('NT 10-K notices and reported filing delays',x=.06,ha='left',fontsize=17,fontweight='bold')
    fig.subplots_adjust(left=.07,right=.99,wspace=.34,top=.79,bottom=.23)
    fig.text(.06,.035,f'All {annual.notices.sum():,} annual candidates. Delay uses the supplied due date and filing match. It does not establish a legal breach.',color='#3a4a56')
    fig.savefig(folder/'11_population.svg',metadata={'Date':None})
    fig.savefig(folder/'11_population.png',dpi=300)
    plt.close(fig)


def run():
    require(digest(EVENTS)==json.loads((AUDIT/'10_freeze.json').read_text())['sha256'],'Freeze changed')
    register()
    d=pd.read_csv(EVENTS,low_memory=False)
    nlp=json.loads((DOCS/'nlp_features.json').read_text())
    annual=annual_table(d)
    save(annual,TABLES/'11_annual.csv')
    delay=pd.cut(d.provided_delay,[-np.inf,-1,0,5,10,15,21,30,60,90,365,np.inf],
        labels=['Negative','0','1–5','6–10','11–15','16–21','22–30','31–60','61–90','91–365','Over 365'])
    dist=delay.value_counts(sort=False).rename_axis('bin').reset_index(name='notices')
    require(dist.notices.sum()==len(d),'Missing delay')
    save(dist,TABLES/'11_delay.csv')
    render(annual,dist,FIGURES)
    numerical=['provided_delay','provisional_resolution_days','prior_nt_count','prior_observed_count',
               'prior_mean_delay','history_days','repeat_filer',*nlp['structured'],*nlp['narrative']]
    stats=d[numerical].describe(percentiles=[.01,.25,.5,.75,.99]).T.rename_axis('variable').reset_index()
    stats['missing']=len(d)-stats['count']
    save(stats,TABLES/'11_summary.csv')
    valid=d[numerical].notna().astype(int)
    for name,values in [('correlation',d[numerical].corr()),('pair_n',valid.T@valid)]:
        save(values.rename_axis('variable').reset_index(),TABLES/f'11_{name}.csv')
    save(d.isna().sum().rename_axis('field').reset_index(name='blank_or_missing'),TABLES/'11_missing.csv')
    ind=d.groupby('ff12',dropna=False).agg(notices=(KEY,'size'),firms=('gvkey','nunique')).reset_index()
    ind['share_of_notices']=ind.notices/len(d)
    save(ind.sort_values('notices',ascending=False),TABLES/'11_industry.csv')
    reasons=d[nlp['reasons']]
    save(pd.DataFrame({'cue':reasons.columns,'flagged':reasons.sum().values,'evaluable':reasons.count().values,
                       'unknown':reasons.isna().sum().values,'share_evaluable':reasons.mean().values}),TABLES/'11_reasons.csv')
    save(d.groupby('repeat_filer').agg(notices=(KEY,'size'),firms=('gvkey','nunique'),
        mean_delay=('provided_delay','mean'),median_delay=('provided_delay','median'),
        usable_text=('word_count','count'),mean_words=('word_count','mean'),
        expectation_share=('filing_expectation','mean')).reset_index(),TABLES/'11_repeat.csv')
    print('Descriptive totals checked, dictionary and figure saved.' )
