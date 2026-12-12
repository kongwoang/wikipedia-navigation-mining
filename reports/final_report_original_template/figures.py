"""Rebuild English vector figures from the study tables. The PDF files are bundled for LaTeX."""
import csv
from pathlib import Path
import matplotlib as mpl
mpl.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter,NullLocator

ROOT=Path(__file__).resolve().parent
INK,TEAL,BLUE,GOLD,RED,SLATE,PALE='#153951','#007567','#3f669b','#ac5b17','#a43755','#51657a','#dce5ed'
mpl.rcParams.update({'font.size':9,'pdf.fonttype':42,'axes.spines.right':False,'axes.spines.top':False,
    'axes.spines.left':False,'axes.edgecolor':PALE,'font.family':'DejaVu Sans',
    'xtick.color':SLATE,'ytick.color':SLATE,'text.color':INK,'axes.axisbelow':True,
    'grid.color':PALE,'grid.linewidth':.7,'xtick.major.size':2,'ytick.major.size':0,'axes.labelcolor':SLATE,
    'axes.titlecolor':INK,'axes.titlesize':10,'axes.titleweight':'bold'})


def data(name,**kwargs):
    with (ROOT/'tables'/(name+'.csv')).open(encoding='utf8') as f:
        return [r for r in csv.DictReader(f) if all(r[k]==v for k,v in kwargs.items())]


def save(fig,name):
    fig.savefig(ROOT/'report_assets'/(name+'.pdf'),bbox_inches='tight',pad_inches=.06,
                metadata={'CreationDate':None})
    plt.close(fig)


def degree():
    fig,a=plt.subplots(figsize=(6.6,2.65))
    for scope,name,color,ls in [('core','Original 9,947',GOLD,'dashed'),
                                ('enriched','Enriched 100,000',BLUE,'dashdot'),
                                ('full','All 1,300,130',TEAL,'solid')]:
        rows=data('ccdf',scope=scope,measure='out')
        a.step([int(r['minimum']) for r in rows],[float(r['share']) for r in rows],
               where='post',color=color,lw=2,ls=ls,label=name)
    a.set_xscale('log')
    a.set(xlim=(1,1000),ylim=(0,1.02),xlabel='Outgoing links per article, k (log scale)')
    a.set_xticks([1,2,5,10,20,50,100,200,500,1000],['1','2','5','10','20','50','100','200','500','1,000'])
    a.xaxis.set_minor_locator(NullLocator())
    a.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    a.grid(axis='y')
    a.set_title('Share of articles with at least k outgoing links',loc='left',pad=9)
    a.legend(frameon=False,loc='upper right')
    save(fig,'degree')


