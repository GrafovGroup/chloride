"""Live document comparison and network-isolated browser tests. Requires Playwright + Chrome.
--live requires the original site. Only allowlisted HTML documents can go to the server.
Ordinary verification has no network access except the supplied local build on loopback.
"""
import argparse,concurrent.futures as cf,hashlib,io,json,re,sys,time,traceback
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from PIL import Image,ImageChops,ImageStat
from visual import SETTLE,MEASURE,SELECTORS,act,DEVICES
ROOT=Path(__file__).resolve().parents[1]
BASE='https://chloride.ca'
CHECKS=ROOT/'docs/checks'
def load(p):return json.loads(p.read_text())
def sha(x):return hashlib.sha256(x).hexdigest()
def signature(x):return sha(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
def write(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=1)+'\n')
def manifest():
    return {x['url']:x for file in ['responses','webp'] for x in map(json.loads,(ROOT/f'archive/{file}.jsonl').read_text().splitlines())}
SNAP="""() => {
 const trim = t=>t.replace(/\\s+/g,' ').trim(), all=(s,fn)=>[...document.querySelectorAll(s)].map(fn);
 const content=s=>{const n=document.querySelector(s).cloneNode(true);n.querySelectorAll('script,style,.simulation').forEach(e=>e.remove());return n.textContent.replace(/\\s/g,'')};
 return {
  main:content('main'),header:content('header'),footer:content('footer'),
  headings:all('h1,h2,h3,h4,h5,h6',e=>[e.tagName,trim(e.textContent)]),
  title:document.title,lang:document.documentElement.lang,
  meta:all('meta:not([http-equiv]):not([name=next-size-adjust])',e=>[e.name,e.getAttribute('property'),e.content,e.getAttribute('charset')]),
  semantics:all('link[rel=canonical],link[rel=alternate],link[rel=manifest],link[rel=icon]',e=>[e.rel,e.hreflang,e.getAttribute('href')]),
  schema:all('script[type="application/ld+json"]',e=>JSON.parse(e.textContent)),
  links:all('a[href]',e=>[e.getAttribute('href'),e.textContent.replace(/\\s/g,'')]),
  images:all('img',e=>[e.alt,e.naturalWidth,e.naturalHeight]),
  form:all('form input,form textarea,form select',e=>[e.name,e.type,e.required,e.minLength,e.value]),
  font:[...document.fonts].filter(f=>f.status==='loaded'&&!f.family.endsWith(' Fallback')).map(f=>f.family+' '+f.weight).sort(),
  page:[document.documentElement.scrollWidth,document.documentElement.scrollHeight],
  viewport:innerWidth,
  invalidImages:all('img',i=>!i.naturalWidth||!i.complete).filter(Boolean).length,
  };
}"""
def summarize(page):
    a=page.evaluate(SNAP)
    return {k:signature(v) if k in ('main','header','footer','headings','meta','semantics','schema','links','images','form','font') else v for k,v in a.items()}|dict(imgCount=len(a['images']),linkCount=len(a['links']),schemas=len(a['schema']),fontCount=len(a['font']))
def browser(pw):
    return pw.chromium.launch(channel='chrome',headless=True,args=['--disable-background-networking','--disable-features=SpeculationRulesPrefetchFuture'])
def context(b,lang,device):
    w,h=DEVICES[device]
    return b.new_context(viewport=dict(width=w,height=h),device_scale_factor=1,is_mobile=device=='mobile',has_touch=device=='mobile',locale=lang+'-CA',timezone_id='America/Toronto',reduced_motion='reduce',service_workers='block')
def live(out):
    data=manifest()
    pages=sorted(u for u,r in data.items() if r['status']==200 and r['mime']=='text/html' and u.startswith(BASE+'/'))
    expected=set(re.findall(r'<loc>(.*?)</loc>',(ROOT/'site/sitemap.xml').read_text()))
    assert len(pages)==190 and expected<=set(pages)
    def test(device):
        with sync_playwright() as pw:
            b=browser(pw);result={};document={};cache={};blocked=Counter()
            def handler(route):
                req=route.request;url=req.url
                if req.method!='GET' or not url.startswith(BASE+'/') or req.resource_type not in ('document','font','image','stylesheet','script','manifest'):
                    blocked[req.resource_type]+=1
                    return route.abort()
                if req.resource_type=='document' and url in pages:
                    response=route.fetch(max_redirects=0,timeout=20000)
                    body=response.body()
                    document[url]=dict(sha256=sha(body),status=response.status,date=response.headers.get('date'))
                    assert response.status==200 and sha(body)==data[url]['sha256'],url
                    return route.fulfill(body=body,content_type='text/html; charset=utf-8')
                if url not in data or req.resource_type=='document':
                    print('Unexpected',url,flush=True);return route.abort()
                r=data[url]
                if url not in cache:
                    cache[url]=(ROOT/r['path']).read_bytes()
                    assert sha(cache[url])==r['sha256']
                return route.fulfill(body=cache[url],content_type=r['headers']['content-type'])
            for lang in ['en','fr']:
                c=context(b,lang,device);c.route('**/*',handler);c.route_web_socket('**/*',lambda s:s.close())
                p=c.new_page();p.set_default_timeout(12000)
                errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
                for u in pages:
                    if data[u]['lang'][:2]!=lang:continue
                    r=p.goto(u,wait_until='load'); assert r and r.status==200
                    p.locator('h1').first.wait_for(state='visible')
                    if '?' in u:p.wait_for_function("document.querySelector('select').selectedIndex>0")
                    p.evaluate(SETTLE)
                    snap=summarize(p)
                    assert not snap['invalidImages'] and not errors,(u,snap,errors)
                    result[u[len(BASE):]]=dict(document=document[u],render=snap)
                    if len(result)%20==0: print(device,len(result),flush=True)
                    p.wait_for_timeout(85)
                c.close()
            assert len(result)==190
            write(out/f'live-{device}.json',dict(browser=b.version,blocked=dict(blocked),pages=result))
            print('Saved',device,len(result),flush=True)
    with cf.ThreadPoolExecutor(2) as pool:list(pool.map(test,DEVICES))

