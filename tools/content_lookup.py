"""Build the self-contained archival lookup. No raw HTML documents are opened by it."""
import json

TEMPLATE = r'''<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>Chloride.ca · Archive search</title>
<style>
*{box-sizing:border-box}
body{margin:0;color:#0b1f38;font:16px/1.5 system-ui,sans-serif;background:#f4f6f7}
header{padding:2.6rem 0 1.8rem;background:#0b1f38;color:#fff}
main,.wrap{max-width:1040px;width:94%;margin:auto}
h1{margin:.25rem 0;font-size:clamp(1.75rem,6vw,2.25rem);line-height:1.1}
header a{color:#f4cb6a}
p{margin:.5rem 0}
nav,form,.bar,.jump{display:flex;gap:.65rem;flex-wrap:wrap;align-items:center}
nav a{font-size:.88rem}
form{margin:1.5rem 0 1rem}
label{display:grid;gap:.2rem;font-weight:650;font-size:.8rem;max-width:100%}
label.query{flex:1 1 265px}
input,select,button{width:100%;border:1px solid #8297ac;border-radius:4px;padding:.68rem;font-size:1rem;background:#fff;color:#0b1f38}
button{cursor:pointer;width:auto;background:#0b1f38;color:#fff;font-weight:650;padding:.4rem .75rem}
button:disabled{opacity:.4;cursor:default}
.bar{justify-content:space-between;padding:.5rem 0}
#count{font-weight:680}
#items{display:grid;gap:.65rem;list-style:none;padding:0}
li{background:white;padding:1rem 1.25rem;border:1px solid #dce4ea;border-radius:5px;overflow-wrap:anywhere}
small{letter-spacing:.03em;font-weight:620;color:#4b6178}
h2{font-size:1.1rem;line-height:1.25;margin:.3rem 0}
code{font-size:.85rem}
li p{font-size:.93rem;color:#37495a}
a{color:#095979;text-underline-offset:3px}
footer{font-size:.9rem;padding:1rem 0 2.5rem}
</style>
<header>
<div class="wrap">
<div>CHLORIDE.CA 　/　 17 DEC 2026</div>
<h1>Archive search</h1>
<p>Find English and French pages, copy, metadata and captured resources on disk.</p>
<nav><a href="SEO-AEO.md">Search audit</a><a href="pages.csv">Page inventory</a><a href="language-pairs.csv">Translations</a><a href="questions.csv">FAQ</a><a href="migration.csv">Migration</a><a href="../../archive/content/README.md">Content guide</a></nav>
</div>
</header>
<main>
<form id="filters">
<label>Search in<select id="view"><option value="pages">Pages</option><option value="files">Responses</option></select></label>
<label class="query">All words<input id="q" type="search" placeholder="e.g. calcium Toronto" autocomplete="off"></label>
<label>Language<select id="lang"><option value="">All</option><option value="en-CA">English</option><option value="fr-CA">Français</option></select></label>
<label>Group<select id="group"></select></label>
</form>
<div class="bar"><span id="count" role="status"></span><div class="jump"><button id="prev">Previous</button><button id="next">Next</button></div></div>
<ul id="items"></ul>
<footer>JSON and Markdown open local files. Preview uses the rebuilt site on 127.0.0.1 port 8787. Response paths are relative to the repository root. Open archived HTML and scripts only as text.</footer>
</main>
<script id="data" type="application/json">DATA_BLOCK</script>
<script>
'use strict';
const $ = id => document.getElementById(id);
const search = JSON.parse($('data').textContent), size=30;
const plain = text => text.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');
const allText = item => plain(Object.values(item).join(' '));
const terms = {pages:search.pages.map(allText), files:search.files.map(allText)};
let page=0;
const make = (container, tag, text) => {
  const element = document.createElement(tag);
  element.textContent = text;
  container.appendChild(element);
  return element;
};
function setGroups(){
  $('group').replaceChildren();
  make($('group'),'option','All').value='';
  const groups = new Set(search[$('view').value].map(item => item.group));
  for(const option of Array.from(groups).sort()) make($('group'),'option',option).value=option;
}
function render(reset=true){
  if(reset) page=0;
  const view=$('view').value, words=plain($('q').value).split(/\s+/).filter(Boolean);
  const items=search[view].filter((row,i)=>(!$('group').value||$('group').value===row.group)
    && (!$('lang').value||$('lang').value===row.lang)
    && words.every(w=>terms[view][i].includes(w)));
  const start=page*size, end=Math.min(start+size,items.length);
  $('prev').disabled=page===0;
  $('next').disabled=end>=items.length;
  $('count').textContent=items.length?(start+1)+'–'+end+' of '+items.length+' results':'No results. Try another word or clear the filters.';
  $('items').replaceChildren();
  for(const item of items.slice(start,end)){
    const li=make($('items'),'li','');
    if(item.lang)li.lang=item.lang;
    make(li,'small',[item.group,item.lang,item.status,item.mime,item.bytes].filter(Boolean).join('  ·  '));
    if(view==='pages'){
      make(li,'h2',item.title);
      make(li,'code',item.path);
      const source=plain(item.text);
      const match=words.map(w=>source.indexOf(w)).find(v=>v>=0);
      if(match===undefined) make(li,'p',item.description);
      else{
        const first=Math.max(match-72,0);
        make(li,'p',(first?'…':'')+item.text.slice(first,first+240)+(item.text.length>first+240?'…':''));
      }
      const nav=make(li,'nav','');
      for(const [text,destination] of [['JSON',item.json],['Markdown',item.markdown],['Translation',item.pair]]){
        make(nav,'a',text).href='../../archive/content/'+destination;
      }
      make(nav,'a','Preview').href='http://127.0.0.1:8787'+item.path;
    }else{
      make(li,'h2',item.url);
      make(li,'code',item.path);
      make(li,'p','SHA-256  '+item.sha);
      if(item.redirect)make(li,'p','Redirect → '+item.redirect);
    }
  }
}
$('filters').onsubmit=e=>e.preventDefault();
$('filters').oninput=e=>{if(e.target.id==='view')setGroups();render()};
$('prev').onclick=()=>{page--;render(false)};
$('next').onclick=()=>{page++;render(false)};
setGroups();render();
</script></html>
'''


