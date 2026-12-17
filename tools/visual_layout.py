#!/usr/bin/env python3
"""Probe the archived homepages either side of each responsive breakpoint."""
import csv
import json
import sys
from pathlib import Path
from visual import ORIGIN, ROOT, SETTLE, digest, sync_playwright

WIDTHS = [320,324,325,360,375,390,412,540,639,640,641,767,768,769,820,960,1023,1024,
          1080,1120,1151,1152,1180,1200,1279,1280,1336,1337,1338,1355,1356,1366,1440,1535,1536,1600,1605,1606,1728,1920]
INSPECT = """() => {
 const get=q=>document.querySelector(q),round=x=>Math.round(x*100)/100,
  rect=q=>get(q).getBoundingClientRect(),css=q=>getComputedStyle(get(q)),
  gap=q=>get(q).scrollWidth-get(q).clientWidth;
 const end=Math.max(...[...document.querySelectorAll('header a,header button')].map(e=>e.getBoundingClientRect().right));
 const hero=get('main section .grid');
 const firstCard=get('.card-hover');
 return {viewport:innerWidth,header_end:round(end),header_clip:round(Math.max(0,end-innerWidth)),
    desktop_nav:css('header nav').display,phone_link:css('header a[href^="tel:"]').display,
    gutter:css('header > div').paddingLeft,hero_columns:getComputedStyle(hero).gridTemplateColumns,
    h1_font:css('h1').fontSize,h1_line:css('h1').lineHeight,h1_overflow:gap('h1'),
    hero_clip:gap('main section'),product_grid:getComputedStyle(firstCard.parentElement).gridTemplateColumns,
    choice_grid:css('.hq-opts').gridTemplateColumns,
    mobile_bar:css('body > div[style*="fixed"]').display};
}"""


def survey(manifest,target):
    rows=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True)
        def replay(route):
            q=route.request
            if q.method!='GET' or not q.url.startswith(ORIGIN+'/') or q.url not in manifest or '_rsc=' in q.url:
                return route.abort()
            entry=manifest[q.url]
            body=(ROOT/entry['path']).read_bytes()
            assert digest(body)==entry['sha256']
            route.fulfill(status=entry['status'],content_type=entry['headers'].get('content-type',entry['mime']),body=body)
        for lang,url in [('en','/'),('fr','/fr')]:
            page=browser.new_page(viewport={'width':WIDTHS[0],'height':1000},
               locale=lang+'-CA',timezone_id='America/Toronto',service_workers='block',reduced_motion='reduce')
            page.route('**/*',replay)
            page.route_web_socket('**/*',lambda ws:ws.close())
            page.goto(ORIGIN+url)
            page.locator('main h1').wait_for()
            page.evaluate(SETTLE)
            for w in WIDTHS:
                page.set_viewport_size({'width':w,'height':1000})
                page.wait_for_timeout(50)
                page.evaluate(SETTLE)
                row=page.evaluate(INSPECT)
                assert row['viewport']==w
                rows.append(dict(lang=lang,**row))
            page.context.close()
        browser.close()
    with target.open('w',newline='') as dest:
        writer=csv.DictWriter(dest,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__=='__main__':
    manifest={}
    for name in ('responses.jsonl','webp.jsonl'):
        manifest.update({r['url']:r for r in map(json.loads,(ROOT/'archive'/name).read_text().splitlines())})
    survey(manifest,Path(sys.argv[1]))
