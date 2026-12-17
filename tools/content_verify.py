"""Verify reusable exports independently against the archived HTML with Python 3.9+ only."""
import csv
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import urljoin, urlsplit

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT
DATA=OUT/'archive/content'
REPORT=OUT/'docs/content'


def compact(s):
    return ''.join(s.split())


def sha(content):
    return hashlib.sha256(content).hexdigest()


def verify(test, msg):
    if not test:
        raise ValueError(msg)


def load(file):
    return json.loads(file.read_bytes())


def read_csv(name):
    with (REPORT/(name+'.csv')).open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))


class Original(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.mode=None
        self.in_body=False
        self.title=''
        self.copy=[]
        self.headings=[]
        self.links=[]
        self.metas=[]
        self.resources=[]
        self.images=[]
        self.schema=[]
        self.scripts=[]
        self.controls=[]
        self.cells=[]
        self.feed(source)
        self.close()

    def handle_starttag(self,tag,attrs):
        a={k:v or '' for k,v in attrs}
        if tag=='body':
            self.in_body=True
        elif tag=='a' and 'href' in a:
            self.links.append(a['href'])
        elif tag=='img':
            self.images.append(a)
        elif tag=='link':
            self.resources.append(a)
        elif tag=='meta':
            self.metas.append(a)
        elif tag=='script':
            self.mode='ld' if a.get('type')=='application/ld+json' else 'script'
            self.scripts=[]
        elif tag in ('title','style'):
            self.mode=tag
        elif re.fullmatch('h[1-6]',tag):
            self.headings.append([tag,''])
            self.mode='heading'
        elif tag in ('td','th'):
            self.mode='cell'
            self.cells.append('')
        elif tag in ('input','select','textarea'):
            self.controls.append(a.get('name',''))

    def handle_endtag(self,tag):
        if tag=='script' and self.mode=='ld':
            self.schema.append(json.loads(''.join(self.scripts)))
        if tag in ('script','style','title','td','th') or re.fullmatch('h[1-6]',tag):
            self.mode=None

    def handle_data(self,value):
        if self.mode=='ld':
            self.scripts.append(value)
        elif self.mode=='title':
            self.title+=value
        elif self.in_body and self.mode not in ('style','script'):
            self.copy.append(value)
            if self.mode=='heading':
                self.headings[-1][1]+=value
            elif self.mode=='cell':
                self.cells[-1]+=value


def compare_browser(index):
    """Use archived browser fingerprints without a browser or a network connection."""
    def sig(x):
        return sha(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf-8'))

    products={p['slug']:p for p in load(DATA/'client/products.json')}
    expected=set(index)
    expected.update(path+'?product='+slug for path in ['/request-a-quote','/fr/demander-une-soumission'] for slug in products)
    for device in ('desktop','mobile'):
        observations=load(ROOT/'docs/checks'/('live-'+device+'.json'))['pages']
        verify(set(observations)==expected,device+' live path coverage')
        for url,item in observations.items():
            route,query,params=url.partition('?')
            p=load(DATA/index[route]['json'])
            verify(item['document']['sha256']==p['sha256'],device+' document '+url)
            data={key:sig(compact(''.join(b['text'] for b in p['shared'][key]))) for key in ('header','footer')}
            data.update(main=sig(compact(''.join(b['text'] for s in p['sections'] for b in s['blocks']))),
                        title=p['title'],lang=p['language'],imgCount=len(p['media']),linkCount=len(p['links']),
                        headings=sig([[h['tag'].upper(),h['text']] for h in p['headings']]),schema=sig(p['structured']),
                        meta=sig([[m.get('name',''),m.get('property'),m.get('content',''),m.get('charset')]
                                  for m in p['meta'] if m.get('name')!='next-size-adjust' and 'http-equiv' not in m]),
                        semantics=sig([[l['rel'],l.get('hreflang',''),l['href']] for l in p['headLinks']
                                       if l['rel'] in ('canonical','alternate','manifest','icon')]))
            choice=products[params.removeprefix('product=')]['name'+p['language'][:2].title()] if query else ''
            fields=[]
            for form in p['forms']:
                for control in form['fields']:
                    tag=control['tag']
                    if tag=='button':continue
                    attrs=control['attributes']
                    field_type=attrs.get('type',{'textarea':'textarea','select':'select-one','input':'text'}[tag])
                    fields.append([attrs['name'],field_type,'required' in attrs,None if tag=='select' else int(attrs.get('minlength','-1')),
                                   choice if attrs['name']=='product' else ''])
            data['form']=sig(fields)
            for key,value in data.items():
                verify(value==item['render'][key],device+' browser '+key+' '+url)
    print(f'Matched {len(expected)} page and quote states to saved live desktop and mobile fingerprints.')


def run():
    index=load(DATA/'page-index.json')
    summary=load(REPORT/'summary.json')
    pages={row['path']:row for row in read_csv('pages')}
    records={r['url']:r for r in map(json.loads,(ROOT/'archive/responses.jsonl').read_text().splitlines())}
    sitemap={urlsplit(u).path for u in re.findall(r'<loc>([^<]+)</loc>',(ROOT/'site/sitemap.xml').read_text())}
    expect={route for row in read_csv('language-pairs') for route in (row['en_path'],row['fr_path'])}
    verify(set(index)==set(pages)==expect==sitemap,'Public page inventory')
    linked=set()
    count=0
    for route,entry in index.items():
        page=load(DATA/entry['json'])
        md=(DATA/entry['markdown']).read_text('utf-8')
        source=(ROOT/page['source']).read_bytes()
        verify(sha(source)==page['sha256']==records[page['url']]['sha256'],route+' digest')
        original=Original(source.decode('utf-8'))
        verify(page['title']==original.title==entry['title']==pages[route]['title'],route+' title')
        verify(page['meta']==original.metas and page['headLinks']==original.resources,route+' head')
        verify(page['structured']==original.schema,route+' JSON-LD')
        ordered_links = page['links']
        if b'id="S:0"' in source:
            ordered_links = sorted(ordered_links,key=lambda a:a['zone']=='main')
        verify([a['attributes']['href'] for a in ordered_links]==original.links,route+' anchors')
        verify([x['attributes']['src'] for x in page['media']]==[x['src'] for x in original.images],route+' images')
        verify([x['attributes'].get('alt') for x in page['media']]==[x.get('alt') for x in original.images],route+' alt')
        verify([[h['tag'],compact(h['text'])] for h in page['headings']]==[[a,compact(b)] for a,b in original.headings],route+' headings')
        verify([f['attributes'].get('name','') for row in page['forms'] for f in row['fields'] if f['tag']!='button']==original.controls,route+' controls')
        verify([compact(c) for obj in page['tables'] for row in obj['rows'] for c in row]==[compact(c) for c in original.cells],route+' tables')
        ordered=[''.join(b['text'] for b in s['blocks']) for s in page['sections']]
        # Source files use either a React stream after the footer or ordinary in-place HTML.
        shared=page['shared']
        inline=[x['text'] for x in shared['other']]
        header=[x['text'] for x in shared['header']]
        footer=[x['text'] for x in shared['footer']]
        whole=inline[:1]+header+(footer+inline[1:]+ordered if b'id="S:0"' in source else ordered+footer+inline[1:])
        verify(compact(''.join(whole))==compact(''.join(original.copy)),route+' complete body copy')
        stripped=compact(md)
        for s in page['sections']:
            for b in s['blocks']:
                verify(compact(b['text']) in stripped,route+' omitted Markdown block '+b['text'][:45])
        for image in original.images:
            linked.add(urljoin(page['url'],image['src']))
            for alt in image.get('srcset','').split(','):
                if alt.strip(): linked.add(urljoin(page['url'],alt.split()[0]))
        count+=len(original.schema)
    for url in linked:
        verify(records[url]['status']==200,url)
    for rec in read_csv('aliases'):
        verify(sha((ROOT/rec['file']).read_bytes())==rec['sha256']==records[rec['base']]['sha256'],rec['url'])
    for row in read_csv('links'):
        if row['kind']=='internal':
            verify(row['status']=='200' and row['fragment_status'] in ('','ok'),row)
    for filename in DATA.rglob('*.json'): load(filename)
    questions=read_csv('questions')
    verify(all(q['question']==q['structured_question'] and q['answer']==q['structured_answer'] for q in questions),'FAQ')
    verify(count==summary['scripts'] and len(questions)==summary['matched_questions'],'Schema totals')
    verify({r['url'] for r in read_csv('migration')}==set(records),'URL migration inventory')
    compare_browser(index)
    print(f'Verified {len(index)} HTML-to-JSON and Markdown exports, {count} schemas, {len(questions)} FAQ pairs and {len(linked)} referenced image responses.')


if __name__=='__main__':
    run()
