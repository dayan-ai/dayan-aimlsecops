from pathlib import Path
import numpy as np, pandas as pd
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
from matplotlib.lines import Line2D
out=Path('figures');out.mkdir(exist_ok=True)
ink='#162F43';blue='#276596';green='#08796C';orange='#BC521F';slate='#577184';grid='#DCE3E6';gold='#DFAC4B'
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none','axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':slate,'axes.labelcolor':ink,'text.color':ink,'ytick.color':ink,'xtick.color':ink,'ytick.major.size':0,'xtick.major.size':3,'axes.axisbelow':True,'legend.frameon':False})
g=pd.read_csv('tables/grid_intervals.csv').set_index(['split','arm','loss','budget','packing','metric'])
def val(arm='M1',loss='random10',cap=100,pack='priority',metric='sc',split='test'):
    return g.loc[(split,arm,loss,cap,pack,metric),['mean','low','high']].to_numpy(float)
def fig(h=3.1):
    return plt.figure(figsize=(7.1,h),layout='constrained')
def save(f,name):
    for typ in ['pdf','svg','png']: f.savefig(out/(name+'.'+typ),dpi=600,facecolor='white')
    plt.close(f)
def axes(ax,xlabel,ylabel,top=100):
    ax.grid(axis='y',color=grid,lw=.7);ax.set_ylim(0,top);ax.set_xlabel(xlabel);ax.set_ylabel(ylabel)
def plot(ax,x,v,label,color,marker,ls):
    y,lo,hi=np.array(v).T*100
    ax.errorbar(x,y,yerr=np.array([y-lo,hi-y]).clip(0),fmt=marker,ls=ls,lw=1.6,color=color,markersize=5,capsize=3,elinewidth=1.1,label=label)
def dot(ax,i,v,c,mark='o'):
    a,l,h=v
    ax.errorbar(a,i,xerr=[[max(0,a-l)],[max(0,h-a)]],fmt=mark,color=c,markersize=5.2,elinewidth=1.4,capsize=3)
f=fig(2.9);ax=f.subplots()
arms=['B0','B1','B2','M1','M2'];y=np.arange(5);left=np.zeros(5)
for k,label,c,tc in [('sc','Supported',green,'white'),('error','Wrong',orange,'white'),('unsupported','Unsupported match',gold,ink),('unknown','Unknown','#a7c4da',ink),('unseen','Unseen','#d8ddde',ink)]:
    v=np.array([val(a,metric=k)[0] if k!='error' else (val(a,metric='fv')[0]*5+val(a,metric='fa')[0]*4)/9 for a in arms])*100
    ax.barh(y,v,left=left,height=.65,color=c,label=label)
    for i,u in enumerate(v):
        if u>=7:ax.text(left[i]+u/2,i,f'{u:.1f}',ha='center',va='center',color=tc,fontsize=8.2)
    left+=v
ax.set_yticks(y,['Time match  B0','Admission  B1','Stable IDs  B2','Case IDs  M1','Facts  M2']);ax.invert_yaxis();ax.set_xlim(0,100);ax.set_xlabel('Share of all committed writes (%)')
ax.legend(loc='lower center',bbox_to_anchor=(.41,1.01),ncol=5,fontsize=8.3,handlelength=1.1,columnspacing=1)
save(f,'01-outcomes')
f=fig(2.8);axs=f.subplots(1,2,gridspec_kw={'width_ratios':[1.7,1]})
frozen=pd.read_csv('tables/frozen.csv')
for ax,idx,labels,scale,lim,xlabel in [(axs[0],[0,2,3,4],['H1   Timing','H2   Coverage','H3   Loss','H4   Budget'],100,(-56,56),'Difference (percentage points)'),(axs[1],[1],['H2'],1,(0,.54),'Linkage AUC difference')]:
    ax.axvline(0,c=slate,lw=.8);ax.grid(axis='x',color=grid)
    ax.set_ylim(3.55,-.6);ax.set_xlim(*lim)
    for i,j in enumerate(idx):
        r=frozen.iloc[j];yy=i if scale==100 else 1.5
        dot(ax,yy,r[['effect','ci_low','ci_high']].to_numpy(float)*scale,blue)
        ax.plot(r.margin*scale,yy,'|',c=orange,ms=16,mew=2)
        ax.text(r.effect*scale,yy-.22,f'{r.effect*scale:+.2f}' if scale==100 else f'{r.effect:+.3f}',ha='center',va='bottom',fontsize=8)
    ax.set_yticks(range(4) if scale==100 else [1.5],labels)
    ax.set_xlabel(xlabel)
    if scale==1:ax.set_xticks([0,.1,.2,.3,.4,.5])
    ax.set_title('A   Rate contrasts' if scale==100 else 'B   Privacy contrast',loc='left',fontsize=10,weight='bold')
