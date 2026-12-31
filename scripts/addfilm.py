"""usage: python3 addfilm.py SITE_DIR letterboxd-slug  -> downloads default poster + adds to films.json; prints title/year"""
import sys,json,re,subprocess,io,os,html
from PIL import Image
site,slug=sys.argv[1],sys.argv[2]
get=lambda u:subprocess.run(['curl','-sSfL','-m','40','-A','Mozilla/5.0',u],capture_output=True,check=True).stdout
p=get(f'https://letterboxd.com/film/{slug}/').decode('utf-8','replace')
m=re.search(r'"image":"(https://a\.ltrbxd\.com/[^"]+)"',p) or re.search(r'https://a\.ltrbxd\.com/resized/[^"?]+-0-600-0-900-crop\.jpg[^"]*',p)
src=m.group(1) if m.lastindex else m.group(0)
t=re.search(r'<meta property="og:title" content="([^"]+)"',p).group(1); t=html.unescape(t)
m=re.match(r'(.*) \((\d{4})\)$',t); title,year=(m.group(1),m.group(2)) if m else (t,'')
Image.open(io.BytesIO(get(src))).convert('RGB').resize((400,600),Image.LANCZOS).save(f'{site}/posters/{slug}.jpg',quality=88)
FJ=f'{site}/films.json'; f=json.load(open(FJ))
f[slug]={'title':title,'year':year,'poster':f'posters/{slug}.jpg','new':False}; json.dump(f,open(FJ,'w'),indent=1)
print(title,year)
