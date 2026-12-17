"""Reconcile each recorded prefetch key with a route tree or preserve an additional segment.
No actions, submissions or other browser requests are allowed here.
"""
import json,re,sys
from pathlib import Path
from capture import root,fetch,base,sha,utc
from concurrent.futures import ThreadPoolExecutor
rows=[r for r in json.loads((root/'reference/requests.json').read_text()) if r['action']=='prefetch blocked']
existing={r['url'].split('_rsc=')[0][:-1]:r for r in map(json.loads,(root/'archive/components.jsonl').read_text().splitlines()) if r['kind']=='tree'}
out=root/'archive/prefetch.jsonl'
done={r['url'] for r in map(json.loads,out.read_text().splitlines())} if out.exists() else set()
def one(x):
    u=x['url'];headers=x['headers']
    page=u.split('_rsc=')[0][:-1]
    assert u.startswith(base) and re.search(r'[?&]_rsc=[0-9A-Za-z]+$',u) and page in existing
    assert set(headers)=={'rsc','accept','next-router-prefetch','next-router-segment-prefetch','next-url'}
    r,d=fetch(u,headers)
    assert r['status']==200 and r['mime']=='text/x-component',(u,r)
    r.update(request_headers=headers,page=page,source='reference/requests.json')
    if headers['next-router-segment-prefetch']=='/_tree' and r['sha256']==existing[page]['sha256']:
        r.update(kind='verified tree',path=existing[page]['path'])
    else:
        r.update(kind='segment',path='archive/segments/'+sha(u.encode())[:24]+'.rsc')
        path=root/r['path'];path.parent.mkdir(parents=True,exist_ok=True)
        if not path.exists():
            with path.open('xb') as f:f.write(d)
        assert d==path.read_bytes()
        for attempt in range(2):
            rec,again=fetch(u,headers)
            assert rec['status']==200 and again==d
            r.setdefault('rechecks',[]).append({k:rec[k] for k in ('status','time','sha256','mime')})
    return r
with out.open('a') as f,ThreadPoolExecutor(2) as pool:
    todo=sorted([r for r in rows if r['url'] not in done],key=lambda x:x['headers']['next-router-segment-prefetch']=='/_tree')
    for rec in pool.map(one,todo):
        f.write(json.dumps(rec)+'\n');f.flush()
        done.add(rec['url'])
        if len(done)%100==0:print(utc(),len(done),flush=True)