def install(c,base,errors):
    def handle(r):
        req=r.request
        if req.url.startswith(base+'/') and req.method=='GET' and not req.url.startswith(base+'/api/'):return r.continue_()
        errors.append('Out of scope '+req.method+' '+req.url);r.abort()
    c.route('**/*',handle)
    c.route_web_socket('**/*',lambda s:(errors.append('websocket'),s.close()))
    c.on('response',lambda r:errors.append('HTTP '+str(r.status)+' '+r.url) if r.status>=400 else None)
    c.on('requestfailed',lambda r:errors.append(str(r.failure)+' '+r.url))
    c.on('page',lambda p:p.on('pageerror',lambda e:errors.append('exception '+str(e))))
    c.on('console',lambda m:errors.append('console '+m.text) if m.type=='error' else None)
def pixels(page,row):
    src=Image.open(ROOT/'reference'/row['file']).convert('RGB')
    out=Image.open(io.BytesIO(page.screenshot(full_page=row['fullPage'],animations='disabled',caret='hide',timeout=18000))).convert('RGB')
    if src.size!=out.size:return dict(original=src.size,local=out.size)
    diff=ImageChops.difference(src,out)
    if diff.getbbox() is None:return dict(mean=0,changed=0)
    gray=diff.convert('L')
    return dict(mean=round(ImageStat.Stat(gray).mean[0],5),changed=sum(gray.histogram()[9:]),bounds=diff.getbbox())
def offline(base,out,compare):
    routes=load(ROOT/'project/routes.json')
    summary=[]
    library={(r['device'],r['route']):r for r in load(ROOT/'reference/measurements.json') if r['state']=='page'} if compare else {}
    def test(pair):
        lang,device=pair
        expected=load(CHECKS/f'live-{device}.json')['pages']
        with sync_playwright() as pw:
            b=browser(pw);c=context(b,lang,device)
            errors=[];install(c,base,errors);result={}
            p=c.new_page();p.set_default_timeout(8000)
            for path,record in expected.items():
                if record['render']['lang'][:2]!=lang:continue
                try:
                    r=p.goto(base+path,wait_until='load')
                    assert r.status==200,path
                    p.evaluate(SETTLE);snap=summarize(p)
                    orig=record['render']
                    diffs={k:[v,snap[k]] for k,v in orig.items() if snap[k]!=v}
                    row=dict(diff=diffs,errors=list(errors),images=snap['imgCount'],links=snap['linkCount'],size=snap['page'])
                    if snap['invalidImages'] or snap['page'][0]>DEVICES[device][0] or not snap['fontCount']:row['errors'].append('Images/fonts/width')
                    if path in routes:
                        row['faq']=p.evaluate("""()=>{
                          const f=[...document.querySelectorAll('main button[aria-controls]')];
                          for(const btn of f){if(btn.getAttribute('aria-expanded')==='true')btn.click();btn.click();
                            if(btn.getAttribute('aria-expanded')!=='true'||!document.getElementById(btn.getAttribute('aria-controls')).textContent.trim())return -1;}
                          if(f.length>1)f[0].click();return f.length;
                        }""")
                        if row['faq']<0:row['errors'].append('FAQ')
                        if (device,path) in library:
                            row['pixels']=pixels(p,library[device,path])
                    if diffs or row['errors']:print(device,path,sorted(diffs),row['errors'],flush=True)
                    result[path]=row;errors.clear()
                except Exception as exc:
                    result[path]=dict(errors=[str(exc)]+errors,diff={});print('FAIL',path,str(exc),flush=True);errors.clear()
            write(out/(lang+device+".part"),result)
            c.close()
            print(lang,device,len(result),flush=True)
        return device,result
    with cf.ThreadPoolExecutor(4) as pool:
        for device,res in pool.map(test,[(lang,d) for d in DEVICES for lang in ('en','fr')]):
            summary.extend(dict(device=device,path=k,**v) for k,v in res.items())
    write(out/'pages.json',summary)
    for lang in ('en','fr'):
        for d in DEVICES:(out/(lang+d+'.part')).unlink(missing_ok=True)
    print('Renders',len(summary),'Errors',sum(bool(r['errors']) for r in summary),'Deltas',Counter(k for r in summary for k in r['diff']))
    assert len(summary)==380 and not any(r['errors'] or r['diff'] for r in summary)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--port',type=int,default=8787)
    parser.add_argument('--live',action='store_true')
    parser.add_argument('--pixels',action='store_true')
    args=parser.parse_args()
    if args.live: live(args.output)
    else:offline('http://127.0.0.1:'+str(args.port),args.output,args.pixels)
