from .panel import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
from sklearn.metrics import roc_curve,precision_recall_curve
blue='#17486A';green='#00796F';rust='#BB552F';gray='#617786'
def run():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,
        'axes.spines.left':False,'axes.edgecolor':'#b5c6ce','axes.titleweight':'bold','axes.titlecolor':blue,'axes.labelcolor':blue,
        'svg.hashsalt':'NTannual','svg.fonttype':'none','legend.frameon':False,'pdf.fonttype':42})
    g=frame();s=g[g.complete]
    m=get('results');q=get('contrasts')
    f=get('intervals');z=get('predictions',P)
    prefix='matched.Ridge.A.'
    keys=[prefix+'M0','matched.Ridge.reference.Old',prefix+'M1']
    colors=[gray,rust,green];labels=['No score','Count-based M1','Reliability M1']
    files=[]
    def plot(n,title,foot,fn,cols=1,large=False):
        fig,axes=plt.subplots(1,cols,figsize=(9.25,6.3 if large else 4.9),squeeze=False)
        fig.subplots_adjust(left=.185 if large else .105,right=.94,bottom=.235 if not large else .18,top=.81,wspace=.34)
        fig.text(.055,.93,f'FIGURE  {n:02}     /     ANNUAL NT 10-K     •     HISTORICAL ANALYSIS',color=green,fontsize=9,weight='bold')
        fig.text(.055,.852,title,fontsize=15,weight='bold',color=blue)
        fig.text(.055,.045,foot,fontsize=9,color=gray)
        for ax in axes.ravel():ax.set_axisbelow(True);ax.grid(axis='y',color='#dae3e8',lw=.65);ax.tick_params(length=0,pad=6)
        fn(axes[0] if cols>1 else axes[0,0])
        for ext in ['png','svg']:
            path=FIG/f'Figure_{n:02}.{ext}'
            fig.savefig(path,dpi=325,metadata=({'Date':None} if ext=='svg' else {'Software':'Matplotlib'}))
        files.append(dict(number=n,title=title,note=foot));plt.close(fig)
    def hist(ax,cols,names,palette):
        for k,label,color in zip(cols,names,palette):
            x=s[k].dropna().values
            ax.hist(x,bins=np.linspace(0,1,21),weights=np.full(len(x),1/len(x)),histtype='step',lw=2,label=label,color=color)
        ax.set_xlim(-.01,1.01);ax.yaxis.set_major_formatter(PercentFormatter(1,0));ax.set_xlabel('Score');ax.legend(loc='upper center',ncol=len(cols))
        ax.set_ylim(top=ax.get_ylim()[1]*1.25)
    for n,cols,names,palette,title in [(1,['TIMELINESS_OLD','TIMELINESS_NEW'],['Count penalty','Prior success rate'],colors[1:],'Historical count penalty and filing reliability'),(2,['TRUST_SCORE_OLD','M1'],labels[1:],colors[1:],'How the equal-weight score changes'),(3,['C','T','I'],['Credibility','Timeliness','Integrity'],[blue,green,rust],'Raw component distributions')]:
        plot(n,title,'2,283 matched observations. Bins span 0.05. The count penalty uses visible prior periods.',lambda ax:hist(ax,cols,names,palette))
    def heat(ax):
        d=s[['C','TIMELINESS_OLD','T','I','TRUST_SCORE_OLD','M1']].corr()
        names=['C','Old T','New T','I','Old M1','New M1']
        im=ax.imshow(d,cmap='BrBG',vmin=-1,vmax=1);ax.grid(False)
        ax.set_xticks(range(6),names);ax.set_yticks(range(6),names)
        for i in range(6):
            for j in range(6):ax.text(j,i,f'{d.iloc[i,j]:.2f}',ha='center',va='center',color='white' if abs(d.iloc[i,j])>.6 else blue)
        ax.figure.colorbar(im,ax=ax,shrink=.85)
    plot(4,'Correlations on identical observations','Pearson correlations. Components are raw and composites use retrospective bounds.',heat,large=True)
    for n,k,t in [(5,'delta_T','Change in Timeliness by notice year'),(6,'delta_score','Change in Trust Score by notice year')]:
        def year(ax):
            v=get('year_differences')
            ax.bar(v.year,v[k],color=np.where(v[k]>=0,green,rust));ax.axhline(0,color=gray,lw=1);ax.set_ylabel('Mean change')
        plot(n,t,'Reliability version minus count version. Matched notices only. Yearly sample sizes vary.',year)
    def curves(ax):
        for key,c,l in zip(keys,colors,labels):
            d=z[z.model==key]
            if mode==7:
                x,y,_=roc_curve(d.y,d.p)
            elif mode==8:
                y,x,_=precision_recall_curve(d.y,d.p)
            else:
                a=d.groupby(pd.qcut(d.p,5,duplicates='drop'),observed=True)[['p','y']].mean();x,y=a.p,a.y
            ax.plot(x,y,label=l,lw=2,color=c,marker='o' if mode==10 else None)
        if mode!=8:
            r=.55 if mode==10 else 1;ax.plot([0,r],[0,r],ls='--',color=gray,lw=1)
        else:ax.axhline(d.y.mean(),ls='--',color=gray)
        ax.set_xlabel({7:'False positive rate',8:'Recall',10:'Mean predicted risk'}[mode]);ax.set_ylabel({7:'True positive rate',8:'Precision',10:'Observed rate'}[mode])
        ax.legend(fontsize=9,loc='upper left' if mode!=8 else 'upper right')
    for mode in [7,8,10]:
        plot(mode,{7:'ROC curves',8:'Precision and recall',10:'Calibration by predicted risk'}[mode],'Structured ridge, 222 evaluation notices. '+('Five equal-frequency groups per model.' if mode==10 else 'Dashed line shows the reference.'),curves)
    def conf(axes):
        for ax,key,l in zip(axes,keys,labels):
            r=m[m.model==key].iloc[0];v=np.array([[r.tn,r.fp],[r.fn,r.tp]])
            ax.grid(False);ax.imshow(v,cmap='Blues',vmin=0,vmax=156)
            ax.set_xticks([0,1],['0','1']);ax.set_yticks([0,1],['0','1'])
            ax.set_title(l,fontsize=10);ax.set_xlabel('Predicted');ax.set_ylabel('Observed')
            for i,j in np.ndindex(2,2):ax.text(j,i,str(v[i,j]),ha='center',va='center',fontsize=17,color='white' if v[i,j]>85 else blue)
    plot(9,'No positive classifications at the 0.50 threshold','Counts for structured ridge on 222 observations. Ranking metrics use continuous risks.',conf,3)
    def old(ax):
        a=m.query("scope=='matched' and (family=='A' and spec=='M1' or family=='reference' and spec=='Old')").pivot(index='algorithm',columns='spec',values='log_loss')
        for i,r in enumerate(a.itertuples()):ax.plot([r.Old,r.M1],[i,i],color='#abbcc5',lw=2)
        for k,c,l in [('Old',rust,labels[1]),('M1',green,labels[2])]:ax.scatter(a[k],range(len(a)),label=l,color=c,zorder=3)
        ax.set_yticks(range(len(a)),a.index);ax.set_xlabel('Log loss');ax.figure.legend(loc='upper right',bbox_to_anchor=(.955,.963),ncol=2,fontsize=9)
    plot(11,'Count-based and reliability scores across learners','Lower log loss is preferable. Algorithms use identical outcomes and test rows.',old,large=True)
    def ablate(ax):
        for fam,label,col in [('A','Composite',blue),('B','Separate',green)]:
            v=m[(m.algorithm=='Ridge')&(m.scope=='matched')&(m.family==fam)]
            ax.plot(v.spec,v.log_loss,color=col,marker='o',label=label)
        ax.set_ylabel('Log loss');ax.legend(loc='lower right')
    plot(12,'Eight ridge configurations','Composite and separate features coincide when only one component is added.',ablate)
    def forest(ax,d,names,col='difference'):
        ax.grid(axis='y',visible=False);ax.axvline(0,color=gray,lw=1,ls='--')
        for i,r in enumerate(d.itertuples()):
            v=getattr(r,col);ax.plot([r.low,r.high],[i,i],color=gray,lw=1.3)
            ax.scatter(v,i,color=green if v<0 else rust,s=30,zorder=3)
        ax.set_yticks(range(len(d)),names);ax.invert_yaxis();ax.set_xlabel('Change in test log loss')
    for n,k,name in [(13,'T','Timeliness'),(14,'C','Credibility'),(15,'I','Integrity')]:
        v=q[(q.family=='A')&(q.component==k)&(q.end=='M1')&(q.metric=='log_loss')]
        plot(n,'Adding '+name+' to the two-component score','Full M1 minus '+v.start.iloc[0]+'. Negative favors inclusion. Pointwise 95% issuer intervals.',lambda ax:forest(ax,v,v.algorithm),large=True)
    v=q.query("family=='A' and algorithm=='Ridge' and metric=='log_loss' and component!='CTI'").sort_values(['component','start'])
    plot(16,'All twelve one-component additions','Structured ridge. Negative favors the larger configuration. Pointwise 95% issuer intervals.',lambda ax:forest(ax,v,v.component+'   '+v.start+' → '+v.end),large=True)
    def perf(ax):
        d=f[f.model.isin(m.query("scope=='matched' and family=='A' and spec=='M1'").model)&(f.metric=='roc_auc')]
        for i,r in enumerate(d.itertuples()):
            ax.plot([r.low,r.high],[i,i],color=gray,lw=1.4);ax.scatter(r.estimate,i,color=green,zorder=3)
        ax.set_yticks(range(len(d)),d.model.str.split('.').str[1]);ax.axvline(.5,ls='--',color=rust);ax.set_xlabel('ROC-AUC')
    plot(17,'M1 discrimination and uncertainty','2,000 paired issuer resamples. Intervals condition on trained models.',perf,large=True)
    def coverage(ax):
        v=g[g.main];x=[v[k].count() for k in ['C','T','I','T_1','T_3','T_5','M1','T_VERIFIED']]
        labs=['C','T','I','T 1y','T 3y','T 5y','M1','Verified T']
        ax.bar(labs,x,color=green,label='Observed');ax.bar(labs,len(v)-np.array(x),bottom=x,color='#dce6eb',label='Missing')
        for i,a in enumerate(x):ax.text(i,a+85,f'{a:,}',ha='center',fontsize=9)
        ax.legend(ncol=2,loc='upper left');ax.set_ylim(0,7300)
    plot(18,'Coverage depends on observable history','Available among 5,861 screened notices. Verified T has no signed denominator.',coverage)
    save(sorted(files,key=lambda x:x['number']),'figures')
if __name__=='__main__':run()

