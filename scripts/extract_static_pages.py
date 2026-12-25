import urllib.request, urllib.parse, re, json
from bs4 import BeautifulSoup
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
BASE="https://www.asgharfurniture.ae"
PATHS=["enquiry/curtains","enquiry/flooring","enquiry/wallpapers","enquiry/wall-art",
       "about","contact","frequently-asked-questions","shipping","work-with-us",
       "privacy-policy","terms-and-conditions","cookie-policy"]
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

BLOCK_TAGS={'h1','h2','h3','h4','p','li','img','details','button','form','iframe','video'}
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
            ans=""
            div=el.find('div')
            if div: ans=clean(div.get_text(' ',strip=True))
            if q: blocks.append({"t":"details","q":q,"a":ans})
        elif name=='button':
            if covered_or_mark(el): continue
            txt=clean(el.get_text(' ',strip=True))
            if txt: blocks.append({"t":"cta","text":txt,"href":""})
        elif name=='a':
            cls=' '.join(el.get('class') or [])
            if 'btn' in cls:
                if covered_or_mark(el): continue
                txt=clean(el.get_text(' ',strip=True))
                href=absu(el.get('href') or '')
                if txt: blocks.append({"t":"cta","text":txt,"href":href})
        elif name=='form':
            if covered_or_mark(el): continue
            fields=[]
            for inp in el.find_all(['input','textarea','select']):
                fields.append({"tag":inp.name,"type":inp.get('type') or 'text',
                               "name":inp.get('name') or '',"placeholder":inp.get('placeholder') or ''})
            btn=el.find(['button','input'],attrs={'type':'submit'})
            submit=clean(btn.get_text(' ',strip=True)) if btn and btn.name=='button' else 'Submit'
            blocks.append({"t":"form","fields":fields,"submit":submit or "Submit"})
        elif name=='iframe':
            src=el.get('src') or ''
            if 'youtube' in src or 'vimeo' in src:
                covered_or_mark(el); blocks.append({"t":"video","src":src})
        elif name=='div':
            # leaf-ish text div: no block descendants to be emitted separately
            if el.find(['h1','h2','h3','h4','p','li','img','details','button','form']):
                continue
            if covered_or_mark(el): continue
            txt=clean(el.get_text(' ',strip=True))
            # skip pure icon/arrow glyphs and breadcrumb separators handled elsewhere
            if txt and len(txt)>=2:
                blocks.append({"t":"p","text":txt})
    return blocks

out={}
for path in PATHS:
    h=get(path); s=BeautifulSoup(h,'html.parser'); main=s.find('main') or s.body
    title=s.title.string.strip() if s.title and s.title.string else ""
    meta=s.find('meta',attrs={'name':'description'})
    meta_d=(meta.get('content') or '').strip() if meta else ""
    # FAQ LD answers
    faq_ld={}
    for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>',h,re.S):
        try: d=json.loads(raw)
        except Exception: continue
        if isinstance(d,dict) and d.get('@type')=='FAQPage':
            for e in d.get('mainEntity',[]):
                q=clean(e.get('name','')); a=clean((e.get('acceptedAnswer') or {}).get('text',''))
                if q: faq_ld[q]=a
    # top-level sections (no ancestor section)
    secs=[sec for sec in main.find_all('section') if sec.find_parent('section') is None]
    sections=[]
    if secs:
        for sec in secs:
            sections.append({"cls":' '.join(sec.get('class') or []), "blocks":extract_blocks(sec)})
    else:
        sections=[{"cls":"doc","blocks":extract_blocks(main)}]
    # any form anywhere in body (modal forms etc.)
    body_forms=[]
    for f in s.find_all('form'):
        fields=[{"tag":i.name,"type":i.get('type') or 'text',"name":i.get('name') or '',"placeholder":i.get('placeholder') or ''} for i in f.find_all(['input','textarea','select'])]
        body_forms.append(fields)
    h1el=main.find('h1')
    rec={"path":path,"title":title,"meta_description":meta_d,
         "name":clean(h1el.get_text(' ',strip=True)) if h1el else path.split('/')[-1],
         "sections":sections,"faq_ld_count":len(faq_ld),"faq_ld":faq_ld,"body_forms":body_forms}
    out[path]=rec
    print(f"\n===== {path} sections={len(sections)} faqLD={len(faq_ld)} bodyForms={len(body_forms)}")
    for sec in sections:
        print(f"  SEC [{sec['cls']}] blocks={len(sec['blocks'])}")
        for b in sec['blocks'][:14]:
            if b['t']=='img': print(f"    IMG {b['src'].split('/')[-1]} alt={b['alt'][:36]!r}")
            elif b['t']=='details': print(f"    QA {b['q'][:70]!r} -> {b['a'][:60]!r}")
            elif b['t']=='form': print(f"    FORM fields={[f['placeholder'] or f['name'] for f in b['fields']]} submit={b['submit']}")
            elif b['t']=='cta': print(f"    CTA {b['text']!r} href={b['href'][:60]}")
            elif b['t']=='video': print(f"    VIDEO {b['src'][:80]}")
            else: print(f"    {b['t'].upper()} {b.get('text','')[:100]}")
        if len(sec['blocks'])>14: print(f"    ... +{len(sec['blocks'])-14} more")
json.dump(out,open('/tmp/static_v2_raw.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print("\nsaved /tmp/static_v2_raw.json")
