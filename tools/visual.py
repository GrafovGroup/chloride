#!/usr/bin/env python3
"""Replay the public archive in isolated Chrome and regenerate the reference library.

Usage: python3 tools/visual.py /new/output
The process has no live mode. Pages can only receive stored responses.
"""
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit
import argparse
import gzip
import json
import re
import sys
import traceback
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
ORIGIN = 'https://chloride.ca'
DEVICES = {'desktop': (1440,1000), 'mobile': (390,844)}
SECTIONS = ['Home','Products','Applications','Industries','Service areas','Guides',
            'About','Contact','Quote','FAQ','Privacy','Terms']
STATES = {
    'skip':'Keyboard focus on skip link',
    'nav':'Mobile menu',
    'nav-products':'Products menu',
    'nav-applications':'Applications menu',
    'nav-industries':'Industries menu',
    'nav-guides':'Guides menu',
    'choice':'Homepage choice · magnesium',
    'card':'First product card · active',
    'answer':'Second FAQ expanded',
    'map':'Service map · Toronto',
    'footer':'Bottom of page',
    'quote-preset':'Quote · magnesium selected',
    'quote-empty':'Quote · required fields',
    'contact-empty':'Contact · required fields',
    'quote-edit':'Quote · synthetic edits',
    'contact-edit':'Contact · synthetic edits',
}
SELECTORS = ['body','header','header > div','header a:first-child','header nav',
             'header nav a','header .btn-accent','header button[aria-label="Menu"]',
             'header [id^="chl-mega-"]','header > div:nth-child(2)',
             'main','main section','main .mx-auto','main .grid','main h1','main h2',
             'main h3','main p','main .font-mono-tech','main .btn-accent','main .hq-card',
             '.hq-opts','.hq-opt.on','main .card-hover','main img','main table',
             'main button[aria-expanded="true"]','form','form select','form input[name="name"]',
             'form textarea','form button[type="submit"]','footer','footer .mx-auto','footer a',
             'body > div[style*="fixed"]','.chl-map-pin']
MEASURE = """selectors => {
 const attrs = ['display','fontFamily','fontSize','fontWeight','letterSpacing','lineHeight',
  'color','backgroundColor','backgroundImage','padding','margin','gap','borderRadius',
  'borderTop','position','textTransform','gridTemplateColumns'];
 const round = n => Math.round(n*100)/100;
 const elements = {};
 for (const selector of selectors){
   const el=document.querySelector(selector);
   if(!el)continue;
   const css=getComputedStyle(el), r=el.getBoundingClientRect();
   elements[selector]={box:[r.x,r.y,r.width,r.height].map(round),
    ...Object.fromEntries(attrs.map(a=>[a,css[a]]))};
 }
 const sectionBoxes=[...document.querySelectorAll('main section')].map(el=>{
   const r=el.getBoundingClientRect();
   return [el.querySelector('h1,h2')?.innerText || '',...[r.x,r.y,r.width,r.height].map(round)];
 });
 const img=[...document.images].map(e=>[e.currentSrc,e.naturalWidth,e.naturalHeight]);
 const styles=[...new Set([...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family+' '+f.weight))];
 const controlValues=Object.fromEntries([...document.querySelectorAll('form [name]')].filter(e=>e.value).map(e=>[e.name,e.value]));
 return {title:document.title,langTag:document.documentElement.lang,
  scroll:[scrollX,scrollY], pageSize:[document.documentElement.scrollWidth,document.documentElement.scrollHeight],
  elements,sectionBoxes,img,styles,controlValues,
  invalid:document.querySelectorAll('form [aria-invalid=true]').length,
  links:[...new Set([...document.links].map(a=>a.getAttribute('href')))]};
}"""
SETTLE = """async () => {
 const imgs=[...document.images];
 const lazy=imgs.filter(i=>i.loading==='lazy');
 lazy.forEach(i=>i.loading='eager');
 await Promise.race([Promise.all(imgs.map(i=>i.decode())),
   new Promise((_,reject)=>setTimeout(()=>reject(Error('Image decode timeout')),8000))]);
 lazy.forEach(i=>i.loading='lazy');
 await document.fonts.ready;
 await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
}"""


