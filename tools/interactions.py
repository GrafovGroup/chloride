"""Synthetic loopback-only form, navigation and interaction checks. Usage: python3 tools/interactions.py PORT"""
import json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
base='http://127.0.0.1:'+str(int(sys.argv[1]))
events=[]
routes=json.loads((root/'project/routes.json').read_text())
errors=[]
def problem(err):
 errors.append(err)
 print("ERROR",err,flush=True)
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome',headless=True)
 for w in [1440,390]:
  for lang in ['en','fr']:
   page=b.new_page(viewport=dict(width=w,height=1000 if w==1440 else 844),is_mobile=w<1000,has_touch=w<1000,locale=lang+'-CA',reduced_motion='reduce')
   page.on('pageerror',lambda e:problem(str(e)))
   page.on('console',lambda e:problem(e.text) if e.type=='error' else None)
   page.on('response',lambda r:problem(str(r.status)+' '+r.url) if r.status>=400 else None)
   page.route("**/*", lambda r:r.continue_() if r.request.url.startswith(base+'/') and r.request.method=='GET' and '/api/' not in r.request.url else (problem('Unexpected '+r.request.url),r.abort()))
   page.route_web_socket('**/*', lambda s:s.close())
   page.set_default_timeout(8500)
   home='/' if lang=='en' else '/fr'
   contact=('/fr' if lang=='fr' else '')+'/contact'
   nav=json.loads((root/('project/content/navigation.'+lang+'.json')).read_text())
   leaf='/products/calcium-chloride' if lang=='en' else '/fr/produits/chlorure-de-calcium'
   page.goto(base+leaf)
   page.locator('header a[href="'+routes[leaf]['switch']+'"]:visible').first.click()
   page.wait_for_url(base+routes[leaf]['switch'])
   page.goto(base+home)
   page.keyboard.press('Tab')
   assert page.locator('.skip-link:focus').count()==1
   page.keyboard.press('Enter')
   page.wait_for_url(base+home+'#main-content')
   page.evaluate('document.fonts.ready')
   print('home',lang,w,flush=True)
   if w==390: page.locator('button[aria-label=Menu]').click()
   for i,group in enumerate(nav['groups']):
    key=group['key']
    if w==1440:
     button=page.locator('button[aria-controls="chl-mega-'+key+'"]')
     button.hover()
     panel=page.locator('#chl-mega-'+key)
    else:
     button=page.locator('#mobile-menu button').nth(i)
     button.click()
     panel=page.locator('#mobile-menu button[aria-expanded=true] + div')
    panel.wait_for()
    assert panel.locator("img").count()==len(group['items'])
    page.wait_for_function("([sel])=>Array.from(document.querySelectorAll(sel+' img')).every(i=>i.complete&&i.naturalWidth>0)",arg=['#chl-mega-'+key if w==1440 else '#mobile-menu'])
    assert panel.locator("a").evaluate_all("links=>links.map(l=>l.getAttribute('href'))")==[group['hub']]+[i['href'] for i in group['items']]
   page.keyboard.press('Escape')
   for item in nav['groups'][0]['items']:
    page.locator('button[data-product="'+item['slug']+'"]').click()
    assert page.locator('.hq-cta').get_attribute('href')==nav['quote']+'?product='+item['slug']+'#quote-form'
    assert page.locator('.hq-spec').inner_text()==item['spec']
   page.locator('main button[aria-controls]').nth(1).click()
   assert page.locator('main button[aria-expanded=true]').count()==1
   page.locator('main button[aria-controls]').nth(1).click()
   assert page.locator('main button[aria-expanded=true]').count()==0
   page.locator('.hq-cta').click()
   page.wait_for_url(base+nav['quote']+'?product='+item['slug']+'#quote-form')
   assert page.locator('select').input_value()==item['name']
   for mode in ('quote','contact'):
    if mode=='contact': page.goto(base+contact)
    page.locator('button[type=submit]').click()
    assert page.locator('[role=alert]').count()==1
    assert page.locator('[aria-invalid=true]').count()==(4 if mode=='quote' else 3)
    if mode=='quote':page.locator('[name=deliveryPoint]').fill('Example')
    page.locator('[name=name]').fill('Example')
    page.locator('[name=email]').fill('a')
    page.locator('[name=message]').fill('Example test')
    page.locator('[name=phone]').fill('12345')
    page.locator('button[type=submit]').click()
    assert page.locator('[name=email]').get_attribute('aria-invalid')=='true'
    page.locator('[name=email]').fill('user@example.invalid')
    page.locator('button[type=submit]').click()
    assert page.locator('[name=phone]').get_attribute('aria-invalid')=='true'
    page.locator('[name=phone]').fill('4165550101')
    page.locator('button[type=submit]').click()
    page.locator('[role=status]').wait_for()
    print(mode, page.locator('[role=status]').inner_text(),flush=True)
    assert page.evaluate("localStorage.length+sessionStorage.length")==0
   page.goto(base+nav['quote']+'?product=unmatched')
   assert page.locator('select').input_value()==''
   events.append(dict(width=w,language=lang,switch=routes[leaf]['switch'],menus=4,products=6,forms=2,validation=['empty','email','phone','local success'],unknownProduct='blank'))
   page.context.close()
 assert not errors,errors
assert not errors,errors

print(json.dumps(dict(checked=events,errors=errors),ensure_ascii=False))
