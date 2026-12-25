import urllib.request, urllib.parse, re, json, os, io
from concurrent.futures import ThreadPoolExecutor, as_completed
from bs4 import BeautifulSoup
from PIL import Image
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
BASE="https://www.asgharfurniture.ae"
ROOT="/home/user/asghar-furniture"
def get(p):
    req=urllib.request.Request(f"{BASE}/{p}/",headers={"User-Agent":UA})
    return urllib.request.urlopen(req,timeout=30).read().decode('utf-8','ignore')
def absu(src):
    if not src: return ""
    src=src.strip()
    if src.startswith("//"): return "https:"+src
    if src.startswith("/"): return BASE+src
    return src
def clean(t): return re.sub(r'\s+',' ',t or '').strip()
def cf_decode(hexstr):
    try:
        b=bytes.fromhex(hexstr); key=b[0]
        return ''.join(chr(x^key) for x in b[1:])
    except Exception: return "[email protected]"

raw=json.load(open('/tmp/static_v2_raw.json',encoding='utf-8'))

# ---- targeted patches ----
# About video
yt="https://www.youtube.com/embed/5u-RRYmQPng?autoplay=1&mute=1&controls=0&modestbranding=1&rel=0&playsinline=1&loop=1&playlist=5u-RRYmQPng"
for sec in raw['about']['sections']:
    if 'video' in sec['cls']:
        sec['blocks']=[{"t":"video","src":yt,"title":"About Asghar Furniture"}]

# Contact: quick action cards + showroom thumbs + cfemail decode
ch=get("contact"); cs=BeautifulSoup(ch,'html.parser')
emails={}
for el in cs.find_all(attrs={'data-cfemail':True}):
    emails[el.get('data-cfemail')]=cf_decode(el.get('data-cfemail'))
print("decoded emails:",emails)
qa=cs.find('section',class_=re.compile('quick-actions'))
actioncards=[]
if qa:
    for a in qa.find_all('a',href=True):
        imgs=a.find_all('img')
        icon=absu(imgs[0].get('src')) if imgs else ""
        arrow=absu(imgs[-1].get('src')) if len(imgs)>1 else ""
        strong=a.find('strong'); small=a.find('small')
        actioncards.append({"t":"actioncard","href":a.get('href'),"icon":icon,
                            "title":clean(strong.get_text(' ',strip=True)) if strong else "",
                            "text":clean(small.get_text(' ',strip=True)) if small else "",
                            "arrow":arrow})
for sec in raw['contact']['sections']:
    if 'quick-actions' in sec['cls']:
        sec['blocks']=actioncards
    if 'showrooms' in sec['cls']:
        thumbs=[]
        sr=cs.find('section',class_=re.compile('showrooms'))
        if sr:
            for btn in sr.find_all('button',class_=re.compile('thumbnail')):
                im=btn.find('img')
                if im: thumbs.append({"src":absu(im.get('src')),"label":btn.get('aria-label') or ''})
        sec['blocks']=[{"t":"branchthumbs","items":thumbs}] + sec['blocks']
# replace obfuscated email placeholders with decoded (contact page)
email_vals=[v for v in emails.values() if '@' in v]
if email_vals:
    em=email_vals[0]
    def fix_text(t):
        return t.replace('[email protected]',em) if isinstance(t,str) else t
    for sec in raw['contact']['sections']:
        for b in sec['blocks']:
            for k in ('text','q','a'):
                if k in b: b[k]=fix_text(b[k])
print("contact actioncards:",actioncards)
print("contact thumbs:",[(t['label'],t['src'].split('/')[-1]) for t in [b for s in raw['contact']['sections'] if 'showrooms' in s['cls'] for b in s['blocks'] if b['t']=='branchthumbs'][0]['items']] if True else "")

# ---- collect images + download ----
KEY={'enquiry/curtains':'curtains','enquiry/flooring':'flooring','enquiry/wallpapers':'wallpapers',
     'enquiry/wall-art':'wall-art','about':'about','contact':'contact',
     'frequently-asked-questions':'faq','shipping':'shipping','work-with-us':'work-with-us',
     'privacy-policy':'privacy-policy','terms-and-conditions':'terms','cookie-policy':'cookie'}