def budget():
    fig,a=plt.subplots(figsize=(6.65,2.75))
    a.set_xscale('log')
    a.axhline(.9,ls=':',color=SLATE,lw=1)
    a.text(1020,.925,'90% of full-graph Count',color=SLATE,fontsize=8.5)
    series=[('train_popularity','Prior traffic',TEAL,'o'),('observed_inlinks','Observed inlinks',BLUE,'D'),
            ('bfs','Breadth-first',GOLD,'s'),('random_frontier','Random frontier',RED,'^')]
    for k,label,col,m in series:
        rows=data('followup/budget_means',policy=k,month='2026-07')
        x=[int(r['budget']) for r in rows]
        y=[float(r['relative']) for r in rows]
        i=x.index(100000)
        a.plot(x[:i+1],y[:i+1],marker=m,label=label,color=col,ms=4,lw=1.6)
        a.plot(x[i:],y[i:],marker=m,color=col,ms=2.7,ls='--',lw=1.15)
    a.scatter(x[-1],y[-1],s=65,edgecolor=INK,facecolor='white',lw=1.6,zorder=6)
    a.annotate('500k',xy=(x[-1],y[-1]-.05),xytext=(490000,.57),ha='center',fontsize=8,
               arrowprops=dict(arrowstyle='->',color=SLATE,lw=.9))
    a.set_xticks([1000,5000,10000,25000,50000,100000,200000,500000],
                 ['1k','5k','10k','25k','50k','100k','200k','500k'])
    a.xaxis.set_minor_locator(NullLocator())
    a.set(ylim=(-.02,1.06),xlim=(850,610000),xlabel='Distinct articles fetched (log scale)')
    a.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    a.grid(axis='y')
    a.legend(ncol=2,frameon=False,loc='upper left',bbox_to_anchor=(0,.88),fontsize=8,handlelength=1.5,columnspacing=1)
    a.set_title('Closed NDCG@10 as a share of the full-graph reference',loc='left',pad=8)
    save(fig,'budget')

    fig,axes=plt.subplots(1,2,figsize=(6.6,2.05),sharey=True)
    for a,mode,title in zip(axes,('relative','open_relative'),('Closed lists','Open lists')):
        a.axhline(.9,ls=':',color=SLATE,lw=1)
        for key,label,col,marker in [('direct_out','Direct selection',TEAL,'o'),
                                     ('train_popularity','Traffic frontier',GOLD,'s')]:
            rows=data('followup/budget_means',month='2026-07',policy=key)
            early=[r for r in rows if 25000<=int(r['budget'])<=100000]
            a.plot([int(r['budget'])/1000 for r in early],[float(r[mode]) for r in early],
                   color=col,label=label,marker=marker,ms=4,lw=1.8)
        a.set(xticks=[25,50,75,100],ylim=(.43,1.02),xlabel='Pages fetched (thousands)')
        a.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
        a.set_title(title,loc='left',pad=6)
        a.grid(axis='y')
    axes[1].legend(frameon=False,loc='lower right',fontsize=8)
    save(fig,'catalog')


def sql_comparison():
    fig,axes=plt.subplots(1,2,figsize=(6.6,1.94),sharey=True)
    for ax,scope,title,color in zip(axes,("all","zero"),("All labeled sources","No training history"),(TEAL,RED)):
        rows=data("followup/paired_extra",scope=scope,rule="union",ref="count")
        for i,r in enumerate(sorted(rows,key=lambda r:r['month'])):
            y,lo,hi=[float(r[k]) for k in ('estimate','lo','hi')]
            ax.errorbar(i,y,yerr=[[y-lo],[hi-y]],fmt="o",color=color,capsize=4,lw=1.6,ms=5)
            ax.text(i,-.028 if y>0 else .028,f'{y:+.3f}',ha='center',va='center',fontsize=8.2,color=color)
        ax.set_xticks(range(5),['Jul','Aug','Sep','Oct','Nov'])
        ax.set(xlim=(-.5,4.5),ylim=(-.16,.16),yticks=[-.1,0,.1],yticklabels=['−.10','0','+.10'])
        ax.grid(axis='y')
        ax.axhline(0,color=SLATE,lw=.9)
        ax.set_title(title,loc='left',pad=6)
    fig.subplots_adjust(wspace=.10)
    save(fig,'sql_comparison')


def contrast():
    fig,a=plt.subplots(figsize=(6.4,1.95))
    for y,(key,label,color) in enumerate([('bfs_open-bfs_closed','RQ3   Open targets',TEAL),
         ('low_minus_rich_gain','RQ2   History interaction',BLUE),('count_ppr-count','RQ1   Add local PPR',BLUE)]):
        r,=data('contrasts',contrast=key,month='2026-07')
        lo,hi,d=[float(r[k]) for k in ('lower_family','upper_family','delta')]
        a.hlines(y,lo,hi,color=color,lw=2)
        a.scatter(d,y,c=color,s=34,zorder=3)
        a.text(hi+.003,y,f'{d:+.4f}',ha='left',va='center',weight='bold',color=color,fontsize=8.5,bbox=dict(fc='white',ec='none',pad=.6))
    a.axvline(0,c=SLATE,lw=.8,ls='--',zorder=1)
    a.set(xlim=(-.025,.105),ylim=(-.55,2.55))
    a.set_yticks([0,1,2],['RQ3   Open targets','RQ2   History interaction','RQ1   Add local PPR'])
    a.set_xticks([-.02,0,.02,.04,.06,.08,.10])
    a.set_xlabel('Paired difference in July NDCG@10')
    a.grid(axis='y')
    save(fig,'primary')