def digest(data):
    return sha256(data).hexdigest()


def section(n):
    if n < len(SECTIONS):
        return SECTIONS[n]
    return 'Products' if n<18 else 'Applications' if n<26 else 'Industries' if n<32 else 'Guides' if n<40 else 'Cities'


def jobs(manifest):
    urls = re.findall('<loc>(.*?)</loc>',(ROOT/'site/sitemap.xml').read_text())
    assert len(urls)==178 and all(u in manifest for u in urls)
    for i,url in enumerate(urls):
        route = url[len(ORIGIN):]
        n = i//2
        lang = ('en','fr')[i%2]
        group = urls[2*n][len(ORIGIN):].strip('/').replace('/','-') or 'home'
        yield route,lang,'page',group,section(n)
    for lang in ('en','fr'):
        prefix = '' if lang=='en' else '/fr'
        error = prefix+'/404'
        if ORIGIN+error in manifest:
            yield error,lang,'error','error','Errors'
        for state in STATES:
            route = prefix or '/'
            if state.startswith('contact-'):
                route = prefix+'/contact'
            if state.startswith('quote-'):
                route = '/request-a-quote' if lang=='en' else '/fr/demander-une-soumission'
                if state=='quote-preset':
                    route += '?product=magnesium-chloride#quote-form'
            if state=='answer':
                route = prefix+'/faq'
            if state=='map':
                route = '/service-areas' if lang=='en' else '/fr/zones-desservies'
            yield route,lang,state,'state-'+state,'Interactions'


def act(page,state,mobile):
    if state in ('page','error'):
        return
    page.wait_for_timeout(180)
    def center(el):
        el.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})")
    if state=='skip':
        page.keyboard.press('Tab')
        assert page.locator('.skip-link:focus').count()
    elif state.startswith('nav'):
        if mobile:
            page.locator('header button[aria-label=Menu]').click()
            if state!='nav':
                # Mobile displays four additional disclosure buttons in the same order as the desktop list.
                idx = ['products','applications','industries','guides'].index(state[4:])
                page.locator('header button:visible').nth(idx+1).click()
                page.wait_for_function('document.querySelectorAll("header a").length>18')
        else:
            key = 'chl-mega-'+state[4:]
            page.locator('button[aria-controls="'+key+'"]').hover()
            page.locator('#'+key).wait_for(state='visible')
    elif state=='choice':
        el=page.locator('button[data-product=magnesium-chloride]')
        center(page.locator('.hq-card'))
        el.click()
        assert el.get_attribute('aria-pressed')=='true'
    elif state=='answer':
        el=page.locator('main button[aria-expanded]').nth(1)
        center(el)
        el.click()
        assert el.get_attribute('aria-expanded')=='true'
        center(el)
    elif state=='map':
        el=page.locator('a.chl-map-pin[href$="/toronto"]').first
        center(el)
        if not mobile:
            el.hover()
    elif state=='card':
        el=page.locator('main .card-hover').first
        center(el)
        if not mobile:
            el.hover()
        else:
            page.locator('.chl-card-active').first.wait_for(state='visible')
    elif state=='footer':
        page.evaluate("scrollTo({top:document.documentElement.scrollHeight,behavior:'instant'})")
    elif state.endswith('-empty'):
        # Isolated copy only. Trigger client validation without a native submission.
        page.locator('form').evaluate("""form=>{
          form.addEventListener('submit',e=>e.preventDefault(),{once:true});
          form.dispatchEvent(new Event('submit',{bubbles:true,cancelable:true}))
        }""")
        page.locator('form [aria-invalid=true]').first.wait_for()
        page.wait_for_timeout(600)
        page.locator('form').evaluate("e=>scrollTo({top:e.getBoundingClientRect().top+scrollY-100,behavior:'instant'})")
    elif state=='quote-preset':
        page.wait_for_function("document.querySelector('select').selectedIndex === 2")
        page.wait_for_timeout(600)
        page.locator('form').evaluate("e=>scrollTo({top:e.getBoundingClientRect().top+scrollY-100,behavior:'instant'})")
    elif state.endswith('-edit'):
        if state.startswith('quote'):
            page.locator('select').select_option(index=2)
            page.locator('[name=volume]').fill('10 t')
            page.locator('[name=deliveryPoint]').fill('Toronto, ON')
        page.locator('[name=name]').fill('Example Test')
        page.locator('[name=email]').fill('demo@example.invalid')
        page.locator('[name=phone]').fill('4165550100')
        page.locator('[name=message]').fill('Test — 10 t')
        center(page.locator('[name=phone]'))
    else:
        raise ValueError(state)
    page.wait_for_timeout(360)


