"""Capture the primary host's browser-negotiated alternative to the fallback JPEG."""
from capture import root,base,fetch,sha,utc
from urllib.parse import parse_qs,urlsplit
import json
out=root/'archive/webp.jsonl'
done={r['url'] for r in map(json.loads,out.read_text().splitlines())} if out.exists() else set()
urls=[base+line.split('\t')[1][1:] for line in (root/'tools/seeds.tsv').read_text().splitlines() if line.startswith('Next configured width\t/_next/image?')]
assert len(set(urls))==1155
headers={'accept':'image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8'}
with out.open('a') as f:
    for url in urls:
        if url in done:continue
        q=parse_qs(urlsplit(url).query)
        assert q['url'][0].startswith('/images/') and '..' not in q['url'][0]
        r,d=fetch(url,headers)
        if r['status']!=200 or r['mime']!='image/webp':raise RuntimeError(r)
        r.update(request_headers=headers,kind='webp',path='archive/webp/'+q['w'][0]+'/'+q['q'][0]+q['url'][0])
        path=root/r['path'];path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as b:b.write(d)
        f.write(json.dumps(r)+'\n');f.flush()
        done.add(url)
        if len(done)%50==0:print(utc(),len(done),flush=True)