def decomposition():
    fig,a=plt.subplots(figsize=(6.5,2.0))
    overall=float(data('ranking',scope='all',model='count',month='2026-07')[0]['ndcg'])
    rows=data('curves',budget='100000',month='2026-07',policy='bfs')
    scores={r['mode']:float(r['ndcg']) for r in rows}
    d,o=scores['closed'],scores['open']
    for i,v in enumerate([d,o,overall]):
        a.barh(i,v,height=.48,color=[BLUE,TEAL,INK][i])
        a.text(v-.012,i,f'{v:.4f}',ha='right',va='center',color='white',weight='bold',fontsize=9)
    a.text(o+.018,1,f'+{o-d:.4f}   Allow all direct targets',va='center',color=TEAL,fontsize=8.8)
    a.annotate(f'+{overall-o:.4f}   Reach all sources',((o+overall)/2,1.52),
               ha='center',va='center',fontsize=8.3,color=INK)
    a.set(yticks=[0,1,2],yticklabels=['Closed','Open','Full graph'],xlim=(0,.735),ylim=(-.5,2.46))
    a.set_xticks([0,.1,.2,.3,.4,.5,.6,.7])
    a.set_xlabel('July NDCG@10 on the same labeled sources')
    save(fig,'decomposition')


def months():
    fig,a=plt.subplots(figsize=(6.45,2.6))
    for key,name,col,marker in [('bfs_open-bfs_closed','BFS, open minus closed',TEAL,'o'),
                   ('count_position-count','Add position',GOLD,'s'),('count_ppr-count','Add local PPR',BLUE,'D')]:
        rows=data('contrasts',contrast=key)
        vals=[float(r['delta']) for r in rows]
        lo=[v-float(r['lower95']) for r,v in zip(rows,vals)]
        hi=[float(r['upper95'])-v for r,v in zip(rows,vals)]
        offset={'o':0,'s':-.045,'D':.045}[marker]
        a.errorbar([i+offset for i in range(5)],vals,yerr=[lo,hi],lw=1.4,capsize=3,ms=4,color=col,marker=marker)
        a.text(4.18,vals[-1],name,va='center',color=col,fontsize=8.6,weight='bold',bbox=dict(fc='white',ec='none',pad=1))
    a.axhline(0,color=SLATE,lw=.8,xmax=.64)
    a.set(xlim=(-.22,6.6),ylim=(-.022,.093))
    a.set_xticks(range(5),['July','Aug','Sep','Oct','Nov'])
    a.set_title('Change in NDCG@10 relative to each comparison model',loc='left',pad=9)
    a.grid(axis='y')
    save(fig,'months')



def boundary():
    r,=data("coverage",sources="core",destinations="core")
    fig,a=plt.subplots(figsize=(6.5,1.04))
    points=[float(r[k])/float(r['clicks']) for k in ('linked_clicks','lost_boundary','absent_full')]
    x=0
    for val,label,col in zip(points,['Inside core','Outside core','No edge'],[INK,TEAL,GOLD]):
        a.barh(.5,val,left=x,height=.83,color=col,edgecolor="white")
        a.text(x+val/2,.63,f"{val:.2%}",ha="center",va="center",weight="bold",color="white",fontsize=10)
        a.text(x+val/2,.33,label,ha="center",va="center",color="white",fontsize=8.5)
        x+=val
    a.set(xlim=(0,1),ylim=(0,1))
    a.axis('off')
    save(fig,'boundary')


def panel():
    fig,a=plt.subplots(figsize=(6.6,2.7))
    for scope,label,col,m in [('common','Labeled all five months',TEAL,'o'),('monthly','All labeled this month',INK,'D'),
                              ('other','Intermittently labeled',GOLD,'s')]:
        rows=data('panel',scope=scope)
        y=[float(r['count']) for r in rows]
        a.plot(range(5),y,color=col,lw=1.8,marker=m,ms=4.5)
        a.text(4.16,y[-1],label,va='center',weight='bold',fontsize=8.7,color=col)
        for x,v in enumerate(y):
            a.text(x,v+.017,f'{v:.3f}',ha='center',fontsize=8,color=col)
    a.set(xlim=(-.35,6.8),ylim=(.47,.86))
    a.set_xticks(range(5),['July','Aug','Sep','Oct','Nov'])
    a.grid(axis='y')
    a.set_title('Full-graph Count by label availability, NDCG@10',loc='left',pad=9)
    save(fig,'panel')