def capture(browser,manifest,out,job,device):
    route,lang,state,group,category=job
    w,h=DEVICES[device]
    mobile=device=='mobile'
    page=browser.new_page(viewport={'width':w,'height':h},device_scale_factor=1,
            is_mobile=mobile,has_touch=mobile,locale=lang+'-CA',timezone_id='America/Toronto',
            reduced_motion='reduce',service_workers='block')
    page.set_default_timeout(6000)
    requests=[]
    errors=[]
    def respond(r):
        q=r.request
        item={'url':q.url,'type':q.resource_type,'method':q.method}
        requests.append(item)
        if q.method!='GET' or not q.url.startswith(ORIGIN+'/') or urlsplit(q.url).path.startswith('/api/'):
            item['action']='blocked'
            return r.abort()
        if '_rsc=' in q.url or 'rsc' in q.headers:
            item['action']='prefetch blocked'
            item['headers']={k:v for k,v in q.headers.items() if k.startswith('next-') or k in ('rsc','accept','purpose','sec-purpose')}
            return r.abort()
        if q.url not in manifest:
            item['action']='absent'
            errors.append(q.url)
            return r.abort()
        record=manifest[q.url]
        item['action']='archive'
        item['sha256']=record['sha256']
        item['path']=record['path']
        body=(ROOT/record['path']).read_bytes()
        assert digest(body)==record['sha256']
        if '/_next/image?' in q.url and record['mime']!='image/webp':
            errors.append('Expected WebP: '+q.url)
        r.fulfill(status=record['status'],content_type=record['headers'].get('content-type',record['mime']),body=body)
    try:
        page.route('**/*',respond)
        page.route_web_socket('**/*',lambda ws:ws.close())
        page.on('pageerror',lambda exc:errors.append(str(exc)))
        url=ORIGIN+route
        source=manifest[url.split('#')[0]]
        response=page.goto(url,wait_until='load',timeout=12000)
        assert response.status==(404 if state=='error' else 200)
        page.locator('h1').first.wait_for(state='visible')
        page.wait_for_timeout(120)
        page.evaluate(SETTLE)
        act(page,state,mobile)
        page.evaluate(SETTLE)
        full=state in ('page','error')
        info=page.evaluate(MEASURE,SELECTORS)
        assert all(i[1] and i[2] for i in info['img']),info['img']
        assert not errors,errors
        data=page.content().encode()
        png=page.screenshot(full_page=full,animations='disabled',caret='hide',timeout=20000)
        assert not errors,errors
        assert all(r['method']=='GET' for r in requests),requests
        browser_version=browser.version
    except Exception:
        if errors:
            print('Replay errors',route,errors,flush=True)
        raise
    finally:
        page.context.close()
    ident=group+'-'+lang+'-'+device
    dom=out/'dom'/(ident+'.html.gz')
    dom.write_bytes(gzip.compress(data,compresslevel=7,mtime=0))
    img=Image.open(BytesIO(png)).convert('RGB')
    if max(img.size)>16383:
        file=out/'images'/(ident+'.png')
        file.write_bytes(png)
    else:
        file=out/'images'/(ident+'.webp')
        img.save(file,lossless=True,method=2)
    with Image.open(file) as check:
        assert img.tobytes()==check.convert('RGB').tobytes()
    assert img.size==tuple(info['pageSize'] if full else [w,h]), (img.size,info['pageSize'],route)
    info.update(id=ident,group=group,route=route,lang=lang,device=device,state=state,category=category,
        label=STATES.get(state,'Error 404' if state=='error' else ''),fullPage=full,
        viewport={'width':w,'height':h},width=img.width,height=img.height,source=url,status=response.status,
        capturedAt=datetime.now(timezone.utc).isoformat(timespec='seconds'),browser=browser_version,
        file=str(file.relative_to(out)),sha256=digest(file.read_bytes()),dom=str(dom.relative_to(out)),
        domSha256=digest(data),bodySha256=source['sha256'],requests=requests)
    return info


