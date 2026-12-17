"""Offline Chrome decode of every archived image and font response, including aliases."""
from pathlib import Path
from base64 import b64encode
from urllib.parse import urlsplit,parse_qs
from collections import Counter
from playwright.sync_api import sync_playwright
import sys,csv,json,hashlib
root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1])
rows=[r for name in ('responses','webp') for r in map(json.loads,(root/f'archive/{name}.jsonl').read_text().splitlines()) if r['mime'].startswith(('image/','font/'))]
def data(row):
    d=(root/row['path']).read_bytes()
    assert hashlib.sha256(d).hexdigest()==row['sha256']
    return 'data:'+row['mime']+';base64,'+b64encode(d).decode()
def check():
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True)
        c=browser.new_context(offline=True,service_workers='block')
        p=c.new_page();p.route('**/*',lambda r:r.abort())
        findings={}
        for offset in range(0,len(rows),12):
            group=rows[offset:offset+12]
            result=p.evaluate("""xs=>Promise.all(xs.map(async x=>{
              if(x.startsWith('data:font/')){
                const f=await new FontFace('PreservationTest','url('+x+')').load();
                return [f.status,null,null];
              }
              const i=new Image();i.src=x;await i.decode();
              return ['decoded',i.naturalWidth,i.naturalHeight];
            }))""",[data(row) for row in group])
            for r,(status,w,h) in zip(group,result):
                if status=='decoded':assert w and h
                else:assert status=='loaded'
                u=urlsplit(r['url']);q=parse_qs(u.query)
                rec=dict(url=r['url'],representation=r.get('kind','default'),mime=r['mime'],status=status,
                         source=q.get('url',[u.path])[0],requested_width=q.get('w',[''])[0],
                         width=w,height=h,bytes=r['bytes'],sha256=r['sha256'],file=r['path'])
                findings[r['path']]=rec
            if offset%480==0:print(offset,flush=True)
        assert len(findings)==len(rows)
        for r in findings.values():
            if r['requested_width']:
                assert r['width']==min(int(r['requested_width']),findings['site'+r['source']]['width'])
        with out.open('w',encoding='utf-8',newline='') as f:
            writer=csv.DictWriter(f,list(rec),lineterminator='\n')
            writer.writeheader();writer.writerows(findings.values())
        print(browser.version,Counter(rec['status'] for rec in findings.values()),flush=True)
        c.close()
if __name__=='__main__':check()
