"""Draw the measured checkpoints and the predeclared month-by-month contrasts."""
import csv
import os
from pathlib import Path

os.environ.setdefault('MPLCONFIGDIR', str(Path('.cache/matplotlib').resolve()))
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, NullLocator, FuncFormatter

OUT=Path(__file__).resolve().parents[1]/'reports/viwiki-2026/full-v1'
NAVY,BLUE,TEAL,ROSE,GOLD,MUTED='#152d46','#4164a1','#00796e','#af4764','#bc6717','#53677c'
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'text.color':NAVY,
    'axes.labelcolor':MUTED,'axes.titlecolor':NAVY,'xtick.color':MUTED,'ytick.color':MUTED,
    'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,
    'axes.edgecolor':'#cad7e0','axes.axisbelow':True,'grid.color':'#dfe9ee',
    'ytick.major.size':0,'xtick.major.size':3,'svg.hashsalt':'vi-full-v1'})


def read(name):
    with (OUT/(name+'.csv')).open() as f:
        return list(csv.DictReader(f))


def decimal(x,places=3):
    return f"{x:.{places}f}".replace('.',',')


def layout(kicker,title,footer):
    fig=plt.figure(figsize=(13,5.9))
    fig.text(.04,.927,kicker,fontsize=10,color=TEAL,weight='bold')
    fig.text(.04,.842,title,fontsize=17,weight='bold')
    fig.text(.04,.044,footer,fontsize=9.5,color=MUTED)
    return fig


def export(fig,name):
    fig.savefig(OUT/(name+'.png'),dpi=140)
    fig.savefig(OUT/(name+'.svg'),metadata={'Date':None})
    plt.close(fig)


def budget():
    fig=layout('01    /    NGÂN SÁCH CRAWL     •     THÁNG 7/2026',
               'Cùng ngân sách 100.000 bài, cách chọn bài quyết định độ phủ',
               'Trung bình qua 10 lần mô phỏng. Count toàn phần đạt 0,7012. Ưu tiên theo lượt đến dùng thêm Clickstream tháng 3–5.')
    a=fig.add_axes([.086,.235,.40,.47])
    b=fig.add_axes([.65,.235,.31,.47])
    styles=[('train_popularity','Lượt đến trong train',TEAL,'o'),('observed_inlinks','Liên kết vào đã thấy',BLUE,'D'),
            ('bfs','BFS',GOLD,'s'),('random_frontier','Ngẫu nhiên',ROSE,'^')]
    july=[r for r in read('curves') if r['month']=='2026-07']
    a.grid(axis='y')
    a.set_xscale('log')
    a.axhline(.9,c=MUTED,ls='--',lw=1.2)
    a.text(1000,.918,'Ngưỡng 90%',color=MUTED,va='bottom',fontsize=9)
    for i,(policy,label,col,marker) in enumerate(styles):
        rows=[r for r in july if r['policy']==policy and r['mode']=='closed']
        x=[int(r['budget']) for r in rows]
        y=[float(r['relative']) for r in rows]
        a.plot(x,y,color=col,label=label,marker=marker,lw=2,ms=5)
        b.text(-.018,3-i,label,ha='right',color=col,weight='bold',va='center')
        for offset,mode,color in [(.16,'closed',NAVY),(-.16,'open',TEAL)]:
            item,=[r for r in july if r['policy']==policy and r['budget']=='100000' and r['mode']==mode]
            score=float(item['ndcg'])
            b.barh(3-i+offset,score,height=.23,color=color)
            b.text(score+.012,3-i+offset,decimal(score,4),va='center',weight='bold',color=color)
    a.set(xlim=(800,610000),ylim=(-.02,1.04))
    a.set_xticks(x,['1k','5k','10k','25k','50k','100k','500k'])
    a.xaxis.set_minor_locator(NullLocator())
    a.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    a.set_xlabel('Số bài đã tải (thang log)',labelpad=8)
    a.set_title('Điểm đóng so với chuẩn toàn phần',loc='left',pad=16,weight='bold')
    b.set(xlim=(0,.8),ylim=(-.62,3.6),xticks=[],yticks=[])
    b.spines['bottom'].set_visible(False)
    b.set_title('NDCG@10 tại mốc 100.000 bài',loc='left',pad=16,weight='bold')
    b.legend(['Đóng','Mở'],frameon=False,ncol=2,loc='upper center',bbox_to_anchor=(.4,0))
    export(fig,'budget')


def effects():
    fig=layout('02    /    CHÊNH LỆCH NDCG@10     •     THÁNG 7–11/2026',
               'Lợi ích của việc mở tập đích lặp lại trong cả năm tháng',
               'Vạch ngang là khoảng bootstrap 95%. Tháng 7 có thêm khoảng 98,33% màu xám, hiệu chỉnh ba so sánh chính. Mỗi tháng dùng cùng dự đoán.')
    data=read('contrasts')
    specs=[('count_ppr-count','RQ1   Thêm PPR vào Count',BLUE),
           ('low_minus_rich_gain','RQ2   Nhóm ít trừ nhiều lịch sử',ROSE),
           ('bfs_open-bfs_closed','RQ3   Mở trừ đóng, BFS 100K',TEAL)]
    for j,(key,title,col) in enumerate(specs):
        a=fig.add_axes([.075+.318*j,.21,.267,.48])
        a.axvline(0,lw=1,c=MUTED)
        rows=[r for r in data if r['contrast']==key]
        for i,r in enumerate(rows):
            y=4-i
            if i==0:
                a.hlines(y,float(r['lower_family']),float(r['upper_family']),lw=8,color='#cbd5df')
            a.hlines(y,float(r['lower95']),float(r['upper95']),color=col,lw=2.5)
            a.scatter(float(r['delta']),y,color=col,s=50,zorder=3)
        a.set_yticks(range(5),['T11','T10','T9','T8','T7'] if not j else [])
        a.set(ylim=(-.5,4.5),xlim=(-.036,.024) if j<2 else (-.006,.091))
        a.set_xticks([-.03,-.015,0,.015] if j<2 else [0,.025,.05,.075])
        a.xaxis.set_major_formatter(FuncFormatter(lambda x,pos: decimal(x) if x else '0'))
        a.grid(axis='y')
        a.set_title(title,loc='left',pad=19,weight='bold',fontsize=11)
    export(fig,'effects')


if __name__=='__main__':
    budget()
    effects()