def history():
    fig,axes=plt.subplots(ncols=2,figsize=(6.5,2.26),gridspec_kw={'wspace':.3})
    for a,model,name,col in zip(axes,['count_ppr','count_position'],['Local PPR','Link position'],[BLUE,TEAL]):
        rows=data('contributions',month='2026-07',model=model)
        a.axvline(0,lw=.9,color=SLATE)
        for i,r in enumerate(rows):
            v=float(r['delta'])
            a.hlines(i,min(0,v),max(0,v),color=col,lw=2.5)
            a.scatter(v,i,s=23,color=col,zorder=5)
            a.text(max(0,v)+.005,i,f"{v:+.4f}" if abs(v)>=.00005 else "≈ 0",color=col,va='center',fontsize=8.6)
        a.set(ylim=(3.55,-.55),xlim=(-.026,.104))
        a.set_yticks(range(4),['0','1–99','100–999','1,000+'] if a==axes[0] else [])
        a.set_xticks([-.02,0,.04,.08])
        a.set_title(name,loc='left',pad=6)
        a.grid(axis='y')
    fig.text(.5,-.115,'Change in July NDCG@10 after adding a prior to Count',ha='center',color=SLATE)
    save(fig,'history')



def seeds():
    fig,a=plt.subplots(figsize=(6.6,2.05))
    items=[('train_popularity','Prior traffic',TEAL),('observed_inlinks','Observed inlinks',BLUE),
           ('bfs','Breadth-first',GOLD),('random_frontier','Random frontier',RED)]
    for i,(key,name,col) in enumerate(items):
        scores=[float(r['ndcg']) for r in data('crawl',month="2026-07",mode="closed",policy=key,budget="100000")]
        a.hlines(i,min(scores),max(scores),lw=1.8,color=col)
        a.scatter(scores,[i+(j-4.5)*.055 for j in range(10)],s=17,ec='white',lw=.4,color=col,zorder=3)
        a.text(max(scores)+.015,i,f"{sum(scores)/len(scores):.4f}",va='center',color=col,weight='bold')
    a.set_yticks(range(4),[name for _,name,_ in items])
    a.set(ylim=(3.5,-.5),xlim=(.145,.749),xlabel="Closed NDCG@10 across ten starts (mean printed at right)")
    a.grid(axis="x")
    save(fig,'seeds')


def gaps():
    fig,a=plt.subplots(figsize=(6.6,2.17))
    full,=data("ranking",month="2026-07",model="count",scope="all")
    f,h=float(full["ndcg"]),float(full["ceiling"])
    policies=[("random_frontier","Random frontier"),("bfs","Breadth-first"),
              ("observed_inlinks","Observed inlinks"),("train_popularity","Traffic · static"),("expanded","Traffic · union")]
    labels=["Admission","Missed sources","Ordering","Missing links"]
    colors=[TEAL,INK,BLUE,GOLD]
    for i,(policy,name) in enumerate(policies):
        if policy=="expanded":
            rows=data("followup/traffic_july",graph="expanded")
            assert len(rows)==10
            d,o,f,h=[sum(float(r[k]) for r in rows)/len(rows) for k in ("closed","open","full","oracle")]
        else:
            rows=data("curves",month="2026-07",budget="100000",policy=policy)
            scores={r["mode"]:float(r["ndcg"]) for r in rows}
            d,o=scores["closed"],scores["open"]
        x=0
        for value,label,color in zip([o-d,f-o,h-f,1-h],labels,colors):
            a.barh(i,value,left=x,color=color,height=.73,label=label if i==0 else None)
            if value>.045:
                a.text(x+value/2,i,f"{value:.3f}".lstrip("0"),ha="center",va="center",
                       color="white",fontsize=8.1,weight="bold")
            x+=value
        assert abs(x-(1-d))<1e-12
        a.text(x+.013,i,f"{x:.3f}",va="center",weight="bold",fontsize=8.6)
    a.set_yticks(range(len(policies)),[name for _,name in policies])
    a.set(xlim=(0,.91),ylim=(4.55,-.55))
    a.set_xticks([])
    a.spines["bottom"].set_visible(False)
    a.legend(loc="lower right",bbox_to_anchor=(1.01,1),frameon=False,ncol=4,fontsize=8.15,
             columnspacing=1,handlelength=1,handletextpad=.4)
    save(fig,"gaps")



