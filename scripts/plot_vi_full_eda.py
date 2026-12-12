"""Render descriptive charts directly from the released EDA tables."""
import csv
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(".cache/matplotlib").resolve()))
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, LogLocator, NullLocator

PATH = Path(__file__).resolve().parents[1] / "reports/viwiki-2026/research"
INK, TEAL, GOLD, BLUE, MUTED = '#152d46','#007870','#efae48','#4067ab','#506478'
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':10.5,'text.color':INK,
    'axes.labelcolor':MUTED, 'xtick.color':MUTED,'ytick.color':MUTED,
    'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,
    'axes.edgecolor':'#ced9df','axes.axisbelow':True,'grid.color':'#dfebef',
    'ytick.major.size':0,'xtick.major.size':3,'svg.hashsalt':'viwiki-eda-1'})


def load(name, **filters):
    with (PATH / f'{name}.csv').open() as f:
        return [r for r in csv.DictReader(f) if all(r[k]==v for k,v in filters.items())]


def frac(x, places=1):
    return f'{100*x:.{places}f}%'.replace('.',',')


def layout(section, title, foot):
    fig, ax = plt.subplots(1,2,figsize=(13,5.6))
    fig.subplots_adjust(left=.078,right=.96,bottom=.20,top=.71,wspace=.31)
    fig.text(.037,.925,'WIKIPEDIA TIẾNG VIỆT     /     '+section,fontsize=10,color=TEAL,weight='bold')
    fig.text(.037,.837,title,fontsize=18,weight='bold')
    fig.text(.037,.036,foot,color=MUTED,fontsize=9.5)
    return fig,ax


def save(fig,name):
    for ext in ['png','svg']:
        fig.savefig(PATH / (name+'.'+ext),dpi=150,metadata={'Date':None} if ext=='svg' else {})
    plt.close(fig)


def structure():
    fig,(a,b)=layout('01     /     ĐỒ THỊ VÀ LƯU LƯỢNG',
        'Bậc ra của bài trong mẫu cao hơn trên toàn đồ thị',
        'Bản lưu 01/05/2026. Bậc ra tính trên toàn đồ thị, kể cả đích ngoài mẫu. Lượt chuyển lấy từ Clickstream tháng 3–5/2026.')
    a.set_title('Tỷ lệ bài có ít nhất k liên kết ra',loc='left',weight='bold',fontsize=12,pad=15)
    for scope,label,col in [('core','Lõi 9.947',GOLD),('enriched','Mẫu 100K',BLUE),('full','Toàn bộ',TEAL)]:
        rows=load('ccdf',measure='out',scope=scope)
        a.step([int(r['minimum']) for r in rows],[float(r['share']) for r in rows],where='post',
               lw=2.5,c=col,label=label)
    a.set_xscale('log')
    a.set_xticks([1,10,100,1000],['1','10','100','1.000'])
    a.xaxis.set_minor_locator(NullLocator())
    a.set(xlim=(1,1000),ylim=(0,1.02),xlabel='Số liên kết ra k (thang log)')
    a.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    a.grid(axis='y')
    a.legend(frameon=False,loc='upper right')
    b.set_title('Tỷ lệ lượt chuyển từ các nguồn nhiều click nhất',loc='left',weight='bold',fontsize=12,pad=15)
    rows=[r for r in load('concentration',unit='sources') if .01<=float(r['top_fraction'])<=.5]
    b.bar(range(len(rows)),[float(r['share']) for r in rows],color=[BLUE,TEAL,TEAL,TEAL,TEAL],width=.68)
    for i,r in enumerate(rows):
        share=float(r['share'])
        b.text(i,share+.023,frac(share),ha='center',weight='bold')
    b.set_xticks(range(len(rows)),[frac(float(r['top_fraction']),0) for r in rows])
    b.set(ylim=(0,1.09),xlabel='Tỷ lệ trong 42.238 nguồn có lịch sử')
    b.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    b.grid(axis='y')
    save(fig,'structure')


def coverage():
    fig,(a,b)=layout('02     /     ĐỘ PHỦ VÀ NHÃN QUAN SÁT',
        'Đích ngoài mẫu và bài thiếu lịch sử tạo ra hai giới hạn khác nhau',
        'Trái · 5.104.662 lượt từ nguồn lõi, tháng 3–5/2026. Phải · Nguồn có 5–500 liên kết ra trên đồ thị tháng 5. Nhãn là lượt chuyển được công bố.')
    a.set_title('Lượt chuyển từ cùng nhóm nguồn lõi',loc='left',weight='bold',fontsize=12,pad=15)
    for i,r in enumerate(load('coverage',sources='core')):
        start=0
        for key,col in [('linked_clicks',TEAL),('lost_boundary',GOLD),('absent_full','#d4dfe9')]:
            f=int(r[key])/int(r['clicks'])
            a.barh(2-i,f,left=start,height=.56,color=col)
            if f:
                a.text(start+f/2,2-i,frac(f),ha='center',va='center',weight='bold',
                       color='white' if col==TEAL else INK,fontsize=10)
            start+=f
    a.set_yticks([2,1,0],['Lõi','100K','Toàn bộ'])
    a.set(xlim=(0,1),ylim=(-.6,2.6))
    a.set_xticks([])
    a.spines['bottom'].set_visible(False)
    a.legend(['Khớp cạnh','Đích ngoài mẫu','Thiếu cạnh tĩnh'],ncol=3,loc='upper center',
             bbox_to_anchor=(.5,.01),frameon=False,fontsize=9.5,handlelength=1,columnspacing=1)
    b.set_title('Tỷ lệ nguồn có nhãn tháng 5',loc='left',weight='bold',fontsize=12,pad=15)
    for i,r in enumerate(load('availability',scope='degree_5_500')):
        f=float(r['fraction'])
        b.hlines(i,0,f,color='#b9cbdb',lw=2.5)
        b.scatter(f,i,s=85,c=TEAL if i else BLUE,zorder=3)
        b.text(f+.035,i,frac(f,2),va='center',weight='bold',fontsize=10)
    b.set_yticks(range(4),['0','1–99','100–999','≥ 1.000'])
    b.set(xlim=(0,1.23),ylim=(-.6,3.6),xlabel='Nhóm theo lượt chuyển đi trong tháng 3–4')
    b.set_xticks([])
    b.spines['bottom'].set_visible(False)
    save(fig,'coverage')


if __name__=='__main__':
    structure()
    coverage()
