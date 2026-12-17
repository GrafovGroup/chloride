#!/usr/bin/env python3
"""Build the file://-compatible visual index from visual.py output."""
from pathlib import Path
import csv
import json
import sys

HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file:; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Chloride.ca · Visual reference</title>
<style>
:root {font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:#0f2742;background:#f4f6f9;--accent:#f59e0b}
* {box-sizing:border-box}
body,h1,p,h2 {margin:0}
header {background:#0b1f38;color:white;border-bottom:4px solid var(--accent)}
.container {max-width:1392px;margin:auto;padding:24px clamp(14px,3.1vw,48px)}
header>.container {display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:24px}
.word {font-size:1.3rem;font-weight:900;letter-spacing:.02em}
.word b {color:var(--accent)}
h1 {font-size:clamp(1.6rem,4.3vw,2.5rem);font-weight:760;letter-spacing:-.025em}
p {color:#d9e1ed}
nav {display:flex;align-items:center;gap:20px;flex-wrap:wrap}
header a {color:white}
a {color:#133f74;text-underline-offset:3px}
.row {display:flex;align-items:end;gap:14px;flex-wrap:wrap}
label {display:flex;flex-direction:column;gap:6px;font-size:.815rem;font-weight:650}
button,select,input,.action {font:inherit;font-weight:500;line-height:1.4;border:1px solid #a4b2c3;background:white;color:inherit;border-radius:4px;padding:10px 12px;min-height:44px}
input,select {font-size:1rem}
button,.action {cursor:pointer}
button:hover,.action:hover {background:#e9eef5;border-color:#486480}
button:disabled {opacity:.55;cursor:default}
button:focus-visible,a:focus-visible,select:focus-visible,input:focus-visible {outline:3px solid #f59e0b;outline-offset:3px}
input {min-width:0;width:100%}
.query {flex:1 1 18rem;min-width:0}
#status {font-size:.94rem;color:#3c4d62;margin:22px 0 16px}
#grid {display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,275px),1fr));gap:20px}
.shot {display:flex;flex-direction:column;text-decoration:none;color:inherit;border:1px solid #d4dce6;background:white;min-width:0;border-radius:7px;overflow:hidden}
.shot:hover {box-shadow:0 6px 22px -10px #10294155;border-color:#647995}
.top {height:184px;overflow:hidden;border-bottom:1px solid #e4e9f0;background:#e4e9f0;display:flex;align-items:flex-start;justify-content:center}
.top img {width:100%;display:block;height:auto}
.top.mobile img {width:58%}
.copy {padding:15px;display:flex;flex-direction:column;flex:1;gap:6px}
.line {display:flex;gap:6px;justify-content:space-between;flex-wrap:wrap;color:#9a5b1f;font-weight:650;font-size:.77rem;text-transform:uppercase;letter-spacing:.045em}
.copy strong {font-size:1.08rem;line-height:1.3}
small {font:12px/1.4 ui-monospace,SFMono-Regular,Consolas,monospace;color:#52647a;overflow-wrap:anywhere}
.copy small {margin-top:auto;padding-top:7px}
dialog {width:100vw;height:100dvh;max-height:none;max-width:none;padding:0;border:none;background:#d9e1ed;color:inherit}
dialog[open] {display:flex;flex-direction:column}
body:has(dialog[open]) {overflow:hidden}
#bar {background:white;display:flex;gap:10px;justify-content:space-between;flex-wrap:wrap;align-items:center;padding:12px 18px;border-bottom:1px solid #a4b2c3}
#meta {flex:1 1 285px;min-width:0}
#label {font-size:1rem;line-height:1.2}
#info {font-size:.78rem;display:block;margin-top:4px}
#actions {display:flex;gap:8px;flex-wrap:wrap}
#actions>* {font-size:.85rem;min-height:38px;padding:8px 10px}
#close {background:#0b1f38;color:#fff}
#stage {overflow:auto;flex:1;min-height:0;padding:14px}
#image {display:block;max-width:100%;margin:0 auto;box-shadow:0 10px 30px -12px #0b1f3888}
#image.actual {max-width:none}
@media (max-width:540px){
  #bar{padding:9px 12px}
  #actions {gap:5px}
  #actions>* {font-size:.77rem;padding:6px 8px;min-height:36px}
  #stage {padding:4px}
  .container {padding-top:16px;padding-bottom:16px}
  nav {gap:12px}
  .row {gap:10px}
}
</style>
</head>
<body>
<header><div class="container"><div>
<div class="word">CHLORIDE<b>.CA</b></div>
<h1>Visual reference</h1>
<p>December 17, 2026 · Original public capture · __TOTAL__ lossless screenshots</p>
</div>
<nav aria-label="Reference files"><a href="README.md">Design notes</a><a href="measurements.json">Measurements</a><a href="requests.json">Requests</a></nav>
</div></header>
<main class="container">
<div class="row">
<label class="query">Find a title, path or interaction<input type="search" id="query" placeholder="e.g. Toronto, chlorure, menu"></label>
<label>Section<select id="category"><option value="">All sections</option></select></label>
<label>Page language<select id="lang"><option value="en">English</option><option value="fr">Français</option></select></label>
<label>Viewport<select id="device"><option value="desktop">Desktop</option><option value="mobile">Mobile</option></select></label>
</div>
<div id="status" aria-live="polite"></div>
<div id="grid"></div>
<noscript>Enable JavaScript to use the gallery or open the images directory directly.</noscript>
</main>
<dialog id="viewer" aria-labelledby="label">
<div id="bar">
<div id="meta"><h2 id="label"></h2><small id="info"></small></div>
<div id="actions">
<button type="button" id="prev" aria-label="Previous capture">←</button>
<button type="button" id="next" aria-label="Next capture">→</button>
<button type="button" id="language"></button>
<button type="button" id="switch"></button>
<button type="button" id="size">Actual size</button>
<a id="original" class="action" target="_blank" rel="noopener">Image</a>
<button type="button" id="close">Close</button>
</div>
</div>
<div id="stage" tabindex="0" aria-label="Scrollable screenshot"><img id="image" alt=""></div>
</dialog>
<script>
const shots=__DATA__, $=id=>document.getElementById(id), ui=['query','category','lang','device'].map($);
const viewer=$('viewer'), stage=$('stage'), image=$('image'), grid=$('grid');
const norm=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');
const text=(s,tag='span',css='')=>{const el=document.createElement(tag);el.className=css;el.textContent=s;return el};
const byGroup=new Map();
for(const s of shots){
 const words=[s.label,s.title,s.route,s.category].join(' ');
 byGroup.set(s.group,norm((byGroup.get(s.group)||'')+' '+words));
}
for(const c of new Set(shots.map(s=>s.category))) $('category').add(new Option(c,c));
const match=(s,l,d)=>shots.find(t=>t.group==s.group && t.lang==l && t.device==d);
const title=s=>s.label||s.title.replace(/ *\\| Chloride.ca$/i,'');
let visible=[],current,wasFocus;
function filter(){
 const q=norm($('query').value.trim()), cat=$('category').value,lang=$('lang').value,device=$('device').value;
 visible=shots.filter(s=>s.lang==lang && s.device==device && (!cat||cat==s.category) && byGroup.get(s.group).includes(q));
 $('status').textContent=visible.length+' results · '+(device=='desktop'?'1,440 × 1,000':'390 × 844')+' viewport · '+(visible.length?'Select a capture to inspect it.':'Try another term, section or viewport.');
 grid.replaceChildren();
 for(const s of visible){
   const a=document.createElement('a');a.className='shot';a.href='#'+s.id;
   const pic=text('','div','top '+s.device),img=new Image();img.alt='';img.loading='lazy';img.decoding='async';img.src=s.file;
   pic.append(img);
   const body=text('','div','copy'),line=text('','div','line');
   line.append(text(s.category),text(s.width+' × '+s.height));
   body.append(line,text(title(s),'strong'),text(s.route,'small'));a.append(pic,body);grid.append(a);
 }
}
function show(s){
 if(!viewer.open){wasFocus=document.activeElement;viewer.showModal();$('close').focus()}
 current=s;
 const other=match(s,s.lang,s.device=='desktop'?'mobile':'desktop'),alternate=match(s,s.lang=='en'?'fr':'en',s.device);
 $('label').textContent=title(s);
 $('info').textContent=s.lang.toUpperCase()+' · '+s.device+' · '+s.width+' × '+s.height+' · '+s.route;
 $('switch').textContent=s.device=='desktop'?'Mobile':'Desktop';
 $('switch').disabled=!other;$('switch').onclick=()=>go(other);
 $('language').textContent=s.lang=='en'?'Français':'English';
 $('language').disabled=!alternate;$('language').onclick=()=>go(alternate);
 $('original').href=s.file;
 image.src=s.file;image.alt=title(s)+' / '+s.device;stage.scrollTo(0,0);
 for(const key of ['prev','next']) $(key).disabled=visible.length<2;
}
function go(s){
 if(!s)return;
 history.replaceState(null,'','#'+s.id);
 show(s);
}
function adjust(d){
 const i=visible.findIndex(t=>t.group===current.group);
 for(let j=1;j<=visible.length;j++){
   const s=visible[(i+j*d+visible.length)%visible.length], m=match(s,current.lang,current.device);
   if(m)return go(m);
 }
}
function closeViewer(){
 if(viewer.open)viewer.close();
 if(location.hash)history.replaceState(null,'',location.href.split('#')[0]);
 image.className='';$('size').textContent='Actual size';wasFocus?.focus?.({preventScroll:true});
}
function hash(){
 const s=shots.find(t=>t.id===location.hash.slice(1));
 if(s){
   if(!visible.some(t=>t.group===s.group)){
      $('query').value='';$('category').value='';$('lang').value=s.lang;$('device').value=s.device;filter();
   }
   show(s);
 }else if(viewer.open)closeViewer();
}
$('size').onclick=()=>{$('size').textContent=image.classList.toggle('actual')?'Fit width':'Actual size'};
$('prev').onclick=()=>adjust(-1);$('next').onclick=()=>adjust(1);$('close').onclick=closeViewer;
viewer.addEventListener('cancel',e=>{e.preventDefault();closeViewer()});
viewer.addEventListener('keydown',e=>{
 if(!image.classList.contains('actual')&&['ArrowLeft','ArrowRight'].includes(e.key)){
   e.preventDefault();adjust(e.key=='ArrowLeft'?-1:1);
 }
});
for(const control of ui)control.addEventListener('input',filter);
window.addEventListener('hashchange',hash);
filter();hash();
</script>
</body>
</html>
"""


def build(out):
    data=json.loads((out/'measurements.json').read_text())
    fields=['id','category','state','label','title','lang','device','source','status','file','width','height','sha256','dom','domSha256','capturedAt','browser']
    with (out/'index.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fields,extrasaction='ignore',lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)
    keys=('id','group','lang','device','route','title','label','category','width','height','file')
    compact=[{k:r[k] for k in keys} for r in data]
    encoded=json.dumps(compact,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    (out/'index.html').write_text(HTML.replace('__TOTAL__',str(len(data))).replace('__DATA__',encoded))


if __name__=='__main__':
    build(Path(sys.argv[1]))
