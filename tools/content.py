"""Export public HTML and JS copy and audit the page graph. Reads local files only."""
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote, parse_qs
from collections import Counter, defaultdict, deque
import csv, json, hashlib, re, tempfile, sys
from lxml import html as dom
from PIL import Image
from content_client import client_data

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://chloride.ca'
CONTENT = 'archive/content/'
REPORT = 'docs/content/'
SITE = ROOT / 'site'


def digest(b):
    return hashlib.sha256(b).hexdigest()


def save(file, s):
    dst = OUT / file
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(s, encoding='utf-8')


def dump(file, obj):
    save(file, json.dumps(obj, ensure_ascii=False, indent=2) + '\n')


def writecsv(name, rows, fields=None):
    fields = fields or list(rows[0])
    file = OUT / REPORT / (name+'.csv')
    file.parent.mkdir(parents=True, exist_ok=True)
    with file.open('w',encoding='utf-8',newline='') as f:
        w = csv.DictWriter(f,fieldnames=fields,lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k: json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v
                        for k,v in row.items()})


def norm(s):
    return ' '.join(s.split())


def label(el):
    return norm(' '.join(el.itertext()))


def path_of(u):
    return urlsplit(u).path or '/'


def simple(el):
    return {a:b for a,b in el.items() if a not in ('style','class')}


def family(path):
    parts = path.strip('/').split('/')
    if parts[0]=='fr': parts=parts[1:]
    if len(parts)==2:
        return {'products':'Product','produits':'Product','applications':'Application',
                'industries':'Industry','guides':'Guide','cities':'City','villes':'City'}.get(parts[0],'Detail')
    return {'':'Home','privacy':'Legal','confidentialite':'Legal','terms':'Legal','conditions':'Legal',
            'request-a-quote':'Quote','demander-une-soumission':'Quote','service-areas':'Delivery',
            'zones-desservies':'Delivery','contact':'Contact','about':'About','a-propos':'About',
            'faq':'FAQ'}.get((parts or [''])[0],'Directory')


def blocks(el):
    """Ordered copy. Keep paragraphs, headings, links, control labels and table cells distinguishable."""
    if el.tag in ('script','style') or not isinstance(el.tag,str):
        return
    if el.tag in ('h1','h2','h3','h4','h5','h6','li','p','button','td','th','option','text','label'):
        text = label(el) if el.tag in ('button','li','label') else norm(el.text_content())
        if text:
            yield dict(tag=el.tag,text=text)
        return
    if el.text and norm(el.text):
        yield dict(tag=el.tag,text=norm(el.text))
    for child in el:
        yield from blocks(child)
        if child.tail and norm(child.tail):
            yield dict(tag=el.tag,text=norm(child.tail))


