"""Read-only, incremental Chloride.ca capture. Run only in a NEW archive or for reviewed additions.
Uses decoded HTTP entity bodies. Never executes scripts or follows a form.
"""
import concurrent.futures, datetime, hashlib, html, json, re, sys, threading, time
from pathlib import Path
from urllib.parse import urljoin, urlsplit, parse_qs, urlunsplit, unquote
from collections import defaultdict
import requests
from lxml import html as dom
root=Path(__file__).resolve().parents[1]
base='https://chloride.ca/'
ext={'https://app.wtf.ca/hm-record.js','https://app.wtf.ca/hm.js?p=chloride','https://uhnwi.ai/xp.js'}
def sha(b):return hashlib.sha256(b).hexdigest()
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
local=threading.local()
lock=threading.Lock()
last=0.0
def fetch(u,extra=None):
    global last
    if not hasattr(local,'http'):
        local.http=requests.Session()
    for a in range(4):
        with lock:
            time.sleep(max(0,last+.104-time.monotonic()))
            last=time.monotonic()
        try:
            local.http.cookies.clear()
            r=local.http.get(u,timeout=(12,40),allow_redirects=False,headers={'User-Agent':'Mozilla/5.0 (compatible; Chloride.ca public preservation)','Accept':'*/*',**(extra or {})})
            if r.status_code in (429,500,502,503,504) and a<3:
                time.sleep(max(3*2**a,int(r.headers.get('Retry-After','0')) if r.headers.get('Retry-After','').isdigit() else 0))
                continue
            data=r.content
            keep={'content-type','content-length','cache-control','content-language','last-modified','etag','location','date','content-encoding','vary','content-disposition','x-robots-tag','link'}
            rec=dict(url=u,status=r.status_code,mime=r.headers.get('Content-Type','').split(';')[0],headers={k.lower():v for k,v in r.headers.items() if k.lower() in keep},bytes=len(data),sha256=sha(data),time=utc())
            if r.is_redirect:rec['redirect']=urljoin(u,r.headers['location'])
            return rec,data
        except requests.RequestException as e:
            if a==3:return dict(url=u,status=0,error=type(e).__name__,time=utc()),None
            time.sleep(2**a)
def pathfor(rec):
    u=rec['url']; p=urlsplit(u); path=p.path.lstrip('/'); h=sha(u.encode())[:24]
    if rec['status']!=200:return 'archive/observations/%s/%s.bin'%(rec['status'],h)
    if u in ext:return 'archive/integrations/'+p.netloc+'/'+Path(path).name
    if '..' in unquote(path).split('/') or '\\' in path:raise ValueError(path)
    if p.netloc!='chloride.ca' or p.scheme!='https':return 'archive/aliases/'+h+('.html' if rec['mime']=='text/html' else '.bin')
    if p.path=='/_next/image':
        q=parse_qs(p.query)
        return 'archive/variants/'+q['w'][0]+'/'+q['q'][0]+'/'+q['url'][0].lstrip('/')
    if p.query:return 'archive/queries/'+h+('.html' if rec['mime']=='text/html' else Path(path).suffix)
    if rec['mime']=='text/html':return 'site/'+(path.rstrip('/')+'/' if path else '')+'index.html'
    return 'site/'+path
manifest=root/'archive/responses.jsonl'
def read():
    return {x['url']:x for x in map(json.loads,manifest.read_text().splitlines())} if manifest.exists() else {}
