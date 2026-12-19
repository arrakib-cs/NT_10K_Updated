from .common import *
from NT10K_FINAL_SCIENTIFIC_VALIDATION.src import figures as f
from unittest.mock import patch
import matplotlib.pyplot as plt
from PIL import Image
def run():
    def record(rows,k,i):save(rows,'figure_replay',20)
    with patch.object(f,'dirs',{14:DIR[17]}),patch.object(f,'put',record):f.run()
    x=load('figure_replay')
    orig=tab('figures',17)
    print('equal to V2 except corrected decision chart',x[x.png!=orig.png].figure.tolist())
    assert set(x[x.png!=orig.png].figure)<=set(['14_decisions'])
    rows=[];navy='#153953';teal='#00776F'
    def start(title,note):
        global fig,ax
        fig,ax=plt.subplots(figsize=(8.4,4.8))
        fig.subplots_adjust(left=.14,right=.96,bottom=.20,top=.78)
        fig.text(.055,.90,title,fontsize=15,weight='bold');fig.text(.055,.837,note,fontsize=9)
        ax.grid(axis='y',color='#e4ebed');ax.set_axisbelow(True)
    def end(name,source):
        file=DIR[17]/name
        fig.savefig(file.with_suffix('.png'),dpi=230);fig.savefig(file.with_suffix('.svg'),metadata={'Date':None})
        plt.close(fig)
        rows.append(dict(figure=name,source=source,png=digest(file.with_suffix('.png')),svg=digest(file.with_suffix('.svg'))))
    start('How the filing clock changes classification','7,393 retained notices  •  Conditional calendar calculation before eligibility screening')
    v=load('joint_transitions').groupby(['nominal','rolled']).n.sum().reindex([(0,0),(0,1),(1,0),(1,1)],fill_value=0)
    bars=ax.bar(['Within → within','Within → late','Late → within','Late → late'],v,color=[navy,teal,teal,navy])
    assert np.array_equal(v,[p.get_height() for p in bars])
    ax.set(ylabel='Notices',ylim=(0,4400));ax.bar_label(bars,fmt='%d',padding=5);end('18_transitions','joint_transitions')
    ci=tab('intervals',12).query("metric=='roc_auc'").set_index('model')
    for tag,title,keys,labels,info in [('19_comparators','History and text already carry much of the signal',['T2.Ridge.A.M0','T2.Ridge.A.M1','B5.Ridge.A.M0','B5.Ridge.A.M1'],['Basic','Basic + M1','History and text','History, text + M1'],'222 matched notices'),('20_cold','Performance without usable prior outcomes',['cold.Ridge.B.M0','cold.Ridge.B.M2'],['Basic','Basic + C and I'], '105 notices without usable history')]:
        start(title,info+'  •  Pointwise 95% issuer bootstrap intervals')
        a=ci.loc[keys];assert np.allclose(a.value,tab('models',10).set_index('model').loc[keys].roc_auc)
        art=ax.errorbar(labels,a.value,yerr=[a.value-a.lower,a.upper-a.value],fmt='o',capsize=5,color=teal)
        assert np.allclose(np.asarray(art.lines[0].get_ydata(),float),a.value)
        ax.set(ylabel='ROC area',ylim=(.25,.80));ax.axhline(.5,ls=':',color=navy)
        end(tag,'V2 intervals')
    start('Supplied cumulative abnormal returns','Available cases by symmetric window  •  Pointwise 95% issuer intervals, varying denominators')
    d=load('car_windows').query("sample=='supplied' and group=='all'")
    for k,c,label in [('v',navy,'Value weighted'),('e',teal,'Equal weighted')]:
        a=d[d.benchmark==k].sort_values('window')
        line=ax.plot(a.window,a['mean']*100,color=c,label=f'{label}   n = {a.n.min():,}–{a.n.max():,}')[0]
        assert np.allclose(line.get_ydata(),100*a['mean'])
        ax.fill_between(a.window,a.lower*100,a.upper*100,color=c,alpha=.13)
    ax.set(xlabel='Trading days on each side of notice',ylabel='Mean supplied CAR (%)');ax.legend(frameon=False)
    end('21_returns','car_windows')
    start('Shared variation in the language measures','2,283 complete notices  •  C and I remain unvalidated disclosure candidates')
    ks=['I','C_context','I_context','late']
    for j,(k,label,c) in enumerate([('pearson','Raw',navy),('partial','Adjusted',teal)]):
        a=tab(k,8).set_index('variable').loc['C',ks].astype(float)
        bars=ax.bar(np.arange(4)+j*.34-.17,a,width=.33,label=label,color=c)
        assert np.allclose(a,[b.get_height() for b in bars])
    ax.set(xticks=range(4),xticklabels=['Integrity','Context C','Context I','Provisional late'],ylabel='Correlation with C',ylim=(-.10,.52));ax.legend(frameon=False)
    end('22_language','V2 pearson and partial')
    save(pd.concat([x,pd.DataFrame(rows)]),'figure_proof',20)
    sheet=Image.new('RGB',(1320,6*196),'#e1e9ef')
    for i,p in enumerate(sorted(DIR[17].glob('*.png'))):sheet.paste(Image.open(p).resize((326,188)),(330*(i%4),196*(i//4)))
    sheet.save(P/'charts.png')
if __name__=='__main__':run()