def lookup(pages, index, resources):
    entries=[]
    for path,p in pages.items():
        pair=next(l['href'] for l in p['headLinks'] if l.get('hreflang')==('fr-CA' if p['language']=='en-CA' else 'en-CA'))
        opposite=pair.removeprefix('https://chloride.ca') or '/'
        body=' '.join(b['text'] for s in p['sections'] for b in s['blocks'])
        shared=' '.join(b['text'] for blocks in p['shared'].values() for b in blocks)
        description=next(m['content'] for m in p['meta'] if m.get('name')=='description')
        terms=' '.join(m.get('content','') for m in p['meta'] if m.get('name')!='google-site-verification')
        terms+=' '+' '.join(m['attributes'].get('alt','') for m in p['media'])
        terms+=' '+' '.join(l['attributes']['href'] for l in p['links'])
        terms+=' '+' '.join(a['@type'] for a in p['structured'])
        entries.append(dict(path=path,title=p['title'],lang=p['language'],group=p['kind'],text=body+' '+shared,
                            description=description,terms=terms,json=index[path]['json'],
                            markdown=index[path]['markdown'],pair=index[opposite]['markdown']))
    files=[dict(group=d['group'],lang=d.get('lang',''),status=d['status'],mime=d.get('mime',''),bytes=f"{d.get('bytes',0):,} B",
                url=d['url'],path=d.get('path',''),sha=d.get('sha256',''),redirect=d.get('redirect','')) for d in resources]
    data=json.dumps(dict(pages=entries,files=files),ensure_ascii=False,separators=(',',':'))
    return TEMPLATE.replace('DATA_BLOCK',data.replace('<','\\u003c'))