if __name__=='__main__':
    rows=read()
    refs=defaultdict(set)
    pending=set()
    def enqueue(u,origin,reason):
        if not u or u.startswith(('#','blob:','data:','mailto:','tel:','javascript:')):return
        u=urljoin(origin if '://' in origin else base,html.unescape(u.strip())).split('#')[0]
        p=urlsplit(u)
        if u not in ext and (p.scheme not in ('http','https') or p.netloc not in {'chloride.ca','www.chloride.ca'}):return
        if re.search(r'^/(?:api|login|admin|logout|cart|checkout|account)(/|$)',p.path,re.I) or '..' in unquote(p.path).split('/') or re.search(r'(password|token|secret|auth|signature|session)=',p.query,re.I):return
        if p.query and p.path not in ('/_next/image','/favicon.ico','/icon.svg','/request-a-quote','/fr/demander-une-soumission','/hm.js'): print('review',u);return
        if not p.path:u=urlunsplit((p.scheme,p.netloc,'/',p.query,''))
        refs[u].add((origin,reason))
        if u not in rows: pending.add(u)
    def discover(r,d):
        u=r['url'];mt=r.get('mime','')
        def add(v,why):enqueue(v,u,why)
        if 'redirect' in r:add(r['redirect'],'location')
        if not d or u in ext:return
        if mt=='text/html':
            t=d.decode(); doc=dom.fromstring(t)
            if r['status']==200:r['lang']=doc.get('lang')
            for tag in doc.iter():
                if not isinstance(tag.tag,str):continue
                for key in ('href','src','poster','data-src','data-href'):
                    if tag.get(key):add(tag.get(key),str(tag.tag)+'.'+key)
                for key in ('srcset','imagesrcset','data-srcset'):
                    for v in tag.get(key,'').split(','):
                        if v.strip():add(v.strip().split()[0],key)
                if tag.tag=='meta' and tag.get('content','').startswith(('http','/')):add(tag.get('content'),'meta')
        elif mt in ('text/css','application/javascript','text/javascript','image/svg+xml','text/plain','application/json','application/manifest+json','application/xml','text/xml'): t=d.decode()
        else:return
        if 'xml' in mt and 'svg' not in mt:
            for v in re.findall('<loc>(.*?)</loc>',t):add(v,'sitemap')
        if mt=='text/css' or 'html' in mt:
            for v in re.findall(r"""(?:url\(|@import\s+)['"]?([^\s'"()]+)""",t):add(v,'style')
        if 'manifest' in u and r['status']==200:
            j=json.loads(t)
            for icon in j.get('icons',[]):add(icon['src'],'manifest')
            add(j.get('start_url'),'manifest')
        text=t.replace(chr(92)+'"','"').replace(chr(92)+'/', '/')
        for v in re.findall(r"""https?://(?:www\.)?chloride\.ca(?:/[\w./~%?=+&-]*)?""",text):
            add(v.rstrip('.,') if v.endswith('.') else v,'absolute')
        for v in re.findall(r"""["'(](/(?:images|fonts|videos|documents|files|assets|downloads)/[\w./~%+-]+\.[a-zA-Z0-9]{2,6})""",text):add(v,'embedded')
        for v in re.findall(r"""(?:/_next/|["'(])((?:static/(?:chunks|media))/[\w./~%+-]+\.(?:js|css|woff2))""",text):add('/_next/'+v,'bundle')
    for seed in ['', 'fr','robots.txt','sitemap.xml','llms.txt','llms-full.txt','sitemap_index.xml','sitemap-index.xml','feed.xml','rss.xml','favicon.ico','icon.svg','apple-touch-icon.png','manifest.webmanifest','site.webmanifest','humans.txt','404','http://chloride.ca/','http://www.chloride.ca/','https://www.chloride.ca/']:
        enqueue(urljoin(base,seed),'manual','discovery')
    if (root/'tools/seeds.tsv').exists():
        for line in (root/'tools/seeds.tsv').read_text().splitlines():
            if line and not line.startswith('#'):
                reason,u=line.split('\t');enqueue(u,'supplement',reason)
    for r in list(rows.values()):
        if r.get('path'):discover(r,(root/r['path']).read_bytes())
        else:del rows[r['url']];pending.add(r['url'])
    seen={r['path'].casefold():u for u,r in rows.items()}
    def save():
        for u,r in rows.items():
            r['sources']=sorted(refs[u])
            dest=u;chain=[]
            while dest in rows and 'redirect' in rows[dest] and dest not in chain:
                chain.append(dest);dest=rows[dest]['redirect']
            r['final_url']=dest
            r['final_status']=rows.get(dest,{}).get('status')
        manifest.with_suffix('.tmp').write_text(''.join(json.dumps(rows[u],ensure_ascii=False)+'\n' for u in sorted(rows)))
        manifest.with_suffix('.tmp').replace(manifest)
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        while pending:
            if len(rows)+len(pending)>10000:raise RuntimeError('Check coverage')
            group=sorted(pending,key=lambda u:('www.' in u,'/_next/image?' in u,'/_next/' not in u,len(u),u))[:30]
            pending.difference_update(group)
            for r,d in pool.map(fetch,group):
                u=r['url'];rows[u]=r
                if d is not None:
                    file=pathfor(r)
                    if file.casefold() in seen:raise ValueError((u,seen[file.casefold()],file))
                    seen[file.casefold()]=u
                    dest=root/file;dest.parent.mkdir(parents=True,exist_ok=True)
                    if dest.exists():
                        if dest.read_bytes()!=d:raise ValueError('Existing file differs: '+str(dest))
                    else:
                        with dest.open('xb') as f:f.write(d)
                    r['path']=file
                    discover(r,d)
                if r['status']!=200: print(r['status'],u,flush=True)
            pending.difference_update(rows)
            for u in list(pending):
                if '/_next/image?' in u:
                    v=parse_qs(urlsplit(u).query)['url'][0]
                    enqueue(v,u,'original')
            save()
            print(utc(),len(rows),'remaining',len(pending),flush=True)
        save()
