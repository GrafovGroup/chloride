"""Read captured URLs again using independent HTTP clients. Run after capture only.
Preserves differences separately. Resume by specifying the same pass.
"""
import csv,hashlib,json,subprocess,tempfile,time,sys,threading,datetime
from pathlib import Path
from urllib.parse import urljoin,urlsplit
from concurrent.futures import ThreadPoolExecutor
from capture import root,read,fetch,sha,utc,ext
PASS=sys.argv[1]
assert PASS in ('second','third')
output=root/'archive'/f'{PASS}.csv'
fields='path url status mime sha256 bytes time location same different_body'.split()
def curl(row):
    with tempfile.TemporaryDirectory() as tmp:
        hdr=Path(tmp)/'headers';body=Path(tmp)/'body'
        cmd=['curl','-q','-sS','--connect-timeout','10','--max-time','40','--compressed','-o',str(body),'-D',str(hdr),'-w','%{response_code}']
        for k,v in row.get('request_headers',{}).items():
            cmd.extend(['-H',k+': '+v])
        for i in range(4):
            result=subprocess.run(cmd+[row['url']],capture_output=True)
            if not result.returncode and int(result.stdout) not in (429,500,502,503,504):break
            time.sleep(4*2**i)
        if result.returncode:raise ValueError((result.stderr,row['url']))
        headers={k.lower():v.strip() for k,v in (s.split(':',1) for s in hdr.read_text(encoding='latin1').splitlines() if ':' in s)}
        data=body.read_bytes()
        return dict(status=int(result.stdout),mime=headers.get('content-type','').split(';')[0],bytes=len(data),time=utc(),sha256=sha(data),redirect=urljoin(row['url'],headers['location']) if 'location' in headers else ''),data
def compare(row):
    u=row['url']
    assert u in ext or (urlsplit(u).netloc in ['www.chloride.ca','chloride.ca'] and not urlsplit(u).path.startswith('/api/'))
    x,data=curl(row) if PASS=='second' else fetch(u,row.get('request_headers',{}))
    if not x.get('status'):raise RuntimeError(x)
    x['same']=int(all(row.get(k,'')==x.get(k,'') for k in ('status','sha256','mime','redirect')))
    x['location']=x.get('redirect','')
    x.update(path=row['path'],url=u)
    if not x['same']:
        print('DIFF',u,x['status'],x['mime'],flush=True)
        dest=root/f'archive/changes/{PASS}'/(sha(row['path'].encode())[:24]+'.bin')
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
        x['different_body']=dest.relative_to(root).as_posix()
    return {f:x.get(f,'') for f in fields}
if __name__=='__main__':
    existing={r['path'] for r in csv.DictReader(output.open())} if output.exists() else set()
    with output.open('a',newline='') as f,ThreadPoolExecutor(max_workers=2) as pool:
        writer=csv.DictWriter(f,fields,lineterminator='\n')
        if not existing:writer.writeheader()
        while True:
            components=root/'archive/components.jsonl'
            rows=list(read().values())+(list(map(json.loads,components.read_text().splitlines())) if components.exists() else [])
            webp=root/'archive/webp.jsonl'
            if webp.exists():rows.extend(map(json.loads,webp.read_text().splitlines()))
            todo=sorted([r for r in rows if r['path'] not in existing],key=lambda r: r['time'])
            if not todo:break
            if PASS=='third':
                second={r['path'] for r in csv.DictReader((root/'archive/second.csv').open())}
                todo=[r for r in todo if r['path'] in second]
                if not todo:
                    time.sleep(8);continue
            for i in range(0,len(todo),32):
                batch=todo[i:i+32]
                def stagger():
                    for row in batch:
                        time.sleep(.103)
                        yield row
                for res in pool.map(compare,stagger()):
                    writer.writerow(res);existing.add(res['path'])
                f.flush()
                print(utc(),len(existing),len(rows),flush=True)