def extract(rec):
    url = rec['url']
    route = path_of(url)
    source = (ROOT / rec['path']).read_bytes()
    assert digest(source) == rec['sha256']
    doc = dom.fromstring(source.decode('utf-8'))
    language = doc.get('lang')
    main = doc.xpath('//main')[0]
    # Move streamed React boundaries into their placeholder before walking the page.
    for t in doc.xpath('//template[starts-with(@id,"B:")]'):
        segment = doc.get_element_by_id('S:'+t.get('id')[2:])
        t.getparent().replace(t,segment)
        segment.drop_tag()
    structured = [json.loads(x) for x in doc.xpath('//script[@type="application/ld+json"]/text()')]
    for node in doc.xpath('//script|//style'):
        node.drop_tree()
    links = []
    for a in doc.xpath('//a[@href]'):
        zone = next((p.tag for p in a.iterancestors() if p.tag in ('main','header','footer')),'other')
        links.append(dict(zone=zone, label=label(a) or a.get('aria-label') or a.get('title',''), attributes=simple(a)))
    sections = []
    for el in main:
        if not isinstance(el.tag,str): continue
        data = list(blocks(el))
        if data: sections.append(dict(tag=el.tag,blocks=data))
    tables = []
    for t in main.xpath('.//table'):
        tables.append(dict(heading=next((label(h) for h in t.xpath('preceding::h2[1]')),''),
                           rows=[[label(c) for c in tr.xpath('./th|./td')] for tr in t.xpath('.//tr')]))
    faq = []
    for b in main.xpath('.//button[@aria-controls]'):
        panel = doc.get_element_by_id(b.get('aria-controls'),None)
        if panel is None or panel.get('role')!='region': continue
        faq.append(dict(question=label(b.xpath('./span')[0]), answer=norm(panel.text_content()),
                        expanded=b.get('aria-expanded')=='true'))
    buttons = [{'attributes': simple(n), 'label': label(n)} for n in doc.xpath('//button')]
    forms = []
    for form in doc.xpath('//form'):
        fields = []
        for n in form.xpath('.//input|.//textarea|.//select|.//button'):
            parent = n.xpath('ancestor::label[1]')
            if not parent and n.get('id'): parent = form.xpath('.//label[@for=$field]',field=n.get('id'))
            if not parent: parent = n.xpath('preceding-sibling::*[1][self::label]')
            fields.append(dict(tag=n.tag,attributes=simple(n),label=norm(' '.join(parent[0].xpath('./text()'))) if parent else '',
                               text=label(n) if n.tag!='select' else '', options=[dict(label=label(o),attributes=simple(o)) for o in n.xpath('./option')]))
        forms.append(dict(attributes=simple(form),fields=fields))
    media = []
    for img in doc.xpath('//img'):
        src = img.get('src')
        original = parse_qs(urlsplit(src).query).get('url',[src])[0]
        media.append(dict(original=original,attributes=simple(img)))
    copy = {zone:list(blocks(doc.xpath('//'+zone)[0])) for zone in ['header','footer']}
    copy['other'] = [b for n in doc.body.xpath('./*[not(self::header or self::footer or self::main)]') for b in blocks(n)]
    page = dict(url=url,path=route,language=language,kind=family(route),source=rec['path'],sha256=rec['sha256'],
                title=doc.findtext('.//title'),meta=[dict(n.items()) for n in doc.xpath('//meta')],
                headLinks=[dict(n.items()) for n in doc.xpath('//link')],
                structured=structured,headings=[dict(tag=n.tag,text=norm(n.text_content())) for n in doc.xpath('//h1|//h2|//h3|//h4|//h5|//h6')],
                sections=sections,shared=copy,faq=faq,tables=tables,forms=forms,buttons=buttons,media=media,links=links,
                ids=doc.xpath('//*[@id]/@id'),highlights=[norm(t.text_content()) for t in main.xpath('.//strong')])
    if route in ('/service-areas','/fr/zones-desservies'):
        page['regions'] = [label(t) for t in main.xpath('./section[4]/div/div/div')]
        assert len(page['regions'])==13
        page['mapPins']=[dict(city=a.get('aria-label'),path=a.get('href'),style=a.get('style')) for a in main.xpath('.//a[@class="chl-map-pin"]')]
        assert len(page['mapPins'])==16
    if route in ('/cities','/fr/villes'):
        page['cities'] = {a.get('href'): label(h) for h in main.xpath('.//h2') for a in h.xpath('../div/a[contains(@href,"/cities/") or contains(@href,"/villes/")]')}
        assert len(page['cities']) == 48
    # Require every main text character to survive, in order, ignoring whitespace.
    compact = lambda x: ''.join(x.split())
    assert compact(main.text_content()) == compact(fulltext(page)),route
    return page


def fulltext(page):
    return '\n'.join(b['text'] for s in page['sections'] for b in s['blocks'])


