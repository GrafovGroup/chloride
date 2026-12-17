#!/usr/bin/env python3
"""Compare the isolated rebuilt interactions and breakpoint behaviour to the originals.

Run a local preview of an unmodified reconstruction, then supply its port here.
See reference/README.md for settings. No real form or external request is allowed.
"""
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from hashlib import sha256
import argparse
import json
import sys
from PIL import Image, ImageChops, ImageStat
from browser import browser, context, install
from visual import MEASURE, SELECTORS, SETTLE, act, sync_playwright
from visual_layout import WIDTHS, INSPECT

ROOT=Path(__file__).resolve().parents[1]
LIB=ROOT/'reference'


def compare_pixels(page, row, save):
    reference=Image.open(LIB/row['file']).convert('RGB')
    raw=page.screenshot(full_page=False,animations='disabled',caret='hide',timeout=18000)
    if save:
        save.mkdir(parents=True,exist_ok=True)
        (save/(row['id']+'.png')).write_bytes(raw)
    local=Image.open(BytesIO(raw)).convert('RGB')
    assert reference.size==local.size
    diff=ImageChops.difference(reference,local)
    red,green,blue=diff.split()
    largest=ImageChops.lighter(ImageChops.lighter(red,green),blue)
    counts=largest.histogram()
    return dict(size=local.size,rgbSha256=sha256(local.tobytes()).hexdigest(),
            changed=sum(counts[1:]),changedMoreThan8=sum(counts[9:]),
            bounds=diff.getbbox(),meanAbsChannel=round(sum(ImageStat.Stat(diff).mean)/3,5))


def run(base, rows, save):
    result=[]
    with sync_playwright() as pw:
        b=browser(pw)
        for row in rows:
            state=row['state']
            c=context(b,row['lang'],row['device'])
            errors=[]
            install(c,base,errors)
            p=c.new_page()
            p.set_default_timeout(6500)
            record={'id':row['id'],'route':row['route'],'state':state,'browser':b.version,'errors':errors}
            try:
                response=p.goto(base+row['route'])
                assert response.status==200
                p.locator('h1').first.wait_for()
                p.wait_for_timeout(120)
                p.evaluate(SETTLE)
                act(p,state,row['device']=='mobile')
                p.evaluate(SETTLE)
                info=p.evaluate(MEASURE,SELECTORS)
                assert all(im[1] and im[2] for im in info['img'])
                record['pixels']=compare_pixels(p,row,save)
                record['deltas']={k:{'original':row[k],'local':info[k]}
                    for k in ['pageSize','scroll','controlValues','invalid','title','langTag'] if row[k]!=info[k]}
                if record['deltas'] or record['pixels']['changed']:
                    print('Difference',row['id'],record['pixels']['changed'],record['deltas'],flush=True)
            except Exception as exc:
                errors.append(str(exc))
            finally:
                c.close()
            if errors:
                print('Error',row['id'],errors,flush=True)
            result.append(record)
        b.close()
    return result


def widths(base):
    rows=[]
    with sync_playwright() as pw:
        b=browser(pw)
        for lang,route in [('en','/'),('fr','/fr')]:
            c=context(b,lang,'desktop')
            errors=[]
            install(c,base,errors)
            p=c.new_page()
            p.goto(base+route)
            p.locator('h1').first.wait_for()
            p.evaluate(SETTLE)
            for w in WIDTHS:
                p.set_viewport_size({'width':w,'height':1000})
                p.wait_for_timeout(50)
                p.evaluate(SETTLE)
                inspection=p.evaluate(INSPECT)
                rows.append(dict(lang=lang,**{k:inspection[k] for k in ['viewport','header_clip','hero_clip','h1_overflow']}))
            c.close()
            assert not errors,errors
        b.close()
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--port',type=int,default=8787)
    parser.add_argument('--save',type=Path,help='Optional path for comparison PNGs')
    args=parser.parse_args()
    base='http://127.0.0.1:'+str(args.port)
    rows=[r for r in json.loads((LIB/'measurements.json').read_text()) if r['category']=='Interactions']
    assert len(rows)==62
    with ProcessPoolExecutor(5) as pool:
        pending=pool.submit(widths,base)
        tasks=[pool.submit(run,base,rows[i::4],args.save) for i in range(4)]
        report=sorted([item for t in tasks for item in t.result()],key=lambda item:item['id'])
        measured=pending.result()
    clips=[row for row in measured if row['header_clip'] or row['hero_clip'] or row['h1_overflow']]
    passed=sum(not r['errors'] and not r['deltas'] and not r['pixels']['changed'] for r in report)
    args.output.write_text(json.dumps(dict(tested=datetime.now(timezone.utc).isoformat(timespec='seconds'),
          exactMatches=passed,states=report,responsiveChecks=measured),indent=2,ensure_ascii=False)+'\n')
    print('Identical images and checks',passed,'of',len(report),'Clipping',clips)
    assert not any(r['errors'] or set(r['deltas'])-{'pageSize','scroll'} for r in report)
    assert not clips,clips


if __name__=='__main__':
    main()
