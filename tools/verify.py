"""Stdlib integrity and offline recovery drill. Never fetches an external URL."""
import argparse,csv,gzip,hashlib,html,http.client,json,re,subprocess,sys,tempfile
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
BASE='https://chloride.ca'
def digest(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def records(name):return [*map(json.loads,(ROOT/'archive'/name).read_text(encoding='utf-8').splitlines())]
def require(x,error):
    if not x:raise ValueError(str(error))
def checksum(manifest,root):
    expected={}
    for line in manifest.read_text(encoding='utf-8').splitlines():
        h,name=line.split('  ',1)
        require(name not in expected and root in (root/name).resolve().parents,name)
        f=root/name; require(not f.is_symlink() and digest(f.read_bytes())==h,name)
        expected[name]=h
    return expected
def check():
    rows=records('responses.jsonl')
    urls={r['url']:r for r in rows}
    for r in rows:
        require(r['sources'] and r['status'] in (200,301,308,404),r)
        if 'redirect' in r: require(r['redirect'] in urls and r['final_status']==200,r['url'])
        if r['url'].startswith('https://www.'):
            require(r['sha256']==urls[r['url'].replace('www.','')]['sha256'],r['url'])
    rows+=records('webp.jsonl')+records('components.jsonl')
    index={r['path']:r for r in rows}
    require(len(rows)==len(index)==4246,len(rows))
    for file,r in index.items():
        path=ROOT/file; require(ROOT in path.resolve().parents and not path.is_symlink(),file)
        data=path.read_bytes()
        require(len(data)==r['bytes'] and digest(data)==r['sha256'],file)
        if file.endswith('.rsc'):
            for ref in re.findall(r'/(?:_next/static|images)/[\w%./~+-]+',data.decode()):
                require(BASE+ref in urls,ref)
    print('Matched',len(index),'saved response bodies and',len(urls),'base records')
    for which in ('second','third'):
        with (ROOT/f'archive/{which}.csv').open(encoding='utf-8',newline='') as f:again=list(csv.DictReader(f))
        require(len(again)==len(rows) and set(r['path'] for r in again)==set(index),which)
        for row in again:
            r=index[row['path']]
            require(r['url']==row['url'] and r['status']==int(row['status']) and row['mime']==r['mime'] and r.get('redirect','')==row['location'],row)
            if row['sha256']!=r['sha256']:
                require(row['same']=='0' and digest((ROOT/row['different_body']).read_bytes())==row['sha256'],row)
            else:require(row['same']=='1',row)
        print(which,'pass',Counter(r['same'] for r in again))
    ref=load('reference/measurements.json')
    for r in ref:
        require(digest((ROOT/'reference'/r['file']).read_bytes())==r['sha256'],r['id'])
        require(digest(gzip.decompress((ROOT/'reference'/r['dom']).read_bytes()))==r['domSha256'],r['id'])
        require(urls[r['source'].split('#')[0]]['sha256']==r['bodySha256'],r['source'])
    for r in load('reference/requests.json'):
        require(r['action']!='absent',r)
        if r['action']=='archive': require(index[r['path']]['sha256']==r['sha256'],r)
    for dev in ('desktop','mobile'):
        live=load('docs/checks/live-'+dev+'.json')['pages']
        require(len(live)==190 and {r['route'] for r in ref if r['state']=='page' and r['device']==dev}==set(load('project/routes.json')),dev)
        for route,info in live.items():require(urls[BASE+route]['sha256']==info['document']['sha256'],route)
    prefetch=records('prefetch.jsonl')
    observed={r['url']:r for r in load('reference/requests.json') if r['action']=='prefetch blocked'}
    require(len(observed)==len(prefetch)==2729 and set(observed)=={r['url'] for r in prefetch},'prefetch coverage')
    for r in prefetch:
        require(observed[r['url']]['headers']==r['request_headers'] and r['status']==200 and r['mime']=='text/x-component',r['url'])
        if r['kind']=='verified tree':require(index[r['path']]['sha256']==r['sha256'],r['url'])
        else:
            require(len(r['rechecks'])==2 and all(x['sha256']==r['sha256'] for x in r['rechecks']),r['url'])
            require(digest((ROOT/r['path']).read_bytes())==r['sha256'],r['url'])
    print('Reconciled',Counter(r['kind'] for r in prefetch))
    for r in load('docs/checks/pages.json'):
        require(not r['errors'] and not r['diff'],r['path'])
    with (ROOT/'docs/checks/assets.csv').open(encoding='utf-8') as f: decodes=list(csv.DictReader(f))
    require({r['file'] for r in decodes}=={r['path'] for r in rows if r['mime'].startswith(('image/','font/'))},'decode coverage')
    for r in decodes:require(index[r['file']]['sha256']==r['sha256'] and r['status'] in ('decoded','loaded'),r['file'])
    print('Verified',len(ref),'screenshots and matching DOMs plus 380 live Chrome document hashes')
def compact(s):return ''.join(s.split())
def test_export(folder):
    from html.parser import HTMLParser
    class Read(HTMLParser):
        def __init__(self,source):
            super().__init__();self.inmain=False;self.ignored=False;self.text=[];self.ids=set();self.links=[];self.files=set();self.head=[];self.faq=0
            self.feed(source);self.close()
        def handle_starttag(self,name,attrs):
            v=dict(attrs)
            if name=='main':self.inmain=True
            if name in ('script','style'):self.ignored=True
            if name=='a':self.links.append(v['href'])
            if name=='img':
                self.files.add(v['src'])
                for part in v.get('srcset','').split(','):
                    if part.strip():self.files.add(part.strip().split()[0])
            if name=='meta' and 'http-equiv' not in v and v.get('name')!='next-size-adjust':self.head.append(v)
            if name=='link':
                if v.get('rel') in ('canonical','alternate','manifest','icon'):self.head.append(v)
                if v.get('rel') not in ('canonical','alternate') and 'href' in v:self.files.add(v['href'])
                for part in v.get('imagesrcset','').split(','):
                    if part.strip():self.files.add(part.strip().split()[0])
            if 'id' in v:self.ids.add(v['id'])
            if name=='script' and v.get('type')!='application/ld+json':
                require(v.get('src') in ('/forms.js','/interface.js','/navigation.en.js','/navigation.fr.js'),v)
                self.files.add(v['src'])
            if self.inmain and name=='button' and 'aria-controls' in v:self.faq+=1
        def handle_endtag(self,name):
            if name=='main':self.inmain=False
            if name in ('script','style'):self.ignored=False
        def handle_data(self,t):
            if self.inmain and not self.ignored:self.text.append(t)
    urls={r['url']:r for r in records('responses.jsonl')}
    content=ROOT/'archive/content'
    sources=load(content/'page-index.json')
    routes=load('project/routes.json')
    require(len(sources)==len(list(folder.rglob('index.html')))==178 and sources.keys()==routes.keys(),'Routes')
    ids={};edges=[];audited=Counter()
    for route,j in sources.items():
        result=(folder/route[1:]/'index.html').read_text(encoding='utf-8')
        obj=Read(result)
        data=load(content/j['json'])
        require(urls[BASE+route]['sha256']==data['sha256'],route)
        markdown=(content/j['markdown']).read_text(encoding='utf-8')
        blocks=[b['text'] for s in data['sections'] for b in s['blocks']]
        require(compact(''.join(blocks))==compact(''.join(obj.text)) and all(t in markdown for t in blocks),'Copy '+route)
        require(data['title']==html.unescape(re.search(r'<title>(.*?)</title>',result)[1]),'Title '+route)
        metas=[x for x in data['meta'] if x.get('name')!='next-size-adjust']
        semantics=[x for x in data['headLinks'] if x.get('rel') in ('canonical','alternate','manifest','icon')]
        require(obj.head==metas+semantics or sorted(map(str,obj.head))==sorted(map(str,metas+semantics)) or
                Counter(json.dumps(x,sort_keys=True) for x in obj.head)==Counter(json.dumps(x,sort_keys=True) for x in metas+semantics),'Metadata '+route)
        schema=[json.loads(s) for s in re.findall(r'<script type="application/ld\+json">(.*?)</script>',result,re.S)]
        require(data['structured']==schema and obj.faq==len(data['faq']),'Schema/FAQ '+route)
        require(Counter(obj.links)==Counter(a['attributes']['href'] for a in data['links']),'Navigation '+route)
        require(routes[routes[route]['switch']]['switch']==route,'Language '+route)
        ids[route]=obj.ids
        for href in obj.links:
            if href.startswith('tel:'):audited['tel']+=1;continue
            to=urlsplit(href); path=to.path or route
            require(to.netloc in ('','chloride.ca') and path in routes,href)
            require(urls[BASE+path+('?'+to.query if to.query else '')]['status']==200,href)
            if to.fragment: edges.append((path,to.fragment))
            audited['internal']+=1
        for url in obj.files:
            require(url.startswith('/') and (folder/urlsplit(url).path[1:]).is_file(),url)
        audited.update(pages=1,faq=obj.faq,schema=len(schema),assets=len(obj.files))
    for route,fragment in edges:require(fragment in ids[route],(route,fragment))
    audited['fragments']=len(edges)
    for r in list(urls.values())+records('webp.jsonl'):
        u=urlsplit(r['url'])
        if r.get('kind')=='webp':
            q=parse_qs(u.query);file='resized/'+q['w'][0]+q['url'][0]
        elif u.netloc=='chloride.ca' and r['status']==200 and r['mime'] not in ('text/html','application/javascript') and u.path!='/_next/image':file=u.path[1:]
        else:continue
        require(digest((folder/file).read_bytes())==r['sha256'],file)
        audited['asset_matches']+=1
    for f in folder.rglob('*.css'):
        for item in re.findall(r'url\(["\x27]?([^"\x27)]+)',f.read_text()):
            if item.startswith('data:'):continue
            x=(folder/item[1:] if item.startswith('/') else f.parent/item).resolve()
            require(folder in x.parents and x.is_file(),item);audited['css_refs']+=1
    print('Export comparisons',dict(audited))
def check_http(folder):
    server=subprocess.Popen([sys.executable,str(ROOT/'project/serve.py'),str(folder),'0'],stdout=subprocess.PIPE,text=True)
    try:
        port=int(re.search(r'127\.0\.0\.1:(\d+)',server.stdout.readline())[1])
        conn=http.client.HTTPConnection('127.0.0.1',port,timeout=10)
        def get(url):
            conn.request('GET',url)
            resp=conn.getresponse();return resp.status,resp.getheader('Location'),resp.read()
        counts=Counter()
        for file in folder.rglob('*'):
            if not file.is_file():continue
            url='/'+file.relative_to(folder).as_posix()
            if file.name=='index.html':url=url[:-11] or '/'
            status,loc,b=get(url);require(status==200 and b==file.read_bytes(),url);counts['files']+=1
        for r in records('responses.jsonl'):
            if not r['url'].startswith(BASE+'/'):continue
            url=r['url'][len(BASE):]
            if r['status']==308:
                status,loc,b=get(url+'?preserve=1')
                require(status==308 and loc==r['redirect'][len(BASE):]+'?preserve=1' and get(loc)[0]==200,url)
                counts['redirects']+=1
            if r['status']==404:
                status,loc,b=get(url)
                require(status==404 and b==(folder/'404.html').read_bytes(),url)
                counts['404s']+=1
            if 'product=' in url:
                require(get(url)[0]==200,url);counts['query']+=1
        conn.close();print('Loopback HTTP',dict(counts))
    finally:
        server.terminate();server.wait()
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--export',type=Path,help='Check an existing build instead of making a fresh one')
    ap.add_argument('--build-only',action='store_true',help='Skip capture and library integrity tests')
    args=ap.parse_args()
    if not args.build_only:
        print('File manifest',len(checksum(ROOT/'SHA256SUMS',ROOT)))
        check()
    with tempfile.TemporaryDirectory() as d:
        folder=args.export.resolve() if args.export else Path(d).resolve()/'export'
        if not args.export:subprocess.run([sys.executable,str(ROOT/'project/build.py'),str(folder)],check=True)
        if (ROOT/'docs/checks/export.sha256').exists():
            expected=checksum(ROOT/'docs/checks/export.sha256',folder)
            require(len(expected)==len([p for p in folder.rglob('*') if p.is_file()]),'Export inventory')
        test_export(folder);check_http(folder)