def markdown(page):
    # Markdown is for reading. Preserve low-level text runs and UI glyphs in JSON too.
    french=page['language']=='fr-CA'
    text=[f"# {page['title']}", f"{page['language']} · `{page['url']}`"]
    for i,s in enumerate(page['sections']):
        if i:text.append('---')
        pieces=s['blocks']
        j=0
        while j<len(pieces):
            tag,value=pieces[j]['tag'],pieces[j]['text']
            j+=1
            if re.fullmatch('h[1-6]',tag):
                text.append('#'*(int(tag[1])+1)+' '+value)
            elif tag=='button':
                text.append('**'+value+'**')
            elif tag=='td':
                cells=[value]
                while j<len(pieces) and pieces[j]['tag']=='td':
                    cells.append(pieces[j]['text'])
                    j+=1
                assert len(cells)%2==0
                lines=['| Champ | Valeur |' if french else '| Field | Value |','| --- | --- |']
                lines.extend('| '+a+' | '+b+' |' for a,b in zip(cells[::2],cells[1::2]))
                text.append('\n'.join(lines))
            elif tag=='li':
                lines=['- '+value]
                while j<len(pieces) and pieces[j]['tag']=='li':
                    lines.append('- '+pieces[j]['text'])
                    j+=1
                text.append('\n'.join(lines))
            elif tag in ('span','a','div','text','label','option'):
                lines=[value]
                while j<len(pieces) and pieces[j]['tag'] in ('span','a','div','text','label','option'):
                    more=pieces[j]['text']
                    if more=='/' or more in ('→',':','·') or lines[-1].endswith((' /',':',' ·')):
                        lines[-1]+=('' if more==':' and not french else ' ')+more
                    else:
                        lines.append(more)
                    j+=1
                text.append('<br>\n'.join(lines))
            else:
                text.append(value)
    if page['media']:
        text.append('## Images')
        text.append('\n'.join(f"- {v['attributes'].get('alt','')} `{v['original']}`" for v in page['media']))
    body_links = [f"- {l['label']} `{l['attributes']['href']}`" for l in page['links'] if l['zone']=='main']
    if body_links:
        text.extend(['## Liens' if french else '## Links','\n'.join(body_links)])
    return '\n\n'.join(text)+'\n'


def export():
    records = {r['url']:r for r in map(json.loads,(ROOT/'archive/responses.jsonl').read_text().splitlines())}
    sitemap = {path_of(u) for u in re.findall('<loc>(.*?)</loc>',(SITE/'sitemap.xml').read_text())}
    client = client_data(SITE/'_next/static/chunks')
    for name,data in client.items(): dump(CONTENT+'client/'+name+'.json',data)
    pages = {path_of(u):extract(r) for u,r in sorted(records.items()) if r['status']==200 and r.get('path','').startswith('site/')
             and r['mime']=='text/html' and r['path'].endswith('index.html')}
    assert not sitemap.difference(pages), sitemap.difference(pages)
    index = {}
    for path,d in pages.items():
        name = d['language'][:2]+(path[3:] if path.startswith('/fr/') else '' if path in ['/','/fr'] else path)+'/index'
        index[path] = dict(json=name+'.json', markdown=name+'.md', title=d['title'], kind=d['kind'], language=d['language'])
        dump(CONTENT+name+'.json',d)
        save(CONTENT+name+'.md',markdown(d))
    dump(CONTENT+'page-index.json',index)
    return records,sitemap,client,pages,index