def sanitize(s):
    return re.sub(r'[^A-Za-z0-9\-]+','-',s).strip('-').lower() or 'image'
jobs={}  # src -> (dest, key)
def reg(src,path):
    if src and src not in jobs:
        base=sanitize(os.path.splitext(os.path.basename(urllib.parse.urlparse(src).path))[0])
        jobs[src]=(os.path.join(ROOT,'assets/img/pages2',f"{KEY[path]}-{base}.webp"), KEY[path])
for path,rec in raw.items():
    for sec in rec['sections']:
        for b in sec['blocks']:
            if b['t']=='img': reg(b['src'],path)
            elif b['t']=='actioncard': reg(b['icon'],path); reg(b['arrow'],path)
            elif b['t']=='branchthumbs':
                for it in b['items']: reg(it['src'],path)
print("unique images to download:",len(jobs))
def fetch(u):
    req=urllib.request.Request(urllib.parse.quote(u,safe=":/"),headers={"User-Agent":UA})
    return urllib.request.urlopen(req,timeout=40).read()
results={}; fails=[]
def run(item):
    src,(dest,key)=item
    rawb=fetch(src)
    im=Image.open(io.BytesIO(rawb)); ow,oh=im.size
    if im.mode!="RGB": im=im.convert("RGB")
    if ow>=1000: nw,q=1200,72
    elif ow>=500: nw,q=900,72
    else: nw,q=320,82
    if im.width>nw: im=im.resize((nw,round(im.height*nw/im.width)),Image.LANCZOS)
    os.makedirs(os.path.dirname(dest),exist_ok=True)
    im.save(dest,"WEBP",quality=q,method=4)
    return src,{"local":os.path.relpath(dest,ROOT),"w":ow,"h":oh}
with ThreadPoolExecutor(max_workers=8) as ex:
    futs={ex.submit(run,it):it[0] for it in jobs.items()}
    for f in as_completed(futs):
        try:
            src,info=f.result(); results[src]=info
        except Exception as e:
            fails.append((futs[f],str(e)[:120]))
print("downloaded:",len(results),"fails:",fails)

# ---- assemble pages v2 ----
pages=[]
for path,rec in raw.items():
    sections=[]
    for sec in rec['sections']:
        blocks=[]
        for b in sec['blocks']:
            nb=dict(b)
            if b['t']=='img':
                info=results.get(b['src'],{})
                nb['local']=info.get('local',''); nb['w']=info.get('w',0); nb['h']=info.get('h',0)
            elif b['t']=='actioncard':
                nb['icon_local']=results.get(b['icon'],{}).get('local','')
                nb['arrow_local']=results.get(b['arrow'],{}).get('local','')
            elif b['t']=='branchthumbs':
                nb['items']=[{**it,"local":results.get(it['src'],{}).get('local','')} for it in b['items']]
            blocks.append(nb)
        sections.append({"cls":sec['cls'],"blocks":blocks})
    # hero = first img of first hero-ish section
    hero=None
    for sec in sections:
        if 'hero' in sec['cls']:
            himgs=[b for b in sec['blocks'] if b['t']=='img']
            if himgs: hero={"local":himgs[0].get('local',''),"alt":himgs[0].get('alt',''),"w":himgs[0].get('w',0),"h":himgs[0].get('h',0)}
            break
    form=None
    for sec in sections:
        for b in sec['blocks']:
            if b['t']=='form': form={"fields":b['fields'],"submit":b['submit']}
    flat=[b for sec in sections for b in sec['blocks']]
    pages.append({"path":path,"name":rec['name'],"title":rec['title'],
                  "meta_description":rec['meta_description'],"hero":hero,
                  "sections":sections,"form":form,"blocks":flat,"banner":""})
pages.sort(key=lambda p:p['path'])
json.dump(pages,open(os.path.join(ROOT,'data/pages.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print("pages written:",[p['path'] for p in pages])
for p in pages:
    nimg=sum(1 for s in p['sections'] for b in s['blocks'] if b['t']=='img')
    print(f" {p['path']}: sections={len(p['sections'])} imgs={nimg} hero={bool(p['hero'])} form={bool(p['form'])}")
