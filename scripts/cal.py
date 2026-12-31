"""Movie calendar builder.
usage: python3 cal.py SITE_DIR YYYY-MM [layout.json] [--new slug,slug] [--old slug,slug]
- downloads the blankcalendarpages vertical1 image for the month into SITE_DIR/cal/
- reads Chris's Letterboxd RSS, downloads posters of that month's diary films into SITE_DIR/posters/
- films.json (SITE_DIR) holds film info; 'new' = wide US release that week (set via --new/--old)
- layout.json = current month doc from the artifact db ({cells:[35], tray:[], removed:[]}); placed films are never moved,
  only unplaced diary films are added. Writes SITE_DIR/months/YYYY-MM.json (the doc to db_write) and adds the month to months.json.
"""
import sys,os,json,re,subprocess,datetime as dt,calendar,io,xml.etree.ElementTree as E
from PIL import Image
site,month=sys.argv[1],sys.argv[2]; args=sys.argv[3:]
def opt(n):
    return args[args.index(n)+1].split(',') if n in args else []
layout_in=next((a for a in args if a.endswith('.json')),None)
if not layout_in and os.path.exists(f'{sys.argv[1]}/months/{sys.argv[2]}.json'): layout_in=f'{sys.argv[1]}/months/{sys.argv[2]}.json'
Y,M=map(int,month.split('-'))
UA=['-A','Mozilla/5.0']
def get(u): return subprocess.run(['curl','-sSfL','-m','40',*UA,u],capture_output=True,check=True).stdout
os.makedirs(site+'/cal',exist_ok=True); os.makedirs(site+'/posters',exist_ok=True)
# calendar background
mn=calendar.month_name[M]; bg=f'cal/{month}.jpg'
if not os.path.exists(f'{site}/{bg}'):
    open(f'{site}/{bg}','wb').write(get(f'https://blankcalendarpages.com/printable_calendar/vertical1/{mn}-{Y}-calendar-vertical1.jpg'))
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from template6 import build
    build(f'{site}/{bg}',f'{site}/{bg}')  # 6-row month -> Chris's 5-row template
import numpy as np
a=np.array(Image.open(f'{site}/{bg}').convert('L'))<160
cols=a[300:1500].mean(0); rows=a[:,30:150].mean(1)
def edges(v,th):
    out=[];
    for i,x in enumerate(v):
        if x>th and (not out or i-out[-1][-1]>3): out.append([i])
        elif x>th: out[-1].append(i)
    return [g[-1] for g in out[:-1]]+[out[-1][0]]
xs=edges(cols,.3); ys=[y for y in edges(rows,.6) if y>200]
first=dt.date(Y,M,1); off=(first.weekday()+1)%7; nrows=len(ys)-1
# films from RSS
ns={'l':'https://letterboxd.com'}
x=get('https://letterboxd.com/control_zee/rss/')
FJ=f'{site}/films.json'; films=json.load(open(FJ)) if os.path.exists(FJ) else {}
entries=[]
for i in reversed(list(E.fromstring(x).iter('item'))):
    g=lambda t:i.findtext(t,'',ns); d=g('l:watchedDate')
    if not d.startswith(month): continue
    if not g('l:filmTitle'): continue
    link=i.findtext('link'); slug=re.search(r'/film/([^/]+)/',link).group(1)
    key=slug; n=2
    while key in [e for e,_ in entries]: key=f'{slug}~{n}'; n+=1
    src=re.findall(r'src="([^"]+)"',i.findtext('description') or '')
    if slug not in films and src:
        im=Image.open(io.BytesIO(get(src[0]))).convert('RGB').resize((400,600),Image.LANCZOS)
        im.save(f'{site}/posters/{slug}.jpg',quality=88)
    f=films.setdefault(slug,{'title':g('l:filmTitle'),'year':g('l:filmYear'),'poster':f'posters/{slug}.jpg','new':False})
    entries.append((key,d))
