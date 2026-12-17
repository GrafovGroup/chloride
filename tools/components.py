"""Record read-only React server component representations, separately from HTML.
Uses two header sets based on the public router. Never sends Next-Action.
"""
import json, re
from urllib.parse import urlsplit
from capture import root, base, fetch, sha, utc
out=root/'archive/components.jsonl'
done=set()
if out.exists():done={r['url'] for r in map(json.loads,out.read_text().splitlines())}
pages=set(re.findall('<loc>(.*?)</loc>',(root/'site/sitemap.xml').read_text()))
for line in (root/'tools/seeds.tsv').read_text().splitlines():
    if line.startswith('hero interaction\thttps://chloride.ca/'):pages.add(line.split('\t')[1])
with out.open('a') as listing:
    for kind in ['tree','route']:
        for url in sorted(pages):
            assert url.startswith(base) and not url.startswith(base+'api/')
            headers={'rsc':'1'}
            if kind=='tree':
                url+=('&' if '?' in url else '?')+'_rsc=1r34m'
                headers.update({'next-router-prefetch':'1','next-router-segment-prefetch':'/_tree','next-url':'/'})
            if url in done:continue
            r,d=fetch(url,headers)
            if not d or r['status']!=200 or r['mime']!='text/x-component':raise ValueError(r)
            r.update(request_headers=headers,kind=kind,path='archive/components/'+kind+'/'+sha(url.encode())[:24]+'.rsc')
            path=root/r['path'];path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('xb') as f:f.write(d)
            listing.write(json.dumps(r)+'\n');listing.flush()
            done.add(url)
            if len(done)%50==0:print(len(done),utc(),flush=True)
