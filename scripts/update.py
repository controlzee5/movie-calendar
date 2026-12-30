"""Daily job: add this month's new Letterboxd diary watches to the calendar, then fill poster requests."""
import os,sys,json,re,subprocess,datetime as dt
from zoneinfo import ZoneInfo
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
today=dt.datetime.now(ZoneInfo('America/New_York')).date()
months=[today.strftime('%Y-%m')]
if today.day<=3:  # keep catching late logs for last month for a few days
    months.insert(0,(today.replace(day=1)-dt.timedelta(days=1)).strftime('%Y-%m'))
for m in months:
    if m!=months[-1] and not os.path.exists(f'{root}/months/{m}.json'): continue
    r=subprocess.run([sys.executable,f'{root}/scripts/cal.py',root,m],capture_output=True,text=True)
    print(m,r.stdout[-2000:],r.stderr[-2000:])
# requests typed into the page
RJ=f'{root}/requests.json'
reqs=json.load(open(RJ)) if os.path.exists(RJ) else []
films=json.load(open(f'{root}/films.json'))
for q in reqs:
    if q.get('done'): continue
    t=q['text'].strip()
    b=re.search(r'https?://boxd\.it/\w+',t)
    if b:  # Letterboxd app share links are boxd.it short links: follow the redirect
        r=subprocess.run(['curl','-sIL','-m','30','-A','Mozilla/5.0','-o','/dev/null','-w','%{url_effective}',b.group(0)],capture_output=True,text=True)
        t=r.stdout.strip() or t
    m=re.search(r'letterboxd\.com/(?:[^/]+/)?film/([^/?#]+)',t)
    cands=[m.group(1)] if m else []
    if not m:
        y=re.search(r'\b(19|20)\d{2}\b',t); base=re.sub(r'[^a-z0-9]+','-',re.sub(r'\b(19|20)\d{2}\b','',t.lower()).replace("'",'')).strip('-')
        cands=([f'{base}-{y.group(0)}'] if y else [])+[base]
    slug=None
    for c in cands:
        if c in films: slug=c; break
        r=subprocess.run([sys.executable,f'{root}/scripts/addfilm.py',root,c],capture_output=True,text=True)
        if r.returncode==0: slug=c; films=json.load(open(f'{root}/films.json')); break
    if not slug: q['note']='not found on Letterboxd; try pasting the film link'; continue
    mp=f"{root}/months/{q.get('month')}.json"
    if os.path.exists(mp):
        d=json.load(open(mp)); i=q.get('cell')
        TJ=f'{root}/tray.json'
        if slug in d['cells'] or slug in d.get('tray',[]) or (os.path.exists(TJ) and slug in json.load(open(TJ))):  # already on this month (e.g. re-requested by title)
            q['done']=True; q['film']=slug; q.pop('note',None); continue
        if i is not None and i<len(d['cells']) and not d['cells'][i]: d['cells'][i]=slug
        else:
            TJ=f'{root}/tray.json'; tr=json.load(open(TJ)) if os.path.exists(TJ) else []
            if slug not in tr: tr.append(slug); json.dump(tr,open(TJ,'w'),indent=1)
        json.dump(d,open(mp,'w'),indent=1)
    q['done']=True; q['film']=slug; q.pop('note',None)
json.dump(reqs,open(RJ,'w'),indent=1)