def course():
    rows=data('course/ranking')
    def score(name, month='07', scope='all'):
        r,=[r for r in rows if r['model']==name and r['month']=='2026-'+month and r['scope']==scope]
        return float(r['ndcg'])

    fig,(left,right)=plt.subplots(1,2,figsize=(7.05,2.55),gridspec_kw={'width_ratios':[1.22,1]})
    fig.subplots_adjust(wspace=.27,top=.79,bottom=.19)
    methods=[('cycle3','Short cycles',TEAL,'o'), ('count_position','Count + position',GOLD,'s'),
             ('n2v_weighted','Weighted node2vec',BLUE,'^')]
    for name,label,color,marker in methods:
        left.plot(range(4),[score(name,scope=k) for k in ['zero','low','medium','high']],
                  label=label,color=color,lw=1.7,marker=marker,ms=5)
        right.plot(range(5),[score(name,m,'zero') for m in ['07','08','09','10','11']],
                   color=color,lw=1.7,marker=marker,ms=5)
    for ax in (left,right):
        ax.grid(axis='y')
        ax.tick_params(labelsize=8.3)
    left.set_xticks(range(4),['0','1–99','100–999','≥1,000'])
    left.set(ylim=(.1,.94),yticks=[.2,.4,.6,.8],ylabel='NDCG@10')
    left.set_title('July by training transitions',loc='left',fontsize=9.4)
    right.set_xticks(range(5),['Jul','Aug','Sep','Oct','Nov'])
    right.set(ylim=(.20,.46),yticks=[.20,.25,.30,.35,.40,.45])
    right.set_title('No published history',loc='left',fontsize=9.4)
    fig.legend(*left.get_legend_handles_labels(),loc='upper center',ncol=3,frameon=False,
               bbox_to_anchor=(.5,1.11),fontsize=8.8,columnspacing=1.35,handletextpad=.5)
    save(fig,'course_history')

    fig,ax=plt.subplots(figsize=(6.9,2.55))
    comparisons=[('hits_root','hits_global','Rooted vs. global HITS'),
                 ('n2v_weighted','n2v_static','Weighted vs. static walks'),
                 ('n2v_static','ppr_local','Static walks vs. local PPR'),
                 ('count_position','markov','Position + count vs. Markov'),
                 ('combsum','markov','CombSUM vs. Markov'),
                 ('reciprocal','markov','Reciprocal vs. Markov'),
                 ('borda','markov','Borda vs. Markov')]
    ax.axvline(0,lw=1,color=SLATE)
    for i,(a,b,label) in enumerate(comparisons):
        r,=data('course/paired',a=a,b=b)
        d,lo,hi=[float(r[k]) for k in ('delta','lower95','upper95')]
        color=TEAL if d>0 else RED
        ax.plot([lo,hi],[i,i],color=color,lw=2)
        ax.scatter(d,i,color=color,s=22,zorder=3)
        ax.text(hi+.018,i,f'{d:+.3f}',va='center',fontsize=8.4,color=color,weight='bold')
    ax.set_yticks(range(len(comparisons)),[r[2] for r in comparisons])
    ax.set(ylim=(6.45,-.48),xlim=(-.4,.32),xlabel='July difference in NDCG@10')
    ax.grid(axis='x')
    save(fig,'course_effects')


if __name__=='__main__':
    for draw in (degree, boundary, contrast, history, decomposition, budget, sql_comparison, seeds, months, panel, gaps, course):
        draw()
