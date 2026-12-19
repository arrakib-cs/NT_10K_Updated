from .common import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
def run():
    plt.rcParams.update({'font.family':'DejaVu Sans','svg.fonttype':'none','svg.hashsalt':'threshold','text.color':'#16374d','xtick.color':'#16374d','ytick.color':'#16374d'})
    f=plt.figure(figsize=(9,4.9))
    f.text(.052,.905,'Composite Ridge M1 decision rules   /   Reporting V2',size=16,weight='bold')
    f.text(.052,.84,'222 notices, 66 positives   •   Rows show provisional outcomes. Columns show predictions.',size=10)
    cases={r['policy']:r for r in read(ML+'decisions.csv') if r['model']=='T2.Ridge.A.M1'}
    for j,policy in enumerate(('default','development')):
        r=cases[policy]
        ax=f.add_axes([.105+j*.465,.185,.345,.53])
        m=np.array([int(r[k]) for k in ['tn','fp','fn','tp']]).reshape(2,2)
        ax.imshow(m,cmap='GnBu',vmin=0,vmax=160)
        cutoff='0.5' if not j else format(float(r[ACT]),'.6f')
        ax.set(xticks=[0,1],xticklabels=['Negative','Positive'],yticks=[0,1],yticklabels=['Met','Exceeded'])
        ax.set_title(('Development-selected' if j else 'Default')+'  ·  '+cutoff,pad=11,size=11,weight='bold')
        ax.tick_params(length=0,pad=6)
        for i,k in np.ndindex(m.shape):ax.text(k,i,str(m[i,k]),ha='center',va='center',size=17,color='white' if m[i,k]>90 else '#16374d')
        for side in ax.spines.values():side.set_visible(False)
        ax.text(.5,-.225,f"Recall {float(r['recall']):.2%}   /   Accuracy {float(r['accuracy']):.2%}",transform=ax.transAxes,ha='center',fontsize=10)
    data=read(AU+'figures.csv')
    for ext in ['png','svg']:
        buf=io.BytesIO()
        f.savefig(buf,format=ext,dpi=230,metadata={'Date':None} if ext=='svg' else {})
        write('14_Figures/14_decisions.'+ext,buf.getvalue())
        next(x for x in data if x['figure']=='14_decisions')[ext]=sha(buf.getvalue())
    write(AU+'figures.csv',csvbytes(data));plt.close(f)
if __name__=='__main__':run()