def run(out,selected,device,manifest):
    if all((job[2]=='nav' and device=='desktop') or
           (out/'.work'/(job[3]+'-'+job[1]+'-'+device+'.json')).exists() for job in selected):
        return
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True)
        try:
            for job in selected:
                ident=job[3]+'-'+job[1]+'-'+device
                if job[2]=='nav' and device=='desktop':
                    continue
                record=out/'.work'/(ident+'.json')
                if record.exists():
                    continue
                for attempt in range(2):
                    try:
                        result=capture(browser,manifest,out,job,device)
                        record.write_text(json.dumps(result,ensure_ascii=False))
                        print(ident,result['width'],result['height'],flush=True)
                        break
                    except Exception as exc:
                        print('Failed',ident,exc,flush=True)
                        if attempt:
                            traceback.print_exc()
        finally:
            browser.close()


def assemble(out,plan):
    measures=[]
    requests={}
    links={}
    missing=[]
    for job in plan:
        for device in DEVICES:
            if job[2]=='nav' and device=='desktop':
                continue
            ident=job[3]+'-'+job[1]+'-'+device
            record=out/'.work'/(ident+'.json')
            if not record.exists():
                missing.append(ident)
                continue
            row=json.loads(record.read_text())
            for r in row.pop('requests'):
                key=json.dumps(r,sort_keys=True)
                entry=requests.setdefault(key,{**r,'captures':[]})
                if ident not in entry['captures']:
                    entry['captures'].append(ident)
            for href in row.pop('links'):
                links.setdefault(href,[]).append(ident)
            measures.append(row)
    for name,data in [('measurements',measures),('requests',[requests[k] for k in sorted(requests)]),('links',links)]:
        (out/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
    if missing:
        raise RuntimeError('Incomplete, retry with --resume '+str(missing))
    print('Complete',len(measures),'screenshots',len(requests),'request combinations',len(links),'distinct links')
    for p in (out/'.work').glob('*.json'):
        p.unlink()
    (out/'.work').rmdir()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--resume',action='store_true')
    parser.add_argument('--only',help='Regular expression over group names')
    parser.add_argument('--workers',type=int,default=2,help='Workers per device')
    args=parser.parse_args()
    out=args.output
    if out.exists() and (not args.resume or not (out/'.work').is_dir()):
        sys.exit('Choose a new destination or use --resume with an incomplete capture.')
    manifest = {}
    for name in ('responses.jsonl','webp.jsonl'):
        manifest.update({r['url']:r for r in map(json.loads,(ROOT/'archive'/name).read_text().splitlines())})
    plan=[job for job in jobs(manifest) if not args.only or re.fullmatch(args.only,job[3])]
    for folder in ('images','dom','.work'):
        (out/folder).mkdir(parents=True,exist_ok=True)
    with ProcessPoolExecutor(2*args.workers) as pool:
        futures=[pool.submit(run,out,plan[i::args.workers],device,manifest)
                 for device in DEVICES for i in range(args.workers)]
        for future in as_completed(futures):
            future.result()
    assemble(out,plan)


if __name__=='__main__':
    main()