def audit(records, sitemap, client, pages, index):
    # Infer intent from template and title. No keyword volumes or rankings are imputed.
    intent = {'Home':'supplier discovery','About':'supplier background','Legal':'policy information',
              'Contact':'contact supplier','Quote':'request pricing','FAQ':'common buyer questions',
              'Directory':'compare options','Delivery':'coverage and logistics','City':'local supply',
              'Product':'buy or compare product','Application':'select by application',
              'Industry':'select by industry','Guide':'research or compare'}
    issues, report, links, questions, tables, schema, cities, media, forms, contacts, pricing = ([] for _ in range(11))
    targets, inbound, graph = {},defaultdict(set),defaultdict(set)
    def issue(code, route, evidence):
        issues.append(dict(issue=code, path=route, detail=evidence))

    for route,page in pages.items():
        lang = page['language']
        tags = {m.get('name',m.get('property')):m.get('content','') for m in page['meta']}
        head = page['headLinks']
        canon = next((m['href'] for m in head if m.get('rel')=='canonical'),'')
        alts = {m['hreflang']:m['href'] for m in head if m.get('hreflang')}
        hreflang = {k:path_of(u) for k,u in alts.items()}
        targets[route] = hreflang
        switch = hreflang['fr-CA' if lang=='en-CA' else 'en-CA']
        header, footer = [], []
        for pos,l in enumerate(page['links'],1):
            href = l['attributes']['href']
            if l['label']=='FAQ' and href.endswith('/contact'):issue('faq-label-to-contact',route,href)
            if l['zone']=='header' and l['label']=='EN / FR': header.append(href)
            if l['zone']=='footer' and l['label'] in ('Français','English'): footer.append(href)
            url = urljoin(page['url'],href)
            u = urlsplit(url)
            host = u.hostname
            targeturl = u._replace(fragment='').geturl()
            rec = records.get(targeturl,{})
            internal = host in ('chloride.ca','www.chloride.ca')
            target = path_of(rec.get('final_url',targeturl))
            fragment = unquote(u.fragment)
            fragstate = ''
            if internal:
                if rec.get('status')!=200: issue('link-status',route,href)
                if target in pages and not href.startswith('#'):
                    graph[route].add(target)
                    if route!=target:inbound[target].add(route)
                if fragment:
                    count=pages.get(target,{}).get('ids',[]).count(fragment)
                    fragstate = 'ok' if count==1 else ('duplicate' if count else 'missing')
                    if count!=1:issue('fragment',route,href)
            links.append(dict(path=route,sequence=pos,zone=l['zone'],label=l['label'],aria_label=l['attributes'].get('aria-label'),href=href,
                              kind='internal' if internal else u.scheme,url=targeturl,status=rec.get('status'),
                              final_url=rec.get('final_url'),fragment=fragment,fragment_status=fragstate))
        if header!=[switch,switch]: issue('header-language',route,header)
        if footer!=[switch]:issue('footer-language',route,footer)
        if lang=='fr-CA':
            foreign = [l['label'] for l in page['links'] if l['zone']=='footer' and l['attributes']['href'].startswith('/fr/produits/')]
            if any('Chloride' in x or 'Rock Salt' in x for x in foreign):issue('english-footer-labels',route,foreign)
        for k,qty in Counter(page['ids']).items():
            if qty>1:issue('duplicate-id',route,k)
        if canon.rstrip('/') != page['url'].rstrip('/'):issue('different-canonical',route,canon)
        if alts.get(lang,'').rstrip('/') != page['url'].rstrip('/'):issue('hreflang-self',route,alts)
        if alts.get('x-default') != alts.get('en-CA'):issue('hreflang-default',route,alts)
        for u in alts.values():
            if not u.startswith(ORIGIN) or path_of(u) not in pages:issue('hreflang-missing',route,u)
        if tags.get('og:locale')!=lang.replace('-','_'):issue('og-locale',route,tags.get('og:locale'))
        if tags.get('og:url')!=canon:issue('og-url',route,tags.get('og:url'))
        for attr in ['og:image','twitter:image']:
            img=records.get(tags.get(attr),{})
            dimensions = [tags.get(attr+':width'),tags.get(attr+':height')]
            if img.get('status')!=200:
                issue('missing-card-image',route,attr)
            else:
                with Image.open(ROOT/img['path']) as im:
                    if list(map(str,im.size))!=dimensions:issue('card-size',route,attr)
        for k in ['description','robots','og:title','og:image:alt','og:description','og:type','twitter:card',
                  'twitter:title','twitter:description','twitter:image:alt']:
            if not tags.get(k):issue('empty-meta',route,k)
        h1 = [t['text'] for t in page['headings'] if t['tag']=='h1']
        if not page['title'] or len(h1)!=1 or not h1[0]: issue('missing-heading',route,h1)
        if page['title'].count('| Chloride.ca')>1:issue('repeated-title-brand',route,page['title'])
        if route not in sitemap: issue('outside-sitemap',route,canon)
        if 'noindex' in tags['robots'] and route in sitemap:issue('noindex-in-sitemap',route,canon)
        sch=page['structured']
        types = [a['@type'] for a in sch]
        if types.count('BreadcrumbList')>1: issue('multiple-breadcrumbs',route,[a['itemListElement'][-1]['name'] for a in sch if a['@type']=='BreadcrumbList'])
        for pos,o in enumerate(sch,1):
            kind=o['@type']
            schema.append(dict(path=route,lang=lang,position=pos,type=kind,heading=o.get('name') or o.get('headline') or o.get('serviceType'),
                               url=o.get('url',o.get('mainEntityOfPage')),description=o.get('description'),area_served=o.get('areaServed'),
                               offers=o.get('offers'),published=o.get('datePublished'),modified=o.get('dateModified'),
                               author=o.get('author'),language=o.get('inLanguage'),telephone=o.get('telephone'),facts=o))
            for item in o.get('itemListElement',[]):
                url=item.get('item',item.get('url',''))
                if url and path_of(url) not in pages:issue('structured-target',route,url)
            if kind=='BreadcrumbList' and path_of(o['itemListElement'][-1]['item'])!=route:
                issue('breadcrumb-destination',route,o['itemListElement'][-1]['item'])
            if kind=='ItemList' and len(o['itemListElement'])!=o.get('numberOfItems'):issue('item-list-size',route,o.get('numberOfItems'))
            if kind=='Article' and not o.get('datePublished'):issue('article-without-date',route,o.get('headline'))
            if kind=='Product' and not o.get('offers',{}).get('price'):issue('offer-without-price',route,o.get('name'))
        faq = [x for obj in sch if obj['@type']=='FAQPage' for x in obj['mainEntity']]
        for i in range(max(len(faq),len(page['faq']))):
            visible=page['faq'][i] if i<len(page['faq']) else {}
            encoded=faq[i] if i<len(faq) else {}
            same=visible.get('question')==encoded.get('name') and visible.get('answer')==encoded.get('acceptedAnswer',{}).get('text')
            questions.append(dict(path=route,language=lang,position=i+1,question=visible.get('question'),answer=visible.get('answer'),
                                  initially_expanded=visible.get('expanded'),structured_question=encoded.get('name'),
                                  structured_answer=encoded.get('acceptedAnswer',{}).get('text'),exact_match=same))
            if not same:issue('faq-mismatch',route,i+1)
        for i,t in enumerate(page['tables'],1):
            for j,(key,value) in enumerate(t['rows'],1):
                tables.append(dict(path=route,language=lang,table=i,heading=t['heading'],row=j,label=key,value=value))
        for i,g in enumerate(page['media'],1):
            info=g['attributes']
            if not info.get('alt'):issue('empty-image-alt',route,g['original'])
            media.append(dict(path=route,language=lang,position=i,original=g['original'],alt=info.get('alt'),src=info.get('src'),
                              sizes=info.get('sizes'),srcset=info.get('srcset'),loading=info.get('loading')))
        for form in page['forms']: forms.append(dict(path=route,language=lang,fields=form['fields'],attributes=form['attributes']))
        emails=sorted(set(re.findall(r'[\w.+-]+@chloride\.ca',fulltext(page),flags=re.I)))
        tel=sorted(set(l['attributes']['href'] for l in page['links'] if l['attributes']['href'].startswith('tel:')))
        contacts.append(dict(path=route,language=lang,emails=emails,phone=tel,displayed=sorted(set(l['label'] for l in page['links'] if l['attributes']['href'] in tel)),
                             structured=[a['telephone'] for a in sch if a.get('telephone')]))
        for b in [b for s in page['sections'] for b in s['blocks']]:
            if re.search(r'\b(?:pric(?:e[sd]?|ing)|costs?|rates?|prix|coûts?|tarifs?|tarification)\b|\$',b['text'],re.I):
                pricing.append(dict(path=route,language=lang,tag=b['tag'],text=b['text']))
        if page['kind']=='City':
            place=next(a for a in sch if a['@type']=='Place')
            service=next(a for a in sch if a['@type']=='Service')
            city_links=[x['attributes']['href'] for x in page['links'] if x['zone']=='main']
            by_type=lambda k: [h for h in city_links if pages.get(h,{}).get('kind')==k]
            region=pages['/cities' if lang.startswith('en') else '/fr/villes']['cities'][route]
            temp,=re.findall(r'[-−]?\d+ °C',page['faq'][1]['answer'])
            pop,=re.findall(r'\b(?:\d+[ ,]000|\d+\.\d+ million)\b',' '.join(page['highlights']))
            assert temp in fulltext(page) and pop in fulltext(page),route
            cities.append(dict(path=route,language=lang,city=place['name'],region=region,service_area=service['areaServed']['name'],
                               temperature_label=temp,population_label=pop,highlights=page['highlights'],supply=service['description'],
                               products=by_type('Product'),applications=by_type('Application'),nearby=by_type('City'),
                               image=page['media'][0]['original'] if page['media'] else None))
            if lang=='fr-CA':
                matches = sorted(set(re.findall(r'\b(?:rock salt|calcium chloride|ice melt|magnesium chloride|sodium chloride)\b',fulltext(page),re.I)))
                if matches:issue('english-city-product-terms',route,matches)
        report.append(dict(path=route,language=lang,kind=page['kind'],intent=intent.get(page['kind'],'detail'),
                           topic=page['title'].split(' | ')[0],title=page['title'],description=tags.get('description'),h1=h1[0] if h1 else '',
                           headings=page['headings'],canonical=canon,en=alts['en-CA'],fr=alts['fr-CA'],x_default=alts['x-default'],
                           header_switch=header,footer_switch=footer,robots=tags.get('robots'),in_sitemap=route in sitemap,
                           google_verification=bool(tags.get('google-site-verification')),og={k:v for k,v in tags.items() if k and k.startswith('og:')},
                           twitter={k:v for k,v in tags.items() if k and k.startswith('twitter:')},schema=types,
                           faq=len(page['faq']),tables=len(page['tables']),images=len(page['media']),forms=len(page['forms']),
                           anchors=len(page['links']),source=page['source'],content=CONTENT+index[route]['json'],
                           text_sha256=digest(fulltext(page).encode())))
    # Shortest click distance from the two roots, ignoring scripts, head links and self fragments.
    depth={'/':0,'/fr':0}
    queue=deque(depth)
    while queue:
        src=queue.popleft()
        for target in sorted(graph[src]):
            if target not in depth:
                depth[target]=depth[src]+1
                queue.append(target)
    for row in report:
        route=row['path']
        row.update(depth=depth.get(route),incoming_pages=len(inbound[route]))
        if route not in depth:issue('unreachable',route,'No path from either homepage through anchors')
        if not inbound[route]:issue('no-inbound',route,'No incoming anchor from another route')
        for k in ['en-CA','fr-CA']:
            if targets.get(targets[route][k])!=targets[route]:issue('alternate-return',route,k)
    pairs=[]
    for en,fr in sorted(set((t['en-CA'],t['fr-CA']) for t in targets.values())):
        pair=dict(en_path=en,fr_path=fr,kind=pages[en]['kind'],en_title=pages[en]['title'],fr_title=pages[fr]['title'],
                  en_faq=len(pages[en]['faq']),fr_faq=len(pages[fr]['faq']),
                  reciprocal=targets[en]==targets[fr],listed=en in sitemap and fr in sitemap)
        pairs.append(pair)
        if pair['en_faq']!=pair['fr_faq']:issue('different-faq-count',en,[fr,pair['en_faq'],pair['fr_faq']])
    for key in ('title','description','h1','text_sha256'):
        groups=defaultdict(list)
        for r in report:groups[r[key]].append(r['path'])
        for paths in groups.values():
            if len(paths)>1:issue('duplicate-'+key,paths[0],paths[1:])
    for name,rows in [('pages',report),('links',links),('language-pairs',pairs),('questions',questions),
                      ('tables',tables),('schema',schema),('cities',cities),('media',media),('issues',issues),
                      ('contacts',contacts),('pricing-mentions',pricing)]:
        writecsv(name,rows)
    dump(CONTENT+'forms.json',forms)
    dump(CONTENT+'locations.json',dict(en=pages['/service-areas']['regions'],fr=pages['/fr/zones-desservies']['regions'],cities=cities,
            mapPins={p:pages[p]['mapPins'] for p in ('/service-areas','/fr/zones-desservies')}))
    dump(CONTENT+'contacts.json',dict(browser_phone=client['navigation']['PHONE'],tel=client['navigation']['PHONE_HREF'],
                                      pages_with_email=[row for row in contacts if row['emails']],
                                      schema_organizations=[o for page in pages.values() for o in page['structured'] if o['@type']=='Organization']))
    # Check that every client image record and route refers to an archived item.
    for group in ['products','applications','industries','guides']:
        for row in client[group]:
            for lang,route in row['paths'].items():
                assert route in pages and targets[route][lang+'-CA']==route
                assert (SITE/row['image']['src'][1:]).is_file()
                assert any(m['original']==row['image']['src'] for m in pages[route]['media']),route
    internal=[a for a in links if a['kind']=='internal']
    return dict(paths=len(pages),languages=Counter(d['language'] for d in pages.values()),
                families=Counter(d['kind'] for d in pages.values()),sitemap=len(sitemap),pairs=len(pairs),click_depth=Counter(depth.values()),
                title_count=len(set(d['title'] for d in pages.values())),description_count=len(set(r['description'] for r in report)),
                h1_count=len(set(r['h1'] for r in report)),headings=sum(len(d['headings']) for d in pages.values()),
                anchors=len(links),internal=len(internal),internal_urls=len(set(a['url'] for a in internal)),fragment_links=sum(bool(a['fragment']) for a in internal),
                link_statuses=Counter(a['status'] for a in internal),fragment_statuses=Counter(a['fragment_status'] for a in internal if a['fragment']),
                tel=sum(a['kind']=='tel' for a in links),images=len(media),original_image_paths=len(set(x['original'] for x in media)),
                scripts=len(schema),types=Counter(r['type'] for r in schema),structured_questions=sum(bool(q['structured_question']) for q in questions),
                displayed_questions=sum(bool(q['question']) for q in questions),matched_questions=sum(q['exact_match'] for q in questions),
                unique_faq_pairs=len(set((q['question'],q['answer']) for q in questions)),
                forms=len(forms),form_fields=sum(len(f['fields']) for f in forms),cities=len(cities),emails=Counter(e for t in contacts for e in t['emails']),
                tables=sum(len(d['tables']) for d in pages.values()),table_rows=len(tables),pricing_mentions=len(pricing),
                issues=Counter(i['issue'] for i in issues))