for s in opt('--new'): films[s]['new']=True
for s in opt('--old'): films[s]['new']=False
json.dump(films,open(FJ,'w'),indent=1)
# layout
L=json.load(open(layout_in)) if layout_in else {}
# a film still faded (planned) on last month's calendar gets filled in there, never moved to this month
y,mo=map(int,month.split('-')); pm=f'{y-1}-12' if mo==1 else f'{y}-{mo-1:02d}'
PJ=f'{site}/months/{pm}.json'
if os.path.exists(PJ):
    P=json.load(open(PJ)); here=set(c for c in (L.get('cells') or []) if c); hit=False
    for k,d in list(entries):
        if k in P.get('planned',[]) and k in P.get('cells',[]) and k not in here:
            P['planned'].remove(k); P.setdefault('watched',{})[k]=d; entries.remove((k,d)); hit=True; print('filled in on',pm,k)
    if hit: json.dump(P,open(PJ,'w'),indent=1)
cells=L.get('cells') or [None]*35; tray=L.get('tray',[]); removed=L.get('removed',[])
keys=[k for k,_ in entries]; planned=[p for p in L.get('planned',[]) if p not in keys]  # logged planned films turn full opacity in place
deleted=L.get('deleted',[])
placed=set(c for c in cells if c)|set(tray)|set(removed)|set(deleted)
todo=[(k,d) for k,d in entries if k not in placed]
def row_of(d): return min((off+int(d[8:])-1)//7,4)
def cell_of(d): return off+int(d[8:])-1
base=lambda k:k.split('~')[0]
bulk=not any(cells)
if bulk:
    by=[[] for _ in range(5)]
    for k,d in todo: by[row_of(d)].append((k,d))
    for r in range(5):  # spill overflow: latest non-new films to next row
        while len(by[r])>7:
            olds=[e for e in by[r] if not films[base(e[0])]['new']] or by[r]
            e=olds[-1]; by[r].remove(e); by[min(r+1,4)].insert(0,e) if r<4 else tray.append(e[0])
    for r in range(5):
        new=[k for k,d in by[r] if films[base(k)]['new']]; old=[k for k,d in by[r] if not films[base(k)]['new']]
        free=[i for i in range(r*7,r*7+7) if not cells[i]]
        for k in reversed(new): cells[free.pop()]=k
        for k in old: cells[free.pop(0)]=k
else:
    for k,d in todo:
        r=row_of(d); rowc=range(r*7,r*7+7); free=[i for i in rowc if not cells[i]]
        if films[base(k)]['new'] and free: i=free[-1]
        elif free:
            # keep a blank between older films and that week's new-release group when there's room
            newish=lambda c:bool(c) and (c in planned or films.get(base(c),{}).get('new'))
            pref=[i for i in free if not (i%7<6 and newish(cells[i+1]))] or free
            # older films pack left to right after the week's other older films (Chris 2026-12-16)
            olds=[j for j in rowc if cells[j] and not newish(cells[j])]
            after=[i for i in pref if not olds or i>max(olds)]
            i=(after or pref)[0]
        else:
            fr=[i for i in range(35) if not cells[i]]
            if not fr: tray.append(k); continue
            t=cell_of(d); i=min(fr,key=lambda j:(abs(j-t),j<t))
        cells[i]=k
out={'month':month,'bg':bg,'xs':xs,'ys':ys[:6],'rows':nrows,'offset':off,'days':calendar.monthrange(Y,M)[1],
     'cells':cells,'tray':tray,'removed':removed,'deleted':deleted,'planned':planned,'watched':{**L.get('watched',{}),**{k:d for k,d in entries}}}
os.makedirs(site+'/months',exist_ok=True)
json.dump(out,open(f'{site}/months/{month}.json','w'),indent=1)
MJ=site+'/months.json'; ms=json.load(open(MJ)) if os.path.exists(MJ) else []
if month not in ms: ms=sorted(ms+[month]); json.dump(ms,open(MJ,'w'))
for i,c in enumerate(cells):
    if c: print(i, c, out['watched'].get(c,''), 'NEW' if films[base(c)]['new'] else '')
print('tray',tray,'xs',xs,'ys',ys)