axs[1].legend(handles=[Line2D([],[],marker='o',c=blue,label='Estimate and 95% CI',ms=4),Line2D([],[],marker='|',c=orange,ls='',mew=2,ms=11,label='Decision margin')],loc='lower center',fontsize=8)
save(f,'02-contrasts')
f=fig(2.8);ax=f.subplots()
labels=['Different inputs','Same input','Without timing','Without counts','Without alias features']
for j,(a,c,m,title) in enumerate([('B2',blue,'o','Stable IDs'),('M1',orange,'s','Case IDs')]):
    for i,k in enumerate(['auc','same_auc','no_time','no_count','blind']):
        dot(ax,i+(j-.5)*.32,val(a,metric=k),c,m)
    ax.plot([],[],marker=m,ls='',c=c,label=title)
ax.set_yticks(range(5),labels);ax.set_ylim(4.55,-.55);ax.set_xlim(.46,1.025);ax.set_xticks(np.arange(.5,1.01,.1));ax.axvline(.5,ls='--',color=slate,lw=.9);ax.grid(axis='x',color=grid);ax.set_xlabel('Linkage ROC AUC   (0.50 = chance ranking)')
ax.legend(loc='upper center',ncol=2,bbox_to_anchor=(.5,1.22));save(f,'03-linkage')
f=fig(3.1);ax=f.subplots();axes(ax,'Share of capture records removed (%)','Supported writes (%)',104)
for loss,label,c,m,l in [('random','Uniform',orange,'o','-'),('authority','Authority block',blue,'s','--'),('burst','Global block',green,'^','-.')]:
    plot(ax,[0,5,10,20],[val(loss=k) for k in ['none']+[loss+str(v) for v in (5,10,20)]],label,c,m,l)
ax.legend(ncol=3,loc='lower left');ax.set_xticks([0,5,10,20]);save(f,'04-loss')
f=fig(3.1);axs=f.subplots(1,2)
for ax,metric,name in zip(axs,['sc','unseen'],['A   Supported writes','B   Unseen writes']):
    axes(ax,'Export cap (%)','Share of writes (%)' if metric=='sc' else '',100)
    ax.set_title(name,fontsize=10,weight='bold',loc='left')
    for pack,label,c,m,l in [('priority','Receipt first',blue,'o','-'),('bundle','Case bundles',orange,'s','--')]:
        plot(ax,[25,50,75,100],[val(cap=b,pack=pack,metric=metric) for b in (25,50,75,100)],label,c,m,l)
    ax.set_xticks([25,50,75,100])
axs[0].legend(loc='upper left',fontsize=8);save(f,'05-packing')
f=fig(2.8);ax=f.subplots();sub=pd.read_csv('tables/subgroups.csv',index_col=0)
for i,(k,name) in enumerate(zip(['1','2','4','valid','invalid'],['1 grant','2 grants','4 grants','Valid','Invalid'])):
    r=sub.loc[k];dot(ax,i,100*r[['mean','low','high']].values,green if i<3 else blue)
    ax.text(100*r.high+1,i,f'{r["mean"]*100:.1f}%',va='center',fontsize=8.6)
ax.set_yticks(range(5),['1 grant','2 grants','4 grants','Valid write','Invalid write']);ax.set_xlim(35,80);ax.set_ylim(4.5,-.5);ax.grid(axis='x',color=grid);ax.axhline(2.5,c=slate,lw=.8);ax.set_xlabel('Supported writes within each group (%)')
save(f,'06-subgroups')