def review_candidates(client):
    """Only named category translations and matching short product addresses have deterministic candidates."""
    suggest={}
    for group in ('products','industries','applications','guides'):
        for record in client[group]:
            en,fr=record['paths']['en'],record['paths']['fr']
            e,f=en.rsplit('/',1)[1],fr.rsplit('/',1)[1]
            suggest[en.rsplit('/',1)[0]+'/'+f]=en
            suggest[fr.rsplit('/',1)[0]+'/'+e]=fr
            if group=='products':
                suggest['/'+e]=en
                suggest['/fr/'+f]=fr
    return suggest


def reconcile(records, pages, index, client, stats):
    from content_lookup import lookup
    candidates=review_candidates(client)
    resources=[]
    migration=[]
    aliases=[]
    for url,r in sorted(records.items()):
        u=urlsplit(url)
        host=u.hostname
        route=u.path
        suffix=route+('?' + u.query if u.query else '')
        dest=ORIGIN+suffix
        candidate=''
        if host not in ('chloride.ca','www.chloride.ca'):
            group='Integration'
            dest=''
            action='Archive only. Obtain approval before any replacement integration.'
        elif 'redirect' in r:
            group='Redirect'
            dest=r['final_url'].replace('https://www.chloride.ca/','https://chloride.ca/')
            action='Retain status. Directly target canonical HTTPS address.'
        elif r['status']==404:
            group='Missing'
            candidate=candidates.get(route,'')
            dest=''
            action='Keep 404. Check historical traffic before adding an exact equivalent.'
        elif r['status']!=200:
            group='Review'
            dest=''
            action='Check manually.'
        elif r['mime']=='text/html':
            assert route in pages, url
            group='Page'
            action='Retain 200 and exact path.'
            if host=='www.chloride.ca':
                group='WWW alias'
                action='Proposed 301 to HTTPS apex. Preserve path and query.'
            if u.query:
                group='Quote choice' if host=='chloride.ca' else 'WWW quote choice'
                if host=='chloride.ca': action='Preserve query, selection and #quote-form.'
            if group!='Page':
                aliases.append(dict(url=url,status=r['status'],group=group,base=ORIGIN+route,
                               same_as_base=r['sha256']==pages[route]['sha256'],file=r['path'],sha256=r['sha256']))
        elif route=='/_next/image':
            group='Optimizer'
            q=parse_qs(u.query)
            dest=ORIGIN+'/resized/'+q['w'][0]+q['url'][0]
            action='Rewrite only validated source, width and quality tuples to local assets.'
        elif route.endswith('.js'):
            group='Browser code'
            dest=''
            action='Archive only. Replaced by local interaction scripts.'
        else:
            group='Resource'
            action='Retain resource at path. Check content type and cache policy.'
        resources.append(dict(r,group=group))
        migration.append(dict(url=url,status=r['status'],group=group,redirect=r.get('redirect'),
                              final_url=r.get('final_url'),final_status=r.get('final_status'),suggested_target=dest,
                              action=action,review_only_candidate=candidate,file=r.get('path')))
    writecsv('migration',migration)
    writecsv('aliases',aliases)
    for source,group in [('webp.jsonl','Negotiated WebP'),('components.jsonl','React'),('prefetch.jsonl','Prefetch')]:
        for r in map(json.loads,(ROOT/'archive'/source).read_text().splitlines()):
            resources.append(dict(r,group=group if source=='webp.jsonl' else group+' '+r['kind'],
                                  lang=pages.get(path_of(r['url']),{}).get('language','')))
    resources.sort(key=lambda d:(d['group'],d['url']))
    save(REPORT+'lookup.html',lookup(pages,index,resources))
    stats.update(responses=len(records),response_statuses=Counter(r['status'] for r in records.values()),
                 search_entries=len(resources),response_groups=Counter(r['group'] for r in resources),
                 review_candidates=sum(bool(r['review_only_candidate']) for r in migration),
                 aliases_with_matching_body=sum(r['same_as_base'] for r in aliases),
                 exports={ext:sum(1 for _ in (OUT/CONTENT).rglob('*.'+ext)) for ext in ['json','md']})
    dump(REPORT+'summary.json',stats)


def run():
    records, sitemap, client, pages, index=export()
    stats=audit(records, sitemap, client, pages, index)
    reconcile(records, pages, index, client, stats)
    return stats


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,help='Write a fresh report tree in a new directory. Default checks existing exports.')
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        OUT=Path(tmp)
        if args.output:
            OUT=args.output.resolve()
            OUT.mkdir(parents=True,exist_ok=False)
        stats=run()
        if args.output:
            print(json.dumps(stats,indent=2))
        else:
            written={p.relative_to(OUT):p.read_bytes() for p in OUT.rglob('*') if p.is_file()}
            existing={p.relative_to(ROOT) for d in (CONTENT,REPORT) for p in (ROOT/d).rglob('*')
                      if p.is_file() and p.name not in ('README.md','SEO-AEO.md')}
            if set(written)!=existing:raise ValueError('Inventory changed: '+str(existing.symmetric_difference(written)))
            for name,body in written.items():
                if (ROOT/name).read_bytes()!=body:raise ValueError(name)
            print(f'All {len(written)} generated files match the local capture.')
