import re, io, os, json, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from bs4 import BeautifulSoup
from PIL import Image

ROOT='/home/user/asghar-furniture'
BASE="https://www.asgharfurniture.ae"
UA={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36'}
def absu(src):
    if not src: return ""
    src=src.strip()
    if src.startswith("//"): return "https:"+src
    if src.startswith("/"): return BASE+src
    return src
def clean(t): return re.sub(r'\s+',' ',t or '').strip()

def extract_blocks(sec):
    blocks=[]; covered=set()
    def covered_or_mark(el):
        ids=[id(x) for x in el.descendants]
        if any(i in covered for i in ids): return True
        covered.update(ids); covered.add(id(el)); return False
    for el in sec.find_all(True):
        if id(el) in covered: continue
        name=el.name
        if name=='img':
            covered_or_mark(el)
            src=absu(el.get('src') or el.get('data-src') or '')
            if src: blocks.append({"t":"img","src":src,"alt":(el.get('alt') or '').strip()})
        elif name in ('h1','h2','h3','h4','p'):
            if covered_or_mark(el): continue
            txt=clean(el.get_text(' ',strip=True))
            if txt: blocks.append({"t":name,"text":txt})
        elif name=='li':
            if covered_or_mark(el): continue
            txt=clean(el.get_text(' ',strip=True))
            if txt: blocks.append({"t":"li","text":txt})
        elif name=='details':
            if covered_or_mark(el): continue
            summ=el.find('summary')
            q=clean(summ.get_text(' ',strip=True)) if summ else ""
            if q:
                ans=""
                div=el.find('div')
                if div: ans=clean(div.get_text(' ',strip=True))
                blocks.append({"t":"details","q":q,"a":ans})
            else:
                for im in el.find_all('img'):
                    src=absu(im.get('src') or im.get('data-src') or '')
                    if src: blocks.append({"t":"img","src":src,"alt":(im.get('alt') or '').strip()})
                for p in el.find_all('p'):
                    txt=clean(p.get_text(' ',strip=True))
                    if txt: blocks.append({"t":"p","text":txt})
        elif name=='button':
            if covered_or_mark(el): continue
            txt=clean(el.get_text(' ',strip=True))
            if txt: blocks.append({"t":"cta","text":txt,"href":""})
        elif name=='a':
            cls=' '.join(el.get('class') or [])
            if 'btn' in cls or 'button' in cls or 'cta' in cls:
                if covered_or_mark(el): continue
                txt=clean(el.get_text(' ',strip=True))
                href=absu(el.get('href') or '')
                if txt: blocks.append({"t":"cta","text":txt,"href":href})
        elif name=='form':
            if covered_or_mark(el): continue
            fields=[]
            for inp in el.find_all(['input','textarea','select']):
                ph=inp.get('placeholder') or ''
                if inp.name=='select' and not ph:
                    o=inp.find('option'); ph=clean(o.get_text(' ',strip=True)) if o else ''
                fields.append({"tag":inp.name,"type":inp.get('type') or 'text',"name":inp.get('name') or '',"placeholder":ph})
            btn=el.find(['button','input'],attrs={'type':'submit'})
            submit=clean(btn.get_text(' ',strip=True)) if btn and btn.name=='button' else 'Submit'
            submit=submit.replace('→','').strip() or 'Submit'
            blocks.append({"t":"form","fields":fields,"submit":submit})
        elif name=='iframe':
            src=el.get('src') or ''
            if 'youtube' in src or 'vimeo' in src:
                covered_or_mark(el); blocks.append({"t":"video","src":src.split('?')[0]})
        elif name=='div':
            if el.find(['h1','h2','h3','h4','p','li','img','details','button','form','iframe','video']): continue
            if covered_or_mark(el): continue
            txt=clean(el.get_text(' ',strip=True))
            if txt and len(txt)>=2: blocks.append({"t":"p","text":txt})
    return blocks

def load(path, fname=None):
    d=BeautifulSoup(open(f'/tmp/missing/{fname or path}.html',encoding='utf-8',errors='ignore'),'html.parser')
    main=d.find('main') or d.body
    kids=[el for el in main.find_all(recursive=False) if el.name not in ('script','style','hr') and not (el.name=='h1' and 'seoH1' in ' '.join(el.get('class') or []))]
    title=d.title.get_text(strip=True) if d.title else path
    meta=d.find('meta',attrs={'name':'description'})
    meta_d=(meta.get('content') or '').strip() if meta else ''
    return d, main, kids, title, meta_d

def pkg_links(container, room_live=False):
    out=[]
    for a in container.find_all('a',href=True):
        t=clean(a.get_text(' ',strip=True))
        if t in ('Chat on WhatsApp','Explore'):
            h=a.get('href')
            if h.startswith('/furniture-packages/room/'):
                out.append((t, BASE+h))
            elif h.startswith('/'):
                out.append((t, h))
            else:
                out.append((t, h))
    return out

def pkg_cta_fix(blocks, links):
    out=[]; it=iter(links)
    for b in blocks:
        if b['t']=='p' and b['text'].strip()=='Chat on WhatsApp Explore':
            for _ in range(2):
                t,h=next(it); out.append({"t":"cta","text":t,"href":h})
            continue
        out.append(b)
    return out

def split_numbered(text):
    parts=re.split(r'(?=\b\d{2}\s+[A-Z])', text)
    return [p.strip() for p in parts if p.strip()]

def faq_transform(blocks):
    out=[]; i=0
    while i<len(blocks):
        b=blocks[i]
        if b['t']=='cta' and i+1<len(blocks) and blocks[i+1]['t']=='p':
            q=re.sub(r'[\s−–\-+]+$','',b['text']).strip()
            out.append({"t":"details","q":q,"a":blocks[i+1]['text']}); i+=2; continue
        out.append(b); i+=1
    return out

def first_img(blocks):
    for b in blocks:
        if b['t']=='img': return b
    return None

def clean_video(blocks):
    for b in blocks:
        if b['t']=='video': b['src']=b['src'].split('?')[0]
    return blocks

def find_h1_text(blocks, fallback):
    for b in blocks:
        if b['t']=='h1': return b['text']
    return fallback

pages_out=[]

# ---- furniture-packages landing ----
d,main,kids,title,meta_d=load('furniture-packages')
cont=kids[0]; blocks=extract_blocks(cont); links=pkg_links(cont)
i_img=next(i for i,b in enumerate(blocks) if b['t']=='img')
i_steps=next(i for i,b in enumerate(blocks) if b['t']=='p' and b['text']=='HOW THE SERVICE WORKS')
i_form=next(i for i,b in enumerate(blocks) if b['t']=='h3' and b['text'].startswith('Need assistance'))
intro=blocks[:i_img]
pkgs=pkg_cta_fix(blocks[i_img:i_steps], links)
steps=blocks[i_steps:i_form]
formsec=blocks[i_form:]
form_spec=next(b for b in formsec if b['t']=='form')
pages_out.append({"path":"furniture-packages","name":"Furniture Packages","title":title,"meta_description":meta_d,
  "hero":{}, "sections":[{"cls":"intro","blocks":intro},{"cls":"packages","blocks":pkgs},{"cls":"steps","blocks":steps},{"cls":"form","blocks":formsec}],
  "form":{"fields":form_spec['fields'],"submit":form_spec['submit']},"blocks":[],"banner":""})

# ---- tier pages ----
for slug,label,fname in [('signature','Signature Packages','pkg-signature'),('luxury','Luxury Packages','pkg-luxury')]:
    d,main,kids,title,meta_d=load('furniture-packages/'+slug, fname)
    cont=kids[0]; blocks=extract_blocks(cont); links=pkg_links(cont)
    # intro = leading h2 (and any p before first img)
    i_img=next(i for i,b in enumerate(blocks) if b['t']=='img')
    intro=blocks[:i_img]; rest=pkg_cta_fix(blocks[i_img:], links)
    pages_out.append({"path":'furniture-packages/'+slug,"name":label,"title":title,"meta_description":meta_d,
      "hero":{},"sections":[{"cls":"intro","blocks":intro},{"cls":"rooms","blocks":rest}],"form":None,"blocks":[],"banner":""})

# premium (coming soon)
d,main,kids,title,meta_d=load('furniture-packages/premium','pkg-premium')
blocks=[]
for k in kids: blocks+=extract_blocks(k)
pages_out.append({"path":"furniture-packages/premium","name":"Premium Packages","title":title,"meta_description":meta_d,
  "hero":{},"sections":[{"cls":"intro","blocks":blocks}],"form":None,"blocks":[],"banner":""})

# ---- asghar-rewards ----
d,main,kids,title,meta_d=load('asghar-rewards')
blocks=extract_blocks(kids[0])
merged=blocks[-1]['text'] if blocks and blocks[-1]['t']=='p' else ''
titles=["Earn everywhere","Redeem anywhere","Verified wallet"]
cards=[]
for ti,t in enumerate(titles):
    start=merged.index(t)+len(t)
    end=merged.index(titles[ti+1]) if ti+1<len(titles) else len(merged)
    cards.append({"t":"h3","text":t})
    cards.append({"t":"p","text":merged[start:end].strip()})
intro=[]
for b in blocks[:-1]:
    intro.append({"t":"h2","text":b['text']} if b['t']=='h1' else b)
pages_out.append({"path":"asghar-rewards","name":"Asghar Rewards","title":title,"meta_description":meta_d,
  "hero":{},"sections":[{"cls":"intro","blocks":intro},{"cls":"services","blocks":cards}],"form":None,"blocks":[],"banner":""})

# ---- awards ----
d,main,kids,title,meta_d=load('awards')
seo=main.find('h1',class_=re.compile('seoH1'))
aname=clean(seo.get_text(' ',strip=True)) if seo else 'Awards & Certifications'
heroimg=first_img(extract_blocks(kids[0]))
secs=[]
for k in kids[1:]:
    bl=extract_blocks(k)
    if not bl: continue
    secs.append({"cls":"intro" if bl[0]['t']=='h2' else 'awards-list',"blocks":bl})
pages_out.append({"path":"awards","name":aname,"title":title,"meta_description":meta_d,
  "hero":{"_src":heroimg['src'],"alt":heroimg.get('alt','')} if heroimg else {},
  "sections":secs,"form":None,"blocks":[],"banner":""})

# ---- b2b-services ----
d,main,kids,title,meta_d=load('b2b-services')
b0=extract_blocks(kids[0]); heroimg=first_img(b0)
intro=[b for b in b0 if b['t']!='img']
b1=extract_blocks(kids[1])
title_bl=[b for b in b1 if b['t']=='h2'][:1]
groups=[]; cur=[]
for b in b1:
    if b['t']=='h2': continue
    if b['t']=='cta': groups.append(cur); cur=[]; continue
    cur.append(b)
if cur: groups.append(cur)
offers=title_bl[:]
for g in groups:
    imgs=[b for b in g if b['t']=='img']; ps=[b['text'] for b in g if b['t']=='p']
    if not ps: continue
    icon=[im for im in imgs if im['src'].endswith('.svg')]; photo=[im for im in imgs if not im['src'].endswith('.svg')]
    offers+=photo+icon+[{"t":"h3","text":ps[0]}]+[{"t":"p","text":t} for t in ps[1:]]
b2=clean_video(extract_blocks(kids[2]))
b3=extract_blocks(kids[3])
matter=[]
for b in b3:
    if b['t']=='p' and re.match(r'^\d{2}\s', b['text']):
        matter+=[{"t":"li","text":s} for s in split_numbered(b['text'])]
    else: matter.append(b)
b4=extract_blocks(kids[4])
pages_out.append({"path":"b2b-services","name":find_h1_text(intro,"B2B Services"),"title":title,"meta_description":meta_d,
  "hero":{"_src":heroimg['src'],"alt":heroimg.get('alt','')} if heroimg else {},
  "sections":[{"cls":"intro","blocks":intro},{"cls":"services","blocks":offers},{"cls":"video-sec","blocks":b2},{"cls":"matter","blocks":matter},{"cls":"services","blocks":b4}],
  "form":None,"blocks":[],"banner":""})

# ---- custom-furniture ----
d,main,kids,title,meta_d=load('custom-furniture')
c0=extract_blocks(kids[0]); heroimg=first_img(c0)
fi=next(i for i,b in enumerate(c0) if b['t']=='form')
intro=[b for b in c0[:fi-2] if b['t']!='img' and not (b['t']=='p' and (re.fullmatch(r'[\d\s]+', b['text']) or b['text'].startswith('Step ')))]
formsec=c0[fi-2:]
form_spec=next(b for b in formsec if b['t']=='form')
c1=extract_blocks(kids[1])
reordered=[]; i=0
while i<len(c1):
    if i+2<len(c1)+0 and i+2<=len(c1)-1 and c1[i]['t']=='h3' and c1[i+1]['t']=='p' and c1[i+2]['t']=='img':
        reordered+=[c1[i+2],c1[i],c1[i+1]]; i+=3
    else:
        reordered.append(c1[i]); i+=1
c2=clean_video(extract_blocks(kids[2]))
c3=extract_blocks(kids[3])
c4=extract_blocks(kids[4])
p_intro=[]; p_cards=[]; i=0; seen_h3=False
while i<len(c4):
    if not seen_h3:
        p_intro.append(c4[i]); i+=1
        if c4[i-1]['t']=='p' and re.fullmatch(r'\d{2}', c4[i-1]['text'] or ''): seen_h3=True; i-=1
        continue
    if c4[i]['t']=='p' and re.fullmatch(r'\d{2}', c4[i]['text']) and i+2<len(c4)+0 and c4[i+1]['t']=='h3' and c4[i+2]['t']=='p':
        p_cards.append({"t":"h3","text":c4[i+1]['text']})
        p_cards.append({"t":"p","text":c4[i]['text']+" "+c4[i+2]['text']}); i+=3; continue
    p_cards.append(c4[i]); i+=1
c5=[]
for b in extract_blocks(kids[5]):
    if b['t']=='p' and '✓' in b['text']:
        c5+=[{"t":"li","text":s.strip()} for s in b['text'].split('✓') if s.strip()]
    else: c5.append(b)
c6=extract_blocks(kids[6])
for b in c6:
    if b['t']=='cta': b['href']='#enquiry-form'
c7=faq_transform(extract_blocks(kids[7]))
pages_out.append({"path":"custom-furniture","name":find_h1_text(intro,"Custom Furniture"),"title":title,"meta_description":meta_d,
  "hero":{"_src":heroimg['src'],"alt":heroimg.get('alt','')} if heroimg else {},
  "sections":[{"cls":"intro","blocks":intro},{"cls":"form","blocks":formsec},{"cls":"services","blocks":reordered},{"cls":"video-sec","blocks":c2},{"cls":"split","blocks":c3},{"cls":"intro","blocks":p_intro},{"cls":"services","blocks":p_cards},{"cls":"support","blocks":c5},{"cls":"cta-sec","blocks":c6},{"cls":"faq","blocks":c7}],
  "form":{"fields":form_spec['fields'],"submit":form_spec['submit']},"blocks":[],"banner":""})

# ---- free-interior-services ----
d,main,kids,title,meta_d=load('free-interior-services')
f0=extract_blocks(kids[0]); heroimg=first_img(f0)
fi=next(i for i,b in enumerate(f0) if b['t']=='form')
intro=[b for b in f0[:fi-1] if b['t']!='img']
formsec=f0[fi-1:]
form_spec=next(b for b in formsec if b['t']=='form')
trust_titles=["Free Design Consultation","UAE-Wide Coverage","End-to-End Support"]
f1=extract_blocks(kids[1]); trust=[]
for b in f1:
    if b['t']=='p':
        for t in trust_titles:
            if b['text'].startswith(t):
                trust.append({"t":"h3","text":t}); trust.append({"t":"p","text":b['text'][len(t):].strip()}); break
        else: trust.append(b)
    else: trust.append(b)
f2=extract_blocks(kids[2])
style_titles=["Modern Minimal","Soft Modern","Luxury Neutral","Majlis Styling"]
f3=extract_blocks(kids[3]); gallery=[]
for b in f3:
    if b['t']=='p':
        done=False
        for t in style_titles:
            if b['text'].startswith(t):
                gallery.append({"t":"h3","text":t}); gallery.append({"t":"p","text":b['text'][len(t):].strip()}); done=True; break
        if not done: gallery.append(b)
    else: gallery.append(b)
f4=[]
for b in extract_blocks(kids[4]):
    if b['t']=='p' and re.match(r'^\d{2}\s', b['text']):
        f4+=[{"t":"li","text":s} for s in split_numbered(b['text'])]
    else: f4.append(b)
f5=faq_transform(extract_blocks(kids[5]))
f6=extract_blocks(kids[6])
pages_out.append({"path":"free-interior-services","name":find_h1_text(intro,"Free Interior Services"),"title":title,"meta_description":meta_d,
  "hero":{"_src":heroimg['src'],"alt":heroimg.get('alt','')} if heroimg else {},
  "sections":[{"cls":"intro","blocks":intro},{"cls":"form","blocks":formsec},{"cls":"services","blocks":trust},{"cls":"split","blocks":f2},{"cls":"services","blocks":gallery},{"cls":"approach","blocks":f4},{"cls":"faq","blocks":f5},{"cls":"cta-sec","blocks":f6}],
  "form":{"fields":form_spec['fields'],"submit":form_spec['submit']},"blocks":[],"banner":""})

# ---- image downloads ----
KEY={'furniture-packages':'furniture-packages','furniture-packages/signature':'signature','furniture-packages/luxury':'luxury','furniture-packages/premium':'premium','asghar-rewards':'rewards','awards':'awards','b2b-services':'b2b','custom-furniture':'custom','free-interior-services':'free-interior'}
jobs={}  # src -> (local_rel, tier)
def sanitize(s):
    s=re.sub(r'[^A-Za-z0-9._-]+','-',urllib.parse.unquote(s))
    return s.strip('-._') or 'img'
def local_for(page_path, src, tier):
    key=KEY[page_path]
    base=src.split('?')[0].split('/')[-1]
    if '.' in base: stem,ext=base.rsplit('.',1)
    else: stem,ext=base,'webp'
    ext=ext.lower()
    if ext=='svg':
        name=f"{key}-{sanitize(stem)}.svg"
    else:
        name=f"{key}-{sanitize(stem)}.webp"
    return 'assets/img/pages2/'+name

def tier_of(src, is_hero):
    if is_hero: return 1200
    b=src.split('/')[-1].lower()
    if 'icon' in b: return 320
    return 900

img_jobs=[]
for pg in pages_out:
    hero_src=(pg.get('hero') or {}).get('_src','')
    for sec in pg['sections']:
        for b in sec['blocks']:
            if b['t']=='img':
                tier=tier_of(b['src'], b['src']==hero_src)
                img_jobs.append((b['src'], tier, pg['path']))
    if hero_src:
        img_jobs.append((hero_src, 1200, pg['path']))

uniq={}
for src,tier,pp in img_jobs:
    if src not in uniq or tier>uniq[src][0]: uniq[src]=(tier,pp)
print("unique images:",len(uniq))

def fetch_one(src_tier):
    src,(tier,pp)=src_tier
    lp=local_for(pp,src,tier)
    out=os.path.join(ROOT,lp)
    if os.path.exists(out):
        return src,lp,'exists',None
    q=urllib.parse.quote(src, safe=":/?&=%@!$'()*+,;=-._~")
    raw=urllib.request.urlopen(urllib.request.Request(q,headers=UA),timeout=40).read()
    if src.split('?')[0].lower().endswith('.svg'):
        os.makedirs(os.path.dirname(out),exist_ok=True)
        open(out,'wb').write(raw)
        return src,lp,'svg',None
    im=Image.open(io.BytesIO(raw)); im.load()
    if tier and im.width>tier: im=im.resize((tier,round(im.height*tier/im.width)),Image.LANCZOS)
    if im.mode in ('RGBA','LA') or (im.mode=='P' and 'transparency' in im.info):
        rgba=im.convert('RGBA')
        im=rgba if rgba.getchannel('A').getextrema()[0]<250 else rgba.convert('RGB')
    elif im.mode!='RGB': im=im.convert('RGB')
    os.makedirs(os.path.dirname(out),exist_ok=True)
    im.save(out,'WEBP',quality=82 if tier<=320 else 72)
    # also report natural width for icon check - recompute dims
    return src,lp,f"{im.size[0]}x{im.size[1]}",None

results={}; fails=[]
with ThreadPoolExecutor(max_workers=8) as ex:
    futs={ex.submit(fetch_one,(s,v)):s for s,v in uniq.items()}
    for f in as_completed(futs):
        try:
            src,lp,info,_=f.result(); results[src]=(lp,info)
        except Exception as e:
            fails.append((futs[f],str(e)[:100]))
print("downloaded:",len(results),"fails:",len(fails))
for x in fails: print("FAIL",x)

# assign locals + dims
def dims_of(lp):
    if lp.endswith('.svg'): return (96,96)
    with Image.open(os.path.join(ROOT,lp)) as im: return im.size
for pg in pages_out:
    hero=pg.get('hero') or {}
    if hero.get('_src'):
        lp,_=results[hero['_src']]; w,h=dims_of(lp)
        pg['hero']={"local":lp,"alt":hero.get('alt',''),"w":w,"h":h}
    else:
        pg['hero']={"local":"","alt":"","w":0,"h":0}
    for sec in pg['sections']:
        for b in sec['blocks']:
            if b['t']=='img' and b['src'] in results:
                lp,_=results[b['src']]; w,h=dims_of(lp)
                b['local']=lp; b['w']=w; b['h']=h
            elif b['t']=='img':
                b['local']=''; b['w']=0; b['h']=0

pages=json.load(open(f'{ROOT}/data/pages.json',encoding='utf-8'))
new_paths={p['path'] for p in pages_out}
pages=[p for p in pages if p['path'] not in new_paths]+pages_out
json.dump(pages,open(f'{ROOT}/data/pages.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print("\npages.json now:",len(pages))
for pg in pages_out:
    print(f"{pg['path']}: name='{pg['name'][:44]}' hero={'Y' if pg['hero'].get('local') else 'N'} sections={[(s['cls'],len(s['blocks'])) for s in pg['sections']]}")
