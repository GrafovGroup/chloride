#!/usr/bin/env python3
"""Verify reference/ screenshots, serialized DOM, manifests and response links."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
from urllib.parse import urlsplit, urljoin
import gzip
import json
import sys
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ORIGIN = 'https://chloride.ca/'


def verify(folder):
    def read(name):
        return json.loads((folder/(name+'.json')).read_text())
    rows=read('measurements')
    sources={r['url']:r for name in ('responses','webp') for r in map(json.loads,(ROOT/'archive'/(name+'.jsonl')).read_text().splitlines())}
    index=(folder/'index.html').read_text()
    names={r['id'] for r in rows}
    assert len(names)==len(rows)
    assert {r['file'] for r in rows}=={str(f.relative_to(folder)) for f in (folder/'images').iterdir() if not f.name.startswith('.')}
    assert {r['dom'] for r in rows}=={str(f.relative_to(folder)) for f in (folder/'dom').iterdir() if not f.name.startswith('.')}
    for row in rows:
        source=sources[row['source'].split('#')[0]]
        assert row['bodySha256']==source['sha256'] and row['status']==source['status']
        assert row['file'] in index and row['id'] in index
        image=folder/row['file']
        assert sha256(image.read_bytes()).hexdigest()==row['sha256']
        with Image.open(image) as im:
            im.load()
            assert list(im.size)==[row['width'],row['height']]
            if row['fullPage']:
                assert list(im.size)==row['pageSize']
        data=gzip.decompress((folder/row['dom']).read_bytes())
        assert sha256(data).hexdigest()==row['domSha256']
        assert b'<html' in data and b'</html>' in data
        if row['state']=='page':
            assert b'<main' in data and b'<h1' in data and b'<footer' in data
        if row['state'].endswith('-empty'):
            assert row['invalid']>0
    for req in read('requests'):
        assert req['method']=='GET'
        assert set(req['captures'])<=names
        if req['action']=='archive':
            rec=sources[req['url']]
            assert rec['sha256']==req['sha256'] and rec['path']==req['path']
            assert sha256((ROOT/rec['path']).read_bytes()).hexdigest()==rec['sha256']
        elif req['action']=='prefetch blocked':
            assert '_rsc=' in req['url']
            assert req['url'].startswith(ORIGIN)
            assert req['url'].split('?')[0] in sources
        else:
            assert req['url'] in ('https://app.wtf.ca/hm.js?p=chloride','https://uhnwi.ai/xp.js')
    unresolved=[]
    for target,ids in read('links').items():
        assert set(ids)<=names
        if target.startswith(('#','tel:','mailto:')):
            continue
        u=urljoin(ORIGIN,target).split('#')[0]
        if u.startswith(ORIGIN) and (u not in sources or sources[u]['status']!=200):
            unresolved.append(target)
    assert not unresolved,unresolved
    print('Verified',len(rows),'images and DOM serializations,',len(read('links')),'distinct link targets')
    print(Counter(x['action'] for x in read('requests')))
    print(Counter((r['device'],r['state'] if r['fullPage'] else 'interaction') for r in rows))


if __name__=='__main__':
    verify(Path(sys.argv[1]) if len(sys.argv)==2 else ROOT/'reference')
