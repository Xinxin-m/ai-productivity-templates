document.documentElement.classList.add('js');
/* page settings written by build_paper_diff.py: storage key, source format, column labels */
var PD={key:'pd',fmt:'md',old:'Base',new:'Proposed'};try{PD=JSON.parse(document.getElementById('page-data').textContent)}catch(e){}
/* KaTeX (loaded deferred from cdnjs): renders every \(..\) and \[..\] in el; without KaTeX the raw LaTeX stays visible */
var KMAC={'\\ensuremath':'#1'};
window.pdMath=function(el){if(!el||!window.renderMathInElement)return;
  try{window.renderMathInElement(el,{delimiters:[{left:'\\[',right:'\\]',display:true},{left:'\\(',right:'\\)',display:false}],
    ignoredClasses:['cm-t'],macros:KMAC,throwOnError:false,strict:'ignore'})}catch(e){}};
(function(){var b=document.getElementById('theme');if(!b)return;b.addEventListener('click',function(){
var r=document.documentElement,d=r.getAttribute('data-theme');
var dark=d?d==='dark':window.matchMedia('(prefers-color-scheme: dark)').matches;
r.setAttribute('data-theme',dark?'light':'dark');try{localStorage.setItem('pd-theme',r.getAttribute('data-theme'))}catch(e){}});
try{var s=localStorage.getItem('pd-theme');if(s)document.documentElement.setAttribute('data-theme',s)}catch(e){}})();
(function(){
var KEY='pd-rejected:'+PD.key,rej={},meta=[];
try{meta=JSON.parse(document.getElementById('hunk-data').textContent)}catch(e){meta=[]}
try{rej=JSON.parse(localStorage.getItem(KEY)||'{}')||{}}catch(e){rej={}}
function save(){try{localStorage.setItem(KEY,JSON.stringify(rej))}catch(e){}}
function nodes(id){return document.querySelectorAll('[data-h="'+id+'"]')}
function apply(id){var on=!!rej[id];nodes(id).forEach(function(el){el.classList.toggle('rej',on);
  if(on&&el.classList.contains('blk')){var o=el.querySelector('.blk-orig'),src=el.querySelector('.blk-src');
    if(o&&src&&!o.hasChildNodes()){o.innerHTML=src.innerHTML}}})}
function count(){}
document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('.hk-x,.hk-undo');if(!b)return;
  var h=b.closest('[data-h]');if(!h)return;var id=h.getAttribute('data-h');var reject=b.classList.contains('hk-x');
  if(reject)rej[id]=true;else delete rej[id];save();apply(id);count();tell([id],reject);
  var t=h.querySelector(reject?'.hk-undo':'.hk-x');if(t)t.focus()});
/* the edits doc (EDIT_JS) keeps every rejection on disk as doc.rejected */
function tell(ids,on){try{document.dispatchEvent(new CustomEvent('pd-rej',{detail:{ids:ids,on:on}}))}catch(e){}}
var rs=document.getElementById('reset');if(rs)rs.addEventListener('click',function(){
  if(!Object.keys(rej).length)return;if(!window.confirm('Restore every rejected change?'))return;
  var ids=Object.keys(rej);rej={};save();ids.forEach(apply);count();tell(ids,false)});
meta.forEach(function(h){if(rej[h.id])apply(h.id)});count();
window.__pd={rej:function(){return rej},meta:meta,set:function(id,on){if(on)rej[id]=true;else delete rej[id];save();apply(id)}};
})();
/* instant legends: a control's data-tip attribute is its legend, shown with no delay (aria-label stays for screen readers) */
(function(){var tip=document.createElement('div');tip.id='tip';tip.setAttribute('role','tooltip');tip.hidden=true;document.body.appendChild(tip);var cur=null;
function host(t){return t&&t.closest?t.closest('[data-tip]'):null}
function show(el){var tx=el.getAttribute('data-tip');
  if(!tx){hide();return}cur=el;tip.textContent=tx;tip.hidden=false;var r=el.getBoundingClientRect(),w=tip.offsetWidth,h=tip.offsetHeight;
  var x=Math.max(6,Math.min(innerWidth-w-6,r.left+r.width/2-w/2)),y=r.top-h-6;if(y<4)y=r.bottom+6;tip.style.left=x+'px';tip.style.top=y+'px'}
function hide(){cur=null;tip.hidden=true}
document.addEventListener('mouseover',function(e){var el=host(e.target);if(el&&el!==cur)show(el);else if(!el&&cur)hide()});
document.addEventListener('focusin',function(e){var el=host(e.target);if(el)show(el)});
document.addEventListener('focusout',hide);document.addEventListener('mousedown',hide);document.addEventListener('scroll',hide,true)})();
(function(){var B=document.body,K='pd-ctx:'+PD.key,b=document.getElementById('ctx'),short=false;try{short=localStorage.getItem(K)==='1'}catch(e){}
function apply(){B.classList.toggle('ctx-short',short);if(!b)return;b.setAttribute('aria-pressed',short?'true':'false');
  b.setAttribute('data-tip',short?'Unchanged context is collapsed; click to show full paragraphs':'Showing full paragraphs; click to collapse unchanged context');b.setAttribute('aria-label',b.getAttribute('data-tip'))}
if(b)b.addEventListener('click',function(){short=!short;try{localStorage.setItem(K,short?'1':'0')}catch(e){}apply()});apply()})();
(function(){var PAGES=['text','tables','figs','prio','resolved'],SCR={},CUR=null,PREV=null;
var menus=[].slice.call(document.querySelectorAll('details.menu'));if(!menus.length)return;
function hdr(){var t=document.querySelector('header.top');var h=t?t.offsetHeight:0;
  document.documentElement.style.setProperty('--hdr',h+'px');return h}
function pageOf(el){var p=el&&el.closest?el.closest('.panel-tab'):null;return p&&PAGES.indexOf(p.id)>=0?p.id:null}
var LOCK=0,PK='pd-pos:'+(window.PD?PD.key:'');try{SCR=JSON.parse(localStorage.getItem(PK)||'{}')||{}}catch(e){SCR={}}
function savePos(){try{localStorage.setItem(PK,JSON.stringify(SCR))}catch(e){}}
function snap(){var P=document.getElementById(CUR),h=hdr(),r={y:window.pageYOffset};if(!P)return r;
  var els=P.querySelectorAll('.change[id],.topichead[id]');
  for(var i=0;i<els.length;i++){var b=els[i].getBoundingClientRect();if(b.height&&b.bottom>h+4){r.id=els[i].id;r.off=Math.round(b.top-h);break}}return r}
function restore(tab){var r=SCR[tab]||{y:0};function go(){var el=r.id&&document.getElementById(r.id),y=r.y||0;
    if(el&&el.getBoundingClientRect().height)y=Math.max(0,Math.round(el.getBoundingClientRect().top+window.pageYOffset-hdr()-r.off));window.scrollTo(0,y)}
  go();setTimeout(go,0);setTimeout(go,400)}
var scT=null;window.addEventListener('scroll',function(){if(Date.now()<LOCK||!CUR)return;clearTimeout(scT);scT=setTimeout(function(){if(Date.now()<LOCK)return;SCR[CUR]=snap();savePos()},250)});
window.addEventListener('pagehide',function(){if(CUR&&Date.now()>=LOCK){SCR[CUR]=snap();savePos()}});
function show(id){if(PAGES.indexOf(id)<0||!document.getElementById(id))id='text';
  if(CUR&&CUR!==id){SCR[CUR]=snap();LOCK=Date.now()+500;savePos()}CUR=id;
  [].forEach.call(document.querySelectorAll('.panel-tab'),function(p){p.classList.toggle('on',p.id===id)});
  menus.forEach(function(m){var on=m.getAttribute('data-page')===id;m.classList.toggle('cur',on);
    var s=m.querySelector('summary');if(s){if(on)s.setAttribute('aria-current','page');else s.removeAttribute('aria-current')}});
  try{localStorage.setItem('pd-tab',id)}catch(e){}return id}
function scrollToEl(el){var off=hdr()+8;var d=el.closest&&el.closest('.diff');
  if(d&&el!==d){var ch=d.querySelector('.colhead');if(ch&&ch.offsetHeight)off+=ch.offsetHeight}
  window.scrollTo(0,Math.max(0,el.getBoundingClientRect().top+window.pageYOffset-off))}
function jump(target,push){var el=target?document.getElementById(target):null;
  var dl=el&&el.closest&&el.closest('details.toplist');if(dl)dl.open=true;
  var isPage=PAGES.indexOf(target)>=0;var pg=isPage?target:pageOf(el);var shown=show(pg||'text');
  if(push){try{history.replaceState(null,'','#'+(el?target:shown))}catch(e){}}
  if(el&&!isPage){scrollToEl(el);requestAnimationFrame(function(){scrollToEl(el)})}
  else restore(shown)}
function closeAll(except){menus.forEach(function(m){if(m!==except&&m.open)m.open=false})}
var HOVER=!!(window.matchMedia&&window.matchMedia('(hover:hover)').matches);
menus.forEach(function(m){var tm=null;m.addEventListener('toggle',function(){if(m.open)closeAll(m)});
  m.querySelector('summary').addEventListener('click',function(e){var pg=m.getAttribute('data-page');
    if(HOVER||m.classList.contains('direct')||(CUR!==pg&&document.getElementById(pg))){e.preventDefault();clearTimeout(tm);closeAll(null);jump(pg,true)}});
  if(HOVER&&m.querySelector('.mlist')){
    m.addEventListener('mouseenter',function(){clearTimeout(tm);closeAll(m);m.open=true});
    m.addEventListener('mouseleave',function(){clearTimeout(tm);tm=setTimeout(function(){m.open=false},160)})}});
document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[data-jump]');
  if(a){e.preventDefault();closeAll(null);jump(a.getAttribute('data-jump'),true);return}
  menus.forEach(function(m){if(m.open&&!m.contains(e.target))m.open=false})});
document.addEventListener('keydown',function(e){if(e.key!=='Escape')return;var o=menus.filter(function(m){return m.open});
  if(!o.length)return;o.forEach(function(m){m.open=false});var s=o[0].querySelector('summary');if(s)s.focus()});
window.addEventListener('resize',hdr);
window.addEventListener('hashchange',function(){var x=location.hash.slice(1);if(x&&document.getElementById(x))jump(x,false)});
hdr();
var h=decodeURIComponent((location.hash||'').slice(1)),s=null;try{s=localStorage.getItem('pd-tab')}catch(e){}
if(h&&document.getElementById(h)){jump(h,false);if(PAGES.indexOf(h)<0)setTimeout(function(){jump(h,false)},60);
  else setTimeout(function(){window.scrollTo(0,0)},0)}
else{var el=s?document.getElementById(s):null,t0=show(PAGES.indexOf(s)>=0?s:(pageOf(el)||'text'));LOCK=Date.now()+800;restore(t0)}
var rsl=document.getElementById('rsl');if(rsl)rsl.addEventListener('click',function(){
  if(CUR==='resolved'){jump(PREV||'text',true)}else{PREV=CUR;jump('resolved',true)}});
window.__pdNav={jump:jump,show:show};
})();
(function(){
var EK='pd-edits:'+PD.key,PAGE=decodeURIComponent(location.pathname.split('/').pop()||'')||PD.page;
if(!/\.html?$/.test(PAGE))PAGE=PD.page;var FILE=PAGE.replace(/\.html?$/,'')+'.edits.json';
var units=[];try{units=JSON.parse(document.getElementById('edit-data').textContent)}catch(e){units=[]}
var FX={};try{FX=JSON.parse(document.getElementById('fx-data').textContent)||{}}catch(e){FX={}}
var IC=/*ICONS*/;
var U={},R={},L={},BAR={},snapR={},snapL={},swapped={},openId=null,openSide=null;
units.forEach(function(u){U[u.id]=u});
[].forEach.call(document.querySelectorAll('.eu-r[data-e]'),function(el){var id=el.getAttribute('data-e');
  if(!U[id]||R[id])return;R[id]=el;snapR[id]=el.innerHTML});
[].forEach.call(document.querySelectorAll('.eu-l[data-e]'),function(el){var id=el.getAttribute('data-e');
  if(!U[id]||L[id])return;L[id]=el;snapL[id]=el.innerHTML});
/* the edits document (v2): units {id: {text, discarded?, deleted?, ...}}, comments {key: [{id,text,created,updated}]},
   archived [{id, entry, reason}] (older entries whose intent the current proposal already meets; kept, never dropped) */
var doc={v:2,page:PAGE,updated:null,units:{},comments:{},archived:[],done:{},applied:{},rejected:{}};
var AFILE=PAGE.replace(/\.html?$/,'')+'.agent.json',SUGG={};
function isDone(k){return !!(doc.done&&doc.done[k])}
function has(o,k){return Object.prototype.hasOwnProperty.call(o,k)}
function nowIso(){return new Date().toISOString()}
function hms(iso){var d=iso?new Date(iso):new Date();return d.toLocaleTimeString([],{hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false})}
function hm(iso){var d=iso?new Date(iso):new Date();return d.toLocaleTimeString([],{hour:'2-digit',minute:'2-digit',hour12:false})}
function stamp(iso){var d=new Date(iso);return d.toLocaleDateString([],{month:'short',day:'numeric'})+', '+hm(iso)}
function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;')}
function math(el){try{if(el&&window.pdMath)window.pdMath(el)}catch(e){}}
function setHTML(el,h){el.innerHTML=h;math(el)}
/* Display of source markup (raw only in the editor): \footnote{X} in the user's text becomes a superscript marker with the
   note in a small line below the paragraph; emphasis, citations, references, links and LaTeX quotes and dashes render
   lightly. Formulas are left to KaTeX. Every rule matches inside one token of TOKRE, so a diff never splits it. */
var FNRE=/\\footnote\{((?:[^{}]|\{[^{}]*\})*)\}/g;
var MD=PD.fmt==='md';
var PRETTY=[[/\\(?:emph|textit)\{([^{}]*)\}/g,'<i>$1</i>'],[/\\textbf\{([^{}]*)\}/g,'<b>$1</b>'],[/\\texttt\{([^{}]*)\}/g,'<code>$1</code>'],
  [/\\(?:cite[pt]?|citeauthor|citeyear|parencite|textcite)\*?(?:\[[^\]]*\])*\{([^{}]*)\}/g,'<span class="ref">[$1]</span>'],
  [/\\(?:ref|eqref|[cC]ref|autoref|pageref)\{([^{}]*)\}/g,'<span class="ref">$1</span>'],[/\\url\{([^{}]*)\}/g,'$1'],[/\\label\{[^{}]*\}/g,''],
  [/\[\^(\w+)\]/g,'<sup class="fn">$1</sup>']].concat(MD?[[/\*\*([^*\n]+?)\*\*/g,'<b>$1</b>'],
  [/\[([^\]\n]+)\]\(([^)\s]+)\)/g,'<span class="lnk" data-tip="$2">$1</span>']]:
  [[/\\%/g,'%'],[/\\&amp;/g,'&amp;'],[/\\\$/g,'$'],[/\\([#_])/g,'$1'],[/~/g,'\u00a0'],[/``/g,'\u201c'],[/''/g,'\u201d'],[/---/g,'\u2014'],[/--/g,'\u2013']]);
var SKIP=MD?/(\\\([\s\S]*?\\\)|\\\[[\s\S]*?\\\]|`[^`\n]+`)/:/(\\\([\s\S]*?\\\)|\\\[[\s\S]*?\\\])/;
function pretty(h){return h.split(SKIP).map(function(x,i){if(i%2)return x[0]==='`'?'<code>'+x.slice(1,-1)+'</code>':x;
  PRETTY.forEach(function(r){x=x.replace(r[0],r[1])});return x}).join('')}
function fnx(h,notes,raw){var list=[];if(!raw)h=pretty(h);h=h.replace(FNRE,function(m,x){list.push(x);
    return '<sup class="fnx" data-tip="Footnote: '+x.replace(/<[^>]*>/g,'').replace(/"/g,'&quot;')+'">'+(notes?list.length:'fn')+'</sup>'});
  if(notes&&list.length)h+='<span class="fnx-notes">'+list.map(function(x,i){return '<span class="fnx-n"><sup>'+(i+1)+'</sup>'+x+'</span>'}).join('')+'</span>';
  return h}
function ibtn(cls,ic,label){return '<button type="button" class="eu-btn '+cls+'" aria-label="'+esc(label)+'" data-tip="'+esc(label)+'">'+(IC[ic]||'')+'</button>'}
function rejMap(){try{return window.__pd&&window.__pd.rej?window.__pd.rej():{}}catch(e){return {}}}
function baseline(u){var rej=rejMap(),t=u['new'];
  u.hunks.slice().sort(function(x,y){return y.s-x.s}).forEach(function(h){if(rej[h.id])t=t.slice(0,h.s)+h.old+t.slice(h.e)});return t}
function edited(id){return has(doc.units,id)}
function isDisc(id){var e=doc.units[id];return !!(e&&e.discarded)}
function isDel(id){var e=doc.units[id];return !!(e&&!e.discarded&&e.text==='')}
function current(id){return edited(id)?doc.units[id].text:baseline(U[id])}
/* ---- word diff: tokens as the Python TOK regex (a formula \(..\) or \[..\] is one token); Myers O(ND) on tokens ---- */
/* atoms that must never be split: formulas, \cmd[opt]{arg} (footnotes, citations, emphasis), [^n] footnote marks; in
   Markdown also **bold**, `code` and [links](url). Same tokens as TOK in build_paper_diff.py. */
var TOKRE=new RegExp('\\\\\\([\\s\\S]*?\\\\\\)|\\\\\\[[\\s\\S]*?\\\\\\]|\\\\[A-Za-z]+\\*?(?:\\[[^\\]]*\\])*\\{(?:[^{}]|\\{[^{}]*\\})*\\}|\\[\\^\\w+\\]|'
  +(MD?'\\*\\*[^*\\n]+?\\*\\*|`[^`\\n]+`|\\[[^\\]\\n]+\\]\\([^)\\s]+\\)|':'')+'\\s+|[A-Za-z]+|[\u2212+\\-]?(?:\\\\?\\$)?\\d[\\d,.]*%?|[\\s\\S]','gu');
function tok(s){return s.match(TOKRE)||[]}
function myers(a,b){var n=a.length,m=b.length,i,out=[];
  if(!n){for(i=0;i<m;i++)out.push(['+',b[i]]);return out}
  if(!m){for(i=0;i<n;i++)out.push(['-',a[i]]);return out}
  var max=n+m,off=max+1,v=new Int32Array(2*max+3),trace=[],x,y,d,k,done=false;
  for(d=0;d<=max&&!done;d++){trace.push(v.slice());
    for(k=-d;k<=d;k+=2){x=(k===-d||(k!==d&&v[off+k-1]<v[off+k+1]))?v[off+k+1]:v[off+k-1]+1;y=x-k;
      while(x<n&&y<m&&a[x]===b[y]){x++;y++}v[off+k]=x;if(x>=n&&y>=m){done=true;break}}}
  d--;x=n;y=m;
  for(;d>0;d--){var vv=trace[d];k=x-y;var down=(k===-d||(k!==d&&vv[off+k-1]<vv[off+k+1]));var pk=down?k+1:k-1;
    var px=vv[off+pk],py=px-pk;
    while(x>px+(down?0:1)&&y>py+(down?1:0)){out.push(['=',a[x-1]]);x--;y--}
    if(down){out.push(['+',b[y-1]]);y--}else{out.push(['-',a[x-1]]);x--}}
  while(x>0&&y>0){out.push(['=',a[x-1]]);x--;y--}
  return out.reverse()}
function diff(sa,sb){var a=tok(sa),b=tok(sb),p=0,q=0,ops=[],i;
  while(p<a.length&&p<b.length&&a[p]===b[p])p++;
  while(q<a.length-p&&q<b.length-p&&a[a.length-1-q]===b[b.length-1-q])q++;
  for(i=0;i<p;i++)ops.push(['=',a[i]]);
  ops=ops.concat(myers(a.slice(p,a.length-q),b.slice(p,b.length-q)));
  for(i=a.length-q;i<a.length;i++)ops.push(['=',a[i]]);
  var runs=[];ops.forEach(function(o){var r=runs[runs.length-1];if(r&&r[0]===o[0])r[1]+=o[1];else runs.push([o[0],o[1]])});
  /* a whitespace-only unchanged run between two changes joins them, so phrases read whole (as word_diff in Python) */
  for(i=1;i<runs.length-1;i++)if(runs[i][0]==='='&&!runs[i][1].trim()&&runs[i-1][0]!=='='&&runs[i+1][0]!=='=')runs[i][0]='x';
  return runs}
var KEEP=10,MAXW=25;
function trimEq(t,before,after){var ws=[],p=0,w=null;  /* words: runs of non-space tokens, so an atom is never cut */
  tok(t).forEach(function(x){if(/^\s+$/.test(x))w=null;else if(w)w[1]=p+x.length;else{w=[p,p+x.length];ws.push(w)}p+=x.length});
  if(ws.length<=MAXW||!(before||after))return esc(t);
  var a=ws[KEEP-1][1],b=ws[ws.length-KEEP][0];function cx(e,m){return '<span class="ctxe">'+e+'</span><span class="ctxm">'+esc(m)+'</span>'}
  if(before&&after)return esc(t.slice(0,a))+cx(' … ',t.slice(a,b))+esc(t.slice(b));
  if(after)return cx('… ',t.slice(0,b))+esc(t.slice(b));
  return esc(t.slice(0,a))+cx(' …',t.slice(a))}
function renderRuns(runs,side){var ch=runs.map(function(r){return r[0]!=='='});var first=ch.indexOf(true),last=ch.lastIndexOf(true);
  return runs.map(function(r,i){var t=r[1];
    if(r[0]==='=')return first<0?esc(t):trimEq(t,i>first,i<last);
    if(r[0]==='x')return side==='both'?esc(t):side==='l'?'<del>'+esc(t)+'</del>':'<ins>'+esc(t)+'</ins>';
    if(r[0]==='-')return side==='r'?'':'<del>'+esc(t)+'</del>';
    return side==='l'?'':'<ins>'+esc(t)+'</ins>'}).join('')}
/* ---- per-unit buttons (icons; hover only, always visible on touch) ---- */
document.addEventListener('mouseout',function(e){var h=e.target.closest&&e.target.closest('.eu-host');if(!h||h.contains(e.relatedTarget))return;
  [].forEach.call(h.querySelectorAll(':scope>.eu-bar'),function(b){b.classList.add('linger');clearTimeout(b._lt);b._lt=setTimeout(function(){b.classList.remove('linger')},900)})});
function mkBar(id){var host=R[id].parentNode;host.classList.add('eu-host');var b=document.createElement('span');b.className='eu-bar';
  b.setAttribute('data-e',id);
  b.innerHTML=ibtn('eu-keep','x','Discard all changes in this block (keep the '+PD.old+' text)')+ibtn('eu-cm','comment','Add a comment')
    +ibtn('eu-rev','undo','Restore the proposed text (the latest version from the agent)');
  host.insertBefore(b,host.firstChild);BAR[id]=b}
function syncBar(id){var b=BAR[id];if(!b)return;var ed=edited(id),op=openId===id,disc=isDisc(id),u=U[id];
  var k=b.querySelector('.eu-keep');if(k)k.hidden=disc||!u.old;var rv=b.querySelector('.eu-rev');if(rv)rv.hidden=!ed;b.classList.toggle('on',op);
  R[id].classList.toggle('edited',ed);R[id].classList.toggle('disc',disc);if(L[id])L[id].classList.toggle('disc',disc)}
/* ---- the rendered text of a unit. The user's text stays source (doc.units[id].text). On screen it is drawn from segments:
   plain words, numbers and spaces as they are, everything else (formulas, \cmd{..}, escapes, quotes, dashes, line breaks)
   as one locked segment. Green: the proposal's (or an applied agent patch's) insertions; pink: the user's; pink struck: words
   of the proposal the user deleted. ---- */
var SEGRE=MD?/\\\([\s\S]*?\\\)|\\\[[\s\S]*?\\\]|\\[A-Za-z]+\*?(?:\[[^\]]*\])*\{(?:[^{}]|\{[^{}]*\})*\}|\[\^\w+\]|\*\*[^*\n]+?\*\*|`[^`\n]+`|\[[^\]\n]+\]\([^)\s]+\)|[ \t]*\n\s*|[ \t]+|[A-Za-z]+|\d[\d,.]*%?|[\s\S]/gu
  :/\\\([\s\S]*?\\\)|\\\[[\s\S]*?\\\]|\\[A-Za-z]+\*?(?:\[[^\]]*\])*\{(?:[^{}]|\{[^{}]*\})*\}|\[\^\w+\]|\\[A-Za-z]+\*?|\\[^A-Za-z]|\$[^$\n]+\$|~|``|''|---|--|[ \t]*\n\s*|[ \t]+|[A-Za-z]+|\d[\d,.]*|[\s\S]/gu;
var SPECIAL=MD?/\n/:/[\\$%&#^_{}~\n]/;
function segs(s){var out=[],m;SEGRE.lastIndex=0;while((m=SEGRE.exec(s)))out.push({t:m[0],s:m.index});return out}
function isPlain(t){return /^(?:[ \t]+|[A-Za-z]+|\d[\d,.]*)$/.test(t)||(Array.from(t).length===1&&!SPECIAL.test(t))}
/* text the user types, as source */
function typed(d){return MD?d:d.replace(/[\\%$&#_{}~^]/g,function(c){
  return {'\\':'\\textbackslash{}','~':'\\textasciitilde{}','^':'\\textasciicircum{}'}[c]||'\\'+c})}
var KX={};
function kx(t){if(has(KX,t))return KX[t];var d=t[1]==='[',body=t.slice(2,-2),h=null;
  if(window.katex){try{h=window.katex.renderToString(body,{displayMode:d,macros:KMAC,throwOnError:false,strict:'ignore'})}catch(e){h=null}}
  return h==null?'<span class="mx">'+esc(body)+'</span>':(KX[t]=h)}
var BARE={ldots:'…',dots:'…',textellipsis:'…',textendash:'–',textemdash:'—',S:'§',textbackslash:'\\',
  textasciitilde:'~',textasciicircum:'^',newline:' ',linebreak:' ',quad:' ',qquad:'  ',enspace:' ',thinspace:' '};
var ESCD={',':' ',' ':' ','\\':' ',';':' ',':':' ','!':'','@':'','/':'','-':''};
var PUNC={'~':' ','``':'“',"''":'”','---':'—','--':'–','{':'','}':''};
/* display HTML of one locked segment; never its source */
function show(t){var m;
  if(/^\\[(\[]/.test(t))return kx(t);
  if(t[0]==='$'&&t.length>1)return kx('\\('+t.slice(1,-1)+'\\)');
  if(/\n/.test(t))return ' ';
  if(has(PUNC,t))return PUNC[t];
  if((m=/^\\([A-Za-z]+)\*?$/.exec(t)))return esc(BARE[m[1]]||'');
  if(/^\\[^A-Za-z]$/.test(t))return esc(has(ESCD,t[1])?ESCD[t[1]]:t[1]);
  var h=fnx(esc(t),false);if(h!==esc(t))return h;
  if((m=/^\\[A-Za-z]+\*?(?:\[[^\]]*\])*\{([\s\S]*)\}$/.exec(t)))return segs(m[1]).map(function(x){return isPlain(x.t)?esc(x.t):show(x.t)}).join('');
  return esc(t)}
/* token-level diff ops ('=', '-', '+') of two token lists */
function tdiff(a,b){var n=a.length,m=b.length,p=0,q=0,i,out=[];
  while(p<n&&p<m&&a[p]===b[p])p++;
  while(q<n-p&&q<m-p&&a[n-1-q]===b[m-1-q])q++;
  for(i=0;i<p;i++)out.push('=');
  myers(a.slice(p,n-q),b.slice(p,m-q)).forEach(function(o){out.push(o[0])});
  for(i=0;i<q;i++)out.push('=');return out}
function tx(a){return a.map(function(x){return x.t})}
/* items of the user's text S against the reference (proposal or agent text) and the base: {c: ''|'pi'|'hi'|'hd', x: segment, at} */
function layers(old,ref,S){var R0=segs(ref),H=segs(S),green=[],i=0,r=0,h=0,items=[];
  if(old!==ref)tdiff(tx(segs(old)),tx(R0)).forEach(function(o){if(o==='=')i++;else if(o==='+')green[i++]=true});
  tdiff(tx(R0),tx(H)).forEach(function(o){
    if(o==='='){items.push({c:green[r]?'pi':'',x:H[h]});r++;h++}
    else if(o==='-'){items.push({c:'hd',x:R0[r],at:h<H.length?H[h].s:S.length});r++}
    else{items.push({c:'hi',x:H[h]});h++}});
  return items}
/* long unchanged stretches between changes shortened to KEEP words around each change (closed view only) */
function trimItems(items){var ch=items.map(function(x){return x.c!==''}),first=ch.indexOf(true),last=ch.lastIndexOf(true),out=[],i=0,j;
  if(first<0)return items;
  while(i<items.length){if(items[i].c!==''){out.push(items[i++]);continue}
    for(j=i;j<items.length&&items[j].c==='';j++);
    var run=items.slice(i,j),w=[],before=i>first,after=j<=last;
    run.forEach(function(x,k){if(/\S/.test(x.x.t))w.push(k)});
    if(w.length>MAXW&&(before||after)){var hs=before?w[KEEP-1]+1:0,te=after?w[w.length-KEEP]:run.length;
      out=out.concat(run.slice(0,hs),[{c:'gap',mid:run.slice(hs,te)}],run.slice(te))}
    else out=out.concat(run);
    i=j}
  return out}
function drawItems(items){var html='',i=0,j;
  function sp(s,t){return '<span data-s="'+s+'">'+esc(t)+'</span>'}
  while(i<items.length){var c=items[i].c;for(j=i;j<items.length&&items[j].c===c;j++);
    var part=items.slice(i,j),inner='',buf='',bs=0;
    if(c==='gap')inner='<span class="ctxe"> … </span><span class="ctxm">'+drawItems(part[0].mid)+'</span>';
    else if(c==='hd')inner=part.map(function(x){return isPlain(x.x.t)?esc(x.x.t):show(x.x.t)}).join('');
    else{part.forEach(function(x){var t=x.x.t;if(isPlain(t)){if(!buf)bs=x.x.s;buf+=t;return}
        if(buf){inner+=sp(bs,buf);buf=''}
        inner+='<span class="lk" contenteditable="false" data-s="'+x.x.s+'" data-end="'+(x.x.s+t.length)+'">'+show(t)+'</span>'});
      if(buf)inner+=sp(bs,buf)}
    html+=c==='hd'?'<del class="me" contenteditable="false" data-at="'+part[0].at+'">'+inner+'</del>':
      c==='hi'?'<ins class="me">'+inner+'</ins>':c==='pi'?'<ins>'+inner+'</ins>':inner;
    i=j}
  return html}
function plainHTML(src){return drawItems(layers(src,src,src))}
function refOf(id){var e=doc.units[id];return e&&e.agentText!=null?e.agentText:baseline(U[id])}
/* ---- render one unit (closed) ---- */
function syncRej(el){var rej=rejMap();[].forEach.call(el.querySelectorAll('[data-h]'),function(h){h.classList.toggle('rej',!!rej[h.getAttribute('data-h')])})}
function render(id){var u=U[id],r=R[id],l=L[id];if(!r)return;
  if(holds(id)){syncBar(id);return}
  r.classList.remove('open');if(l)l.classList.remove('open');
  if(!edited(id)){if(swapped[id]){setHTML(r,snapR[id]);syncRej(r);if(l){setHTML(l,snapL[id]);syncRej(l)}swapped[id]=false}
    syncBar(id);return}
  var e=doc.units[id];swapped[id]=true;
  if(e.discarded){if(l)l.innerHTML=plainHTML(u.old);r.innerHTML=plainHTML(u.old)+' <span class="eu-mark">original kept</span>'}
  else if(e.text===''){if(l)l.innerHTML=u.old?'<del>'+plainHTML(u.old)+'</del>':'';r.innerHTML='<span class="eu-none">Deleted by you</span>'}
  else{if(l){setHTML(l,snapL[id]);syncRej(l)}r.innerHTML=drawItems(trimItems(layers(u.old,refOf(id),e.text)))}
  syncBar(id);syncDone()}
/* ---- the editor: a click edits the rendered paragraph in place. Each keystroke changes the source S at the caret's
   source position, and the paragraph is drawn again with the caret put back. ---- */
var ED=null;
function edEnd(el){if(el.tagName==='DEL')return +el.getAttribute('data-at');if(el.classList.contains('lk'))return +el.getAttribute('data-end');
  return +el.getAttribute('data-s')+(el.firstChild?el.firstChild.length:0)}
function sAt(node,off){var box=ED.host,el=node.nodeType===3?node.parentNode:node;
  if(el!==box&&box.contains(el)){var lk=el.closest('.lk,del.me');
    if(lk&&box.contains(lk))return lk.tagName==='DEL'?+lk.getAttribute('data-at'):+lk.getAttribute(off>0?'data-end':'data-s');
    if(el.hasAttribute('data-s'))return +el.getAttribute('data-s')+(node.nodeType===3?Math.min(off,node.length):off>0?el.textContent.length:0)}
  var pt=document.createRange(),p=0;try{pt.setStart(node,off)}catch(e){return ED.S.length}
  [].some.call(box.querySelectorAll('[data-s],del.me'),function(x){if(pt.comparePoint(x,0)>0)return true;p=edEnd(x);return false});
  return p}
function place(p,bias){var box=ED.host,c=[];
  [].forEach.call(box.querySelectorAll('[data-s],del.me'),function(el){
    if(el.tagName==='DEL'){if(+el.getAttribute('data-at')===p){c.push([el,'b']);c.push([el,'a'])}return}
    var s=+el.getAttribute('data-s');
    if(el.classList.contains('lk')){if(s===p)c.push([el,'b']);if(+el.getAttribute('data-end')===p)c.push([el,'a']);return}
    var tn=el.firstChild,n=tn?tn.length:0;if(tn&&p>=s&&p<=s+n)c.push([tn,p-s])});
  var rg=document.createRange(),k=null;
  if(bias==='back')k=c[0];else if(bias==='fwd')k=c[c.length-1];else k=c.filter(function(x){return typeof x[1]==='number'})[0]||c[c.length-1];
  if(!k){rg.selectNodeContents(box);rg.collapse(p===0)}
  else if(k[1]==='b')rg.setStartBefore(k[0]);else if(k[1]==='a')rg.setStartAfter(k[0]);else rg.setStart(k[0],k[1]);
  rg.collapse(true);var sel=window.getSelection();sel.removeAllRanges();sel.addRange(rg)}
function drawEd(p,bias){ED.host.innerHTML=drawItems(layers(ED.old,ED.ref,ED.S));if(p!=null)place(p,bias)}
function commitEd(){var E=ED;if(E.S===E.init){if(E.prior)doc.units[E.id]=E.prior;else delete doc.units[E.id];touch();syncBar(E.id)}
  else setEdit(E.id,E.S)}
function caretAfter(a,b){var p=0,s=0;while(p<a.length&&p<b.length&&a[p]===b[p])p++;
  while(s<a.length-p&&s<b.length-p&&a[a.length-1-s]===b[b.length-1-s])s++;return b.length-s}
function edSet(S,caret,bias,kind){var E=ED,now=Date.now();
  if(!(kind==='type'&&E.lk==='type'&&now-E.lt<1200))E.undo.push(E.S);E.redo=[];E.lk=kind;E.lt=now;
  E.S=S;commitEd();drawEd(caret,bias)}
function edEdit(a,b,ins,bias,kind){var S=ED.S;edSet(S.slice(0,a)+ins+S.slice(b),a+ins.length,bias,kind)}
function edHist(back){var E=ED,from=back?E.undo:E.redo,to=back?E.redo:E.undo;if(!from.length)return;
  var prev=E.S;to.push(prev);E.S=from.pop();E.lk='';commitEd();drawEd(caretAfter(prev,E.S),'type')}
/* the next character, or the whole locked segment, before or after source position p */
function near(S,p,back){var T=segs(S),i,x,e,q;
  for(i=0;i<T.length;i++){x=T[i];e=x.s+x.t.length;
    if(back?!(x.s<p&&p<=e):!(x.s<=p&&p<e))continue;
    if(!isPlain(x.t))return [x.s,e];
    if(back){q=p-1;if(q>x.s&&/[\uDC00-\uDFFF]/.test(S[q]))q--;return [q,p]}
    q=p+1;if(q<e&&/[\uDC00-\uDFFF]/.test(S[q]))q++;return [p,q]}
  return [p,p]}
/* the user's text read back from the page, for input the editor did not handle itself (IME composition) */
function fromDom(){var E=ED,sel=window.getSelection(),fn=sel.focusNode,fo=sel.focusOffset,out='',caret=null;
  (function walk(n){var kids=n.childNodes;
    for(var i=0;i<kids.length;i++){if(n===fn&&i===fo&&caret==null)caret=out.length;var c=kids[i];
      if(c.nodeType===3){var t=c.data.replace(/​/g,'');if(c===fn&&caret==null)caret=out.length+typed(t.slice(0,fo)).length;out+=typed(t)}
      else if(c.nodeType===1){if(c.tagName==='DEL'&&c.classList.contains('me'))continue;
        if(c.classList.contains('lk')){out+=E.S.slice(+c.getAttribute('data-s'),+c.getAttribute('data-end'));continue}
        walk(c)}}
    if(n===fn&&fo>=kids.length&&caret==null)caret=out.length})(E.host);
  return {S:out,caret:caret==null?out.length:caret}}
function edResync(){var r=fromDom();if(r.S!==ED.S)edSet(r.S,r.caret,'type','type');else drawEd(r.caret,'type')}
function edBefore(e){var t=e.inputType||'';
  if(/Composition/.test(t))return;
  e.preventDefault();var sel=window.getSelection();if(!sel.rangeCount)return;
  if(t==='historyUndo'||t==='historyRedo'){edHist(t==='historyUndo');return}
  var rg=sel.getRangeAt(0),a=sAt(rg.startContainer,rg.startOffset),b=sAt(rg.endContainer,rg.endOffset),x,tr=e.getTargetRanges?e.getTargetRanges()[0]:null;
  if(b<a){x=a;a=b;b=x}
  if(t.indexOf('insert')===0){if(t==='insertParagraph'||t==='insertLineBreak')return;
    if(t==='insertReplacementText'&&tr){a=sAt(tr.startContainer,tr.startOffset);b=sAt(tr.endContainer,tr.endOffset)}
    var d=e.data!=null?e.data:(e.dataTransfer?e.dataTransfer.getData('text/plain'):'');d=(d||'').replace(/\s*\n\s*/g,' ');
    if(d||a!==b)edEdit(a,b,typed(d),'type',t==='insertText'?'type':'paste');return}
  if(t.indexOf('delete')!==0)return;
  var back=!/Forward/.test(t);
  if(a===b&&tr&&!/^deleteContent(Backward|Forward)$/.test(t)){a=sAt(tr.startContainer,tr.startOffset);b=sAt(tr.endContainer,tr.endOffset);if(b<a){x=a;a=b;b=x}}
  if(a===b){x=near(ED.S,a,back);a=x[0];b=x[1]}
  if(a!==b)edEdit(a,b,'',back?'back':'fwd','del')}
function edCopy(e,cut){var sel=window.getSelection();if(!sel.rangeCount||sel.isCollapsed)return;e.preventDefault();var rg=sel.getRangeAt(0);
  var f=rg.cloneContents();[].forEach.call(f.querySelectorAll('del.me,.katex-mathml'),function(n){n.remove()});
  try{e.clipboardData.setData('text/plain',f.textContent.replace(/ /g,' '))}catch(err){}
  if(cut){var a=sAt(rg.startContainer,rg.startOffset),b=sAt(rg.endContainer,rg.endOffset);if(a!==b)edEdit(Math.min(a,b),Math.max(a,b),'','back','del')}}
document.addEventListener('beforeinput',function(e){if(ED&&ED.host.contains(e.target))edBefore(e)},true);
document.addEventListener('compositionstart',function(e){if(ED&&ED.host.contains(e.target))ED.comp=true},true);
document.addEventListener('compositionend',function(e){if(ED&&ED.host.contains(e.target)){ED.comp=false;edResync()}},true);
document.addEventListener('input',function(e){if(ED&&ED.host.contains(e.target)&&!ED.comp)edResync()},true);
document.addEventListener('copy',function(e){if(ED&&ED.host.contains(e.target))edCopy(e,false)},true);
document.addEventListener('cut',function(e){if(ED&&ED.host.contains(e.target))edCopy(e,true)},true);
document.addEventListener('drop',function(e){if(ED&&ED.host.contains(e.target))e.preventDefault()},true);
document.addEventListener('keydown',function(e){if(!ED||!ED.host.contains(e.target)||!(e.metaKey||e.ctrlKey))return;var k=e.key.toLowerCase();
  if(k==='z'||k==='y'){e.preventDefault();edHist(k==='z'&&!e.shiftKey)}},true);
/* where the click landed: a little text on each side, found again in the drawn paragraph */
function caretFrom(e){var n=null,o=0;
  if(document.caretRangeFromPoint){var rg=document.caretRangeFromPoint(e.clientX,e.clientY);if(rg){n=rg.startContainer;o=rg.startOffset}}
  else if(document.caretPositionFromPoint){var cp=document.caretPositionFromPoint(e.clientX,e.clientY);if(cp){n=cp.offsetNode;o=cp.offset}}
  if(!n||n.nodeType!==3||(n.parentNode&&n.parentNode.closest&&n.parentNode.closest('.katex')))return null;
  var t=n.textContent;return {before:t.slice(Math.max(0,o-30),o),after:t.slice(o,o+30)}}
function placeAt(c){var spans=[].slice.call(ED.host.querySelectorAll('[data-s]:not(.lk)')),all='',at=[],k,i;
  spans.forEach(function(s){at.push(all.length);all+=s.textContent});
  function put(pos){for(var j=spans.length-1;j>=0;j--)if(at[j]<=pos){place(+spans[j].getAttribute('data-s')+pos-at[j],'type');return true}return false}
  if(c)for(k=Math.min(30,c.before.length);k>=3;k-=3){i=all.indexOf(c.before.slice(-k));if(i>=0&&put(i+k))return}
  if(c)for(k=Math.min(30,c.after.length);k>=3;k-=3){i=all.indexOf(c.after.slice(0,k));if(i>=0&&put(i))return}
  place(ED.S.length,'type')}
function openU(id,c,side){side=side==='l'&&L[id]?'l':'r';var u=U[id];if(u.kind==='equation')return;
  if(openId&&(openId!==id||openSide!==side))closeU(openId,false);
  var e=doc.units[id],host=side==='l'?L[id]:R[id];openId=id;openSide=side;
  var S=side==='r'?current(id):((e&&!e.discarded&&e.text!=='')?e.text:u.old);
  ED={id:id,side:side,host:host,old:u.old,ref:side==='r'?refOf(id):u.old,S:S,init:S,prior:e?JSON.parse(JSON.stringify(e)):null,undo:[],redo:[]};
  swapped[id]=true;host.classList.add('open');host.contentEditable='true';host.spellcheck=true;host.setAttribute('role','textbox');
  host.setAttribute('aria-multiline','true');host.setAttribute('aria-label',(side==='l'?PD.old:PD.new)+' text ('+(u.where||u.kind)+'), editable; Esc to close');
  drawEd(null);host.focus();placeAt(c);syncBar(id)}
function holds(id){if(openId!==id)return false;var a=document.activeElement;if(ED&&ED.host&&a&&ED.host.contains(a))return true;closeU(id,false);return false}
function closeU(id,refocus){if(openId!==id)return;var h=ED.host,pr=ED.prior;openId=null;openSide=null;ED=null;
  var now=doc.units[id],a=pr?JSON.stringify(pr):'',b=now?JSON.stringify(now):'';
  if(a!==b)pushHist({['units/'+id]:now?clone(now):null},{['units/'+id]:pr?clone(pr):null});
  ['contenteditable','role','aria-multiline','aria-label','spellcheck'].forEach(function(a){h.removeAttribute(a)});
  if(h===L[id]){setHTML(h,snapL[id]);syncRej(h);h.classList.remove('open')}
  render(id);
  if(refocus){var b=BAR[id]&&BAR[id].querySelector('.eu-edit');if(b)b.focus()}if(pendR)refresh();flush()}
/* ---- the edits document ---- */
function entry(u,extra){var o={file:u.file,line:u.line,where:u.where||'',kind:u.kind,old:u.old,proposed:u['new'],updated:nowIso()};
  for(var k in extra)if(extra[k]!==undefined)o[k]=extra[k];return o}
function setText(id,text,extra){var u=U[id],prev=doc.units[id];
  if(text===u['new']||(text!==''&&text===baseline(u))){if(!edited(id))return false;delete doc.units[id];return true}
  if(text===u.old&&u.old!=='')doc.units[id]=entry(u,{text:u.old,discarded:true});
  else doc.units[id]=entry(u,{text:text,deleted:text===''?true:undefined});
  if(prev&&prev.agentText!=null&&!extra)doc.units[id].agentText=prev.agentText;
  if(extra)for(var k in extra)doc.units[id][k]=extra[k];return true}
/* back to the agent's latest proposed text (the build's proposal when the agent never changed it) */
function restoreUnit(id){var u=U[id],e=doc.units[id],ag=e&&e.agentText!=null?e.agentText:null;
  if(ag!=null&&ag!==u['new'])setText(id,ag,{agentPatch:e.agentPatch,agentText:ag});else delete doc.units[id]}
function setEdit(id,text){if(setText(id,text)){touch();syncBar(id)}}
/* ---- saving (2026-12-02: a tab loaded hours earlier saved its whole copy and erased newer saves). base is the
   server's document as this tab last saw it; a save posts only the items changed since then, with the time of the last
   local change, and the server keeps the later change per item and answers with the merged document. take() makes that
   the new base and replays this tab's changes made meanwhile; a poll every 3 s picks up other tabs' saves. ---- */
var base={},lastT=null,pendR=false;
function touch(){doc.updated=lastT=nowIso();doc.page=PAGE;doc.v=2;writeLocal();counts();schedule()}
function writeLocal(){try{localStorage.setItem(EK,JSON.stringify({v:3,rev:base.rev||0,t:lastT,changes:changes(base,doc)}))}catch(e){}}
var COLS=['units','done','rejected','reviewed','applied'];
function clone(x){return JSON.parse(JSON.stringify(x))}
/* the document as {key: item}, the same keys as items() in serve_editable.py */
function items(d){var o={};COLS.forEach(function(f){var m=d[f]||{};for(var k in m)o[f+'/'+k]=m[k]});
  var cm=d.comments||{};Object.keys(cm).forEach(function(k){(cm[k]||[]).forEach(function(c){o['comments/'+c.id]={k:k,c:c}})});
  (d.archived||[]).forEach(function(a){o['archived/'+a.id+'|'+a.reason]=a});if(d.rejectedMerged)o['meta/rejectedMerged']=d.rejectedMerged;return o}
function changes(from,to){var a=items(from),b=items(to),ch={},k;
  for(k in b)if(!has(a,k)||JSON.stringify(a[k])!==JSON.stringify(b[k]))ch[k]=b[k];
  for(k in a)if(!has(b,k))ch[k]=null;return ch}
/* put_item in serve_editable.py */
function putItem(d,key,v){var i=key.indexOf('/'),kind=key.slice(0,i),id=key.slice(i+1);
  if(COLS.indexOf(kind)>=0){d[kind]=d[kind]||{};if(v===null)delete d[kind][id];else d[kind][id]=v;return}
  if(kind==='comments'){var cms=d.comments=d.comments||{};
    for(var k in cms){var L=cms[k],j=L.findIndex(function(c){return c.id===id});if(j<0)continue;
      if(v!==null&&v.k===k){L[j]=v.c;return}L.splice(j,1);if(!L.length)delete cms[k];break}
    if(v!==null)(cms[v.k]=cms[v.k]||[]).push(v.c);return}
  if(kind==='archived'){d.archived=(d.archived||[]).filter(function(a){return a.id+'|'+a.reason!==id});if(v!==null)d.archived.push(v);return}
  if(kind==='meta'){if(v===null)delete d[id];else d[id]=v}}
function withChanges(d,ch){d=clone(d);['units','comments','done','applied','rejected','reviewed'].forEach(function(f){d[f]=d[f]||{}});
  d.archived=d.archived||[];Object.keys(ch).forEach(function(k){putItem(d,k,ch[k])});return d}
function editingCm(){var a=document.activeElement;return !!(a&&a.classList&&(a.classList.contains('cm-t')||a.classList.contains('rp-t')))}
/* redraw from doc, but never under the user's caret: the open paragraph is skipped and a comment being typed waits for its blur */
function refresh(){if(editingCm()){pendR=true;return}pendR=false;syncRejected();renderAll()}
/* ---- undo / redo of the user's page actions (ticks, rejections, restores, deletions, comments, replies, flags, a closed paragraph edit).
   Each step keeps the items it changed, before and after; undoing applies the old items through touch(), the normal save path.
   While the caret is in a text or comment field the browser's own text undo runs instead. ---- */
var HIST={u:[],r:[]};
function syncHist(){[['undo',HIST.u],['redo',HIST.r]].forEach(function(p){var b=document.getElementById(p[0]);if(b)b.setAttribute('aria-disabled',p[1].length?'false':'true')})}
function pushHist(f,b){if(!Object.keys(f).length)return;HIST.u.push({f:f,b:b});if(HIST.u.length>200)HIST.u.shift();HIST.r=[];syncHist()}
function act(fn){var pre=clone(doc);fn();pushHist(changes(pre,doc),changes(doc,pre))}
function histGo(back){var from=back?HIST.u:HIST.r,to=back?HIST.r:HIST.u;if(!from.length)return;var h=from.pop();to.push(h);
  if(openId)closeU(openId,false);doc=withChanges(doc,back?h.b:h.f);touch();syncHist();refresh();flush()}
document.addEventListener('keydown',function(e){if(!(e.metaKey||e.ctrlKey)||e.altKey)return;var k=e.key.toLowerCase();if(k!=='z'&&k!=='y')return;
  var t=e.target;if(t&&(t.isContentEditable||/^(TEXTAREA|INPUT)$/.test(t.tagName)))return;e.preventDefault();histGo(k==='z'&&!e.shiftKey)});
document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('#undo,#redo');if(b&&b.getAttribute('aria-disabled')!=='true')histGo(b.id==='undo')});
function take(S,sent){if((S.rev||0)<(base.rev||0))return;var later=changes(sent,doc);base=S;doc=withChanges(S,later);
  if(Object.keys(later).length)schedule();writeLocal();refresh()}
var st=document.getElementById('save');
function status(kind,msg,iso){if(!st)return;st.className='st-'+kind;st.setAttribute('data-tip',msg);st.setAttribute('aria-label',msg);
  st.innerHTML=(IC[kind==='ok'?'saved':kind==='off'?'offline':'saving']||'')
    +(kind==='ok'?'<span>'+hm(iso)+'</span>':kind==='off'?'<span>not on disk</span>':'')}
function offline(){status('off','Not saved to disk (server offline); kept in this browser')}
var timer=null,dirty=false,busy=false,again=false;
function schedule(){dirty=true;status('busy','Saving…');clearTimeout(timer);timer=setTimeout(flush,600)}
function post(ch,keep){return fetch(FILE,{method:'POST',headers:{'Content-Type':'application/json'},keepalive:!!keep,cache:'no-store',
  body:JSON.stringify({page:PAGE,rev:base.rev||0,t:lastT||nowIso(),changes:ch})})}
function flush(){clearTimeout(timer);timer=null;if(!dirty)return;if(busy){again=true;return}
  if(location.protocol==='file:'){offline();return}
  var ch=changes(base,doc);dirty=false;if(!Object.keys(ch).length){status('ok','Saved to disk '+hms());return}
  busy=true;var sent=clone(doc);
  post(ch).then(function(r){return r.json().then(function(j){if(!r.ok||!j||!j.ok||!j.doc)throw new Error('save');
      take(j.doc,sent);status('ok','Saved to disk '+hms())})})
    .catch(function(){dirty=true;offline()})
    .then(function(){busy=false;if(again){again=false;flush()}})}
function flushNow(){if(!dirty||location.protocol==='file:')return;clearTimeout(timer);var ch=changes(base,doc);
  if(!Object.keys(ch).length)return;try{post(ch,true).catch(function(){})}catch(e){}}
var loaded=false;
setInterval(function(){if(!loaded||busy||location.protocol==='file:')return;if(dirty&&!timer){flush();return}
  fetch(FILE+'?rev='+(base.rev||0),{cache:'no-store'}).then(function(r){return r.status===200?r.json():null})
    .then(function(S){if(S&&!busy&&(S.rev||0)>(base.rev||0))take(S,base)}).catch(function(){})},3000);
document.addEventListener('visibilitychange',function(){if(document.visibilityState==='hidden')flushNow()});
/* presence: the units the user has open or is typing in, sent every 2 s so the agent's apply step skips them; the agent's file is polled
   every 3 s so its changes appear without a reload (a unit the user has open waits) */
var aSig=null,AWAIT=false,PFILE=PAGE.replace(/\.html?$/,'')+'.presence.json',lastP='';
function presKeys(){var ks=[],a0=document.activeElement;if(openId&&ED&&a0&&ED.host.contains(a0))ks.push(openId);if(TE)ks.push('h:'+TE.h);var a=document.activeElement;
  if(a&&a.classList&&(a.classList.contains('cm-t')||a.classList.contains('rp-t'))){var c=a.closest('.cm');if(c)ks.push(c.getAttribute('data-k'))}return ks}
setInterval(function(){if(!loaded||location.protocol==='file:')return;var ks=presKeys(),s=ks.join();if(!ks.length&&!lastP)return;lastP=s;
  fetch(PFILE,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({keys:ks}),cache:'no-store'}).catch(function(){})},2000);
setInterval(function(){if(!loaded||location.protocol==='file:')return;
  fetch(AFILE,{cache:'no-store'}).then(function(r){return r.ok?r.text():null}).then(function(tx){if(tx==null||aSig===null||(tx===aSig&&!AWAIT))return;aSig=tx;
    var A;try{A=JSON.parse(tx)}catch(e){return}
    if(dirty||busy){AWAIT=true;return}
    return fetch(FILE+'?rev='+(base.rev||0),{cache:'no-store'}).then(function(r){return r.status===200?r.json():null}).then(function(S){
      if(S&&(S.rev||0)>(base.rev||0))take(S,base);if(processAgent(A))touch();refresh()})}).catch(function(){})},3000);
window.addEventListener('pagehide',flushNow);window.addEventListener('beforeunload',flushNow);
/* ---- comments: per unit (key = unit id) and per table or figure block (key = 'h:' + block id), shown in a card
   below the whole change block, across both columns ---- */
var ANCH={},AREA={};
function contOf(el){return el.closest('.change,.tnotes,.gridblk,.tabsec')||el.parentNode}
var KLAB={prose:'Paragraph',footnote:'Footnote',heading:'Heading',equation:'Equation',list:'List',quote:'Quote',code:'Code',
  caption:'Caption',source:'Source',table:'Table',figure:'Figure'};
Object.keys(R).forEach(function(id){var u=U[id],fl=R[id].closest('.fnote');var fnl=fl&&fl.querySelector('.fnl');
  ANCH[id]={c:contOf(R[id]),file:u.file,kind:u.kind,where:u.where||'',old:u.old,
    label:fnl?fnl.textContent.trim():(KLAB[u.kind]||u.kind)}});
/* a paragraph with only a base side (no editable proposed side): it still gets a done mark and comments (small bar on the left) */
Object.keys(L).forEach(function(id){if(R[id])return;var u=U[id],fl=L[id].closest('.fnote');var fnl=fl&&fl.querySelector('.fnl');
  ANCH[id]={c:contOf(L[id]),file:u.file,kind:u.kind,where:u.where||'',old:u.old,label:fnl?fnl.textContent.trim():(KLAB[u.kind]||u.kind)};
  var host=L[id].parentNode;host.classList.add('eu-host');var b=document.createElement('span');b.className='eu-bar';b.setAttribute('data-e',id);
  b.innerHTML=ibtn('eu-cm','comment','Add a comment');host.insertBefore(b,host.firstChild);BAR[id]=b});
var TBL={};
[].forEach.call(document.querySelectorAll('.blk[data-h] .blk-new td[data-r]'),function(td){td.__html=td.innerHTML;var h=td.closest('.blk').getAttribute('data-h');(TBL[h]=TBL[h]||[]).push(td)});
[].forEach.call(document.querySelectorAll('.blk[data-h]'),function(el){var k='h:'+el.getAttribute('data-h'),w=el.querySelector('.where');
  var sec=el.closest('.tabsec'),h2=sec&&sec.querySelector('h2');
  var where=h2?h2.textContent.trim():(w&&w.firstChild&&w.firstChild.nodeType===3?w.firstChild.textContent.trim():'');
  var kind=el.classList.contains('gridblk')||el.querySelector('table')?'table':'figure';
  ANCH[k]={c:el,file:'',kind:kind,where:where,old:'',label:KLAB[kind]};
  if(w){var s=document.createElement('span');s.innerHTML=ibtn('cm-add','comment','Add a comment')+(TBL[el.getAttribute('data-h')]?ibtn('tb-rev','undo','Restore the proposed table (the latest version from the agent)'):'');
    [].slice.call(s.children).forEach(function(b){b.setAttribute('data-k',k);w.appendChild(b)})}});
/* ---- editable tables: doc.units['t:'+blockId] = {kind:'table', where, cells:{'r,c': source text}, agentCells?, agentPatch?, updated};
   a cell not listed keeps the proposal's text (data-src on the td). Saved, merged and undone like any unit. ---- */
function tkey(h){return 't:'+h}
function cellsOf(h){var e=doc.units[tkey(h)];return e&&e.cells||{}}
function cellId(td){return td.getAttribute('data-r')+','+td.getAttribute('data-c')}
function renderTbl(){Object.keys(TBL).forEach(function(h){var cs=cellsOf(h),e=doc.units[tkey(h)];
  TBL[h].forEach(function(td){if(td===document.activeElement)return;var id=cellId(td);
    if(has(cs,id)){td.textContent=cs[id];td.classList.add('edc')}
    else if(td.classList.contains('edc')){td.innerHTML=td.__html;td.classList.remove('edc')}});
  var b=document.querySelector('.blk[data-h="'+h+'"] .tb-rev');if(b)b.hidden=!e})}
function setCell(h,id,tx,src){var k=tkey(h),e=doc.units[k];
  if(!e){if(tx===src)return;e=doc.units[k]={kind:'table',file:'',where:(ANCH['h:'+h]||{}).where||'',cells:{}}}
  if(tx===src)delete e.cells[id];else e.cells[id]=tx;delete e.agentPatch;if(e.pendingCells){delete e.pendingCells[id];if(!Object.keys(e.pendingCells).length){delete e.pendingCells;delete e.pendingAgent}}
  if(!Object.keys(e.cells).length&&!e.agentCells)delete doc.units[k];else e.updated=e.userAt=nowIso();touch()}
function restoreTbl(h){var k=tkey(h),e=doc.units[k];if(!e)return;
  if(e.agentCells&&JSON.stringify(e.agentCells)!==JSON.stringify(e.cells)){e.cells=clone(e.agentCells);delete e.pendingAgent;delete e.pendingCells;delete e.userAt;delete e[OLD_AT];e.updated=nowIso()}else delete doc.units[k]}
var TE=null;
document.addEventListener('click',function(e){var td=e.target.closest&&e.target.closest('.blk-new td[data-r]');if(!td||td===(TE&&TE.td))return;
  var h=td.closest('.blk').getAttribute('data-h'),cs=cellsOf(h),id=cellId(td);if(TE)TE.td.blur();
  TE={td:td,h:h,id:id,src:td.getAttribute('data-src'),pre:doc.units[tkey(h)]?clone(doc.units[tkey(h)]):null};
  td.textContent=has(cs,id)?cs[id]:TE.src;td.contentEditable='true';td.spellcheck=true;td.setAttribute('role','textbox');td.setAttribute('aria-label','Table cell, editable');
  td.focus();var r=document.createRange();r.selectNodeContents(td);r.collapse(false);var sl=window.getSelection();sl.removeAllRanges();sl.addRange(r)});
document.addEventListener('input',function(e){if(TE&&e.target===TE.td)setCell(TE.h,TE.id,TE.td.textContent.replace(/\s*\n\s*/g,' '),TE.src)});
document.addEventListener('keydown',function(e){if(!TE||e.target!==TE.td)return;if(e.key==='Enter'||e.key==='Escape'){e.preventDefault();TE.td.blur()}});
document.addEventListener('focusout',function(e){if(!TE||e.target!==TE.td)return;var T=TE,k=tkey(T.h);TE=null;var td=T.td;
  ['contenteditable','role','aria-label','spellcheck'].forEach(function(a){td.removeAttribute(a)});
  var now=doc.units[k];if(JSON.stringify(T.pre)!==JSON.stringify(now||null))pushHist({['units/'+k]:now?clone(now):null},{['units/'+k]:T.pre});
  renderTbl();flush()});
document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('.tb-rev');if(!b)return;
  var h=b.closest('.blk').getAttribute('data-h');act(function(){restoreTbl(h);touch()});refresh()});
var NIN=new Map();Object.keys(ANCH).forEach(function(k){var c=ANCH[k].c;NIN.set(c,(NIN.get(c)||0)+1)});
/* comments: doc.comments {key: [{id, text, created, updated, resolved?, replies?, topic?, refs?}]}. Open comments render
   under their block; comments sharing a topic, on one block or on adjacent blocks, form one group under the last of
   them. Resolved ones live in the Closed comments list at the top until reopened. The user's [bracketed notes] show in the user's colour. */
function paras(h){return h.split(/\n{2,}/).map(function(p){return '<p>'+p.replace(/\n/g,'<br>')+'</p>'}).join('')}
function cmText(t){return paras(esc(t.trim())).replace(/\[[^\]\n]+\]/g,function(m){return '<span class="me-n">'+m+'</span>'})}
var OLD_BY='h'+'er',OLD_AT='h'+'erAt';function uAt(o){return o.userAt||o[OLD_AT]||''}
function isUser(by,au){return by==='user'||by===OLD_BY||(!!PD.user&&au===PD.user)||au==='Your comment'||au==='Comment'}
function cmReplies(c){return (c.replies||[]).map(function(r){return '<div class="cm-r'+(isUser(r.by,r.author)?' mine':' ag')+'"><span class="ag-lab">'+esc(r.author||'Claude')+'</span>'
  +paras(esc(r.text||''))+(r.more?'<button type="button" class="eu-btn rp-more" aria-label="Show the full text" data-tip="Show the full text">'+(IC.context||'')+'</button><div class="rp-full" hidden>'+paras(esc(r.more))+'</div>':'')+'</div>'}).join('')}
function cmBox(c){return c.text.trim()?'<div class="cm-v" tabindex="0">'+cmText(c.text)+'</div>':
  '<textarea class="cm-t" rows="1" aria-label="Comment" placeholder="Write a comment"></textarea>'}
/* the check in front is the agent's checklist mark: green and ticked once it has addressed the comment */
function cmCard(k,c,lab){var ad=!!c.addressed;
  return '<div class="cm'+(c.priority?' hp':'')+(ad?' ad':'')+'" data-k="'+esc(k)+'" data-c="'+esc(c.id)+'"><div class="cm-head"><span class="cm-ck'+(ad?' on':'')+'" role="img" aria-label="'
    +(ad?'Addressed by the agent':'Not yet addressed')+'" data-tip="'+(ad?'Addressed by the agent':'Not yet addressed')+'">'+((ad?IC.saved:IC.circle)||'')+'</span>'
    +(lab?'<span class="cm-lab">'+esc(lab)+'</span>':'')+(c.author?'<span class="cm-au'+(isUser(c.by,c.author)?' mine':' ag')+'">'+esc(c.author)+'</span>':'')
    +'<time datetime="'+esc(c.created)+'" data-tip="Last change '+esc(stamp(c.updated||c.created))+'">'+esc(stamp(c.created))+'</time>'
    +ibtn('cm-res','check','Resolve (moves to Closed comments)')+ibtn('cm-pri','flag',c.priority?'High priority (click to clear)':'Mark high priority')+ibtn('cm-del','trash','Delete this comment')+'</div>'
    +'<div class="cm-row">'+cmBox(c)+ibtn('cm-reply','reply','Reply to this comment')+'</div>'+cmReplies(c)+'</div>'}
function fit(ta){if(!ta)return;ta.style.height='auto';if(ta.scrollHeight)ta.style.height=ta.scrollHeight+'px'}
function openItems(c){var out=[];Object.keys(ANCH).forEach(function(k){if(ANCH[k].c!==c)return;
  (doc.comments[k]||[]).forEach(function(x){if(!x.resolved)out.push({k:k,c:x})})});return out}
function adj(c,next){var s=next?c.nextElementSibling:c.previousElementSibling;return s&&NIN.has(s)?s:null}
function hasTopic(c,T){return !!c&&openItems(c).some(function(x){return x.c.topic===T})}
var AREA=new Map();
function renderC(c){var nx=adj(c,true),list=[];
  openItems(c).forEach(function(x){var T=x.c.topic;if(T&&hasTopic(nx,T))return;
    if(T&&!list.some(function(y){return y.c.topic===T})){var pulled=[],p=adj(c,false),d=1;
      while(p&&hasTopic(p,T)){openItems(p).filter(function(y){return y.c.topic===T}).reverse().forEach(function(y){y.lab=d===1?'Paragraph above':'Earlier paragraph';pulled.unshift(y)});p=adj(p,false);d++}
      list=list.concat(pulled)}
    if(NIN.get(c)>1)x.lab=ANCH[x.k].label;list.push(x)});
  var a=AREA.get(c);if(!list.length){if(a){a.remove();AREA.delete(c)}return}
  if(!a){a=document.createElement('div');a.className='cm-area';c.appendChild(a);AREA.set(c,a)}
  var html='',done={};
  list.forEach(function(x){var T=x.c.topic;if(T&&done[T])return;
    if(!T){html+=cmCard(x.k,x.c,x.lab);return}
    done[T]=1;html+='<div class="cm-grp"><div class="cm-gh">'+esc(T)+'</div>'
      +list.filter(function(y){return y.c.topic===T}).map(function(y){return cmCard(y.k,y.c,y.lab)}).join('')+'</div>'});
  a.innerHTML=html;[].forEach.call(a.querySelectorAll('.cm-t'),fit)}
/* sort choice shared by the Done groups and the closed-comments lists, and which kind of Done item the groups show; both per browser */
var DS='latest',DK='ticked';try{DS=localStorage.getItem('pd-ds:'+PD.key)||DS;DK=localStorage.getItem('pd-dk:'+PD.key)||DK}catch(e){}
function seg(g,cur,opts){return '<span class="seg" role="group">'+opts.map(function(o){return '<button type="button" class="seg-b" data-g="'+g+'" data-v="'+o[0]+'" aria-pressed="'+(o[0]===cur?'true':'false')+'">'+o[1]
  +(o[2]!=null?' <span class="cnt">'+o[2]+'</span>':'')+'</button>'}).join('')+'</span>'}
function sortSeg(){return seg('sort',DS,[['latest','Latest first'],['doc','Document order']])}
function ci(k){var an=ANCH[k],i=an?CONT.indexOf(an.c):-1;return i<0?1e6:i}
function sortCm(items,time){items.sort(DS==='latest'?function(a,b){var x=time(a.c)||'',y=time(b.c)||'';return x<y?1:x>y?-1:0}:function(a,b){return ci(a.k)-ci(b.k)});return items}
var TOPX=document.getElementById('text');
function dlHTML(){return '<summary></summary><div class="dl-body"></div>'}
function topBox(cls){var d=document.createElement('details');d.className='toplist '+cls;d.hidden=true;if(TOPX)TOPX.insertBefore(d,TOPX.firstChild);return d}
var DONEB=topBox('done-list'),CLBS={};
function clBox(id){if(!CLBS[id]){var P=document.getElementById(id),d=document.createElement('details');d.className='toplist cm-closed';d.hidden=true;P.insertBefore(d,P.firstChild);CLBS[id]=d}return CLBS[id]}
function panelOf(k){var an=ANCH[k],p=an&&an.c.closest&&an.c.closest('.panel-tab');return p&&CLBS_OK[p.id]?p.id:'text'}
var CLBS_OK={text:1,tables:1,figs:1};
DONEB.innerHTML=dlHTML();
function renderClosed(){['text','tables','figs'].forEach(function(pid){if(!document.getElementById(pid))return;var items=[];
  Object.keys(doc.comments).forEach(function(k){(doc.comments[k]||[]).forEach(function(c){if(c.resolved&&panelOf(k)===pid)items.push({k:k,c:c})})});
  var B=clBox(pid);B.hidden=!items.length;var was=B.open;sortCm(items,function(c){return c.resolved});
  B.innerHTML='<summary>Closed comments <span class="cnt">'+items.length+'</span><span class="dl-ctl">'+sortSeg()+'</span></summary>'+items.map(function(x){var an=ANCH[x.k],w=(an&&an.where)||x.c.where||'',cid=an&&an.c.id;
    return '<div class="cm cl" data-k="'+esc(x.k)+'" data-c="'+esc(x.c.id)+'"><div class="cm-head">'+(cid?'<a href="#'+esc(cid)+'" data-jump="'+esc(cid)+'">'+esc(w||'Go to the paragraph')+'</a>':esc(w))
      +'<time>'+esc(stamp(x.c.resolved))+'</time>'+ibtn('cm-reopen','undo','Reopen this comment')+'</div><div class="cm-v">'+cmText(x.c.text)+'</div>'+cmReplies(x.c)+'</div>'}).join('');
  B.open=was})}
var PRIO=document.getElementById('prio'),PRN=document.getElementById('prion');
function renderPrio(){var items=[];Object.keys(doc.comments).forEach(function(k){(doc.comments[k]||[]).forEach(function(c){if(c.priority&&!c.resolved)items.push({k:k,c:c})})});
  if(PRN)PRN.textContent=items.length;if(!PRIO)return;
  PRIO.innerHTML=items.length?'<div class="cm-area prio-list">'+items.map(function(x){var an=ANCH[x.k],w=(an&&an.where)||x.c.where||'',cid=an&&an.c.id;
    return '<div class="cm pr" data-k="'+esc(x.k)+'" data-c="'+esc(x.c.id)+'"><div class="cm-head">'+(cid?'<a href="#'+esc(cid)+'" data-jump="'+esc(cid)+'">'+esc(w||'Go to the paragraph')+'</a>':esc(w))
      +'<time>'+esc(stamp(x.c.created))+'</time>'+ibtn('cm-res','check','Resolve (moves to Closed comments)')+ibtn('cm-pri','flag','High priority (click to clear)')+'</div><div class="cm-v">'+cmText(x.c.text)+'</div>'+cmReplies(x.c)+'</div>'}).join('')+'</div>'
    :'<p class="prio-none">Nothing is marked high priority. Use the flag on a comment card.</p>';
  var dn=[];Object.keys(doc.comments).forEach(function(k){(doc.comments[k]||[]).forEach(function(c){if(c.priority&&c.resolved)dn.push({k:k,c:c})})});
  if(dn.length){var was=PRIO.querySelector('details.toplist'),op=was&&was.open;PRIO.insertAdjacentHTML('beforeend','<details class="toplist"><summary>Done <span class="cnt">'+dn.length+'</span><span class="dl-hint">resolved; reopen to bring back</span></summary>'
    +dn.map(function(x){var an=ANCH[x.k],w=(an&&an.where)||x.c.where||'',cid=an&&an.c.id;
      return '<div class="cm pr cl" data-k="'+esc(x.k)+'" data-c="'+esc(x.c.id)+'"><div class="cm-head">'+(cid?'<a href="#'+esc(cid)+'" data-jump="'+esc(cid)+'">'+esc(w||'Go to the paragraph')+'</a>':esc(w))
        +'<time>'+esc(stamp(x.c.resolved))+'</time>'+ibtn('cm-reopen','undo','Reopen this comment')+'</div><div class="cm-v">'+cmText(x.c.text)+'</div>'+cmReplies(x.c)+'</div>'}).join('')+'</details>');
    if(op)PRIO.querySelector('details.toplist').open=true}}
var RSP=document.getElementById('resolved'),RSN=document.getElementById('rsn');
function renderResolved(){if(!RSP)return;var bl=CONT.filter(function(c){return c.classList.contains('is-done')&&c.id}),cl=[];
  Object.keys(doc.comments).forEach(function(k){(doc.comments[k]||[]).forEach(function(c){if(c.resolved)cl.push({k:k,c:c})})});
  if(RSN)RSN.textContent=bl.length+cl.length||'';sortCm(cl,function(c){return c.resolved});
  var h='<div class="cm-area prio-list"><div class="cm-gh">Finished blocks <span class="cnt">'+bl.length+'</span></div>'+bl.map(function(c,i){
    var ks=keysIn(c),k0=ks[0],an=ANCH[k0]||{},auto=ks.every(function(k){return isAuto(k)&&!isDone(k)}),t=U[k0]?current(k0).replace(/\\[A-Za-z]+\*?|[{}$]/g,'').slice(0,110):'';
    return '<div class="cm pr rs-b" data-bi="'+i+'"><div class="cm-head"><a href="#'+esc(c.id)+'" data-jump="'+esc(c.id)+'">'+esc(an.where||'Go to the block')+'</a>'
      +(auto?'<span class="cm-lab">original kept, no change shown</span>':'')+ibtn('rs-reopen','undo','Reopen this block')+'</div><div class="cm-v">'+esc(t)+'</div></div>'}).join('')
    +'<div class="cm-gh">Closed comments <span class="cnt">'+cl.length+'</span> '+sortSeg()+'</div>'+cl.map(function(x){var an=ANCH[x.k],w=(an&&an.where)||x.c.where||'',cid=an&&an.c.id;
    return '<div class="cm pr cl" data-k="'+esc(x.k)+'" data-c="'+esc(x.c.id)+'"><div class="cm-head">'+(cid?'<a href="#'+esc(cid)+'" data-jump="'+esc(cid)+'">'+esc(w||'Go to the paragraph')+'</a>':esc(w))
      +'<time>'+esc(stamp(x.c.resolved))+'</time>'+ibtn('cm-reopen','undo','Reopen this comment')+'</div><div class="cm-v">'+cmText(x.c.text)+'</div>'+cmReplies(x.c)+'</div>'}).join('')+'</div>';
  RSP.innerHTML=h;RSP.__blocks=bl}
function renderAllCm(){CONT.forEach(renderC);renderClosed();renderPrio();renderResolved()}
function cmById(id){for(var k in doc.comments){var L=doc.comments[k]||[];for(var i=0;i<L.length;i++)if(L[i].id===id)return {k:k,i:i,c:L[i],list:L}}return null}
function cmFind(el){var card=el.closest('.cm[data-c]');return card?cmById(card.getAttribute('data-c')):null}
function cmRemove(f){f.list.splice(f.i,1);if(!f.list.length)delete doc.comments[f.k];renderAllCm()}
function addComment(k){var an=ANCH[k];if(!an)return;var t=nowIso();
  var c={id:'c'+Date.now().toString(36)+Math.random().toString(36).slice(2,6),text:'',created:t,updated:t,
    file:an.file,kind:an.kind,where:an.where};if(an.old)c.old=an.old;if(PD.user)c.author=PD.user;
  (doc.comments[k]=doc.comments[k]||[]).push(c);renderAllCm();
  var ta=document.querySelector('.cm-area .cm[data-c="'+c.id+'"] .cm-t');if(ta){ta.focus();ta.scrollIntoView({block:'nearest'})}}
var CM0={};
function cmEdit(v){var f=cmFind(v);if(!f)return;CM0[f.c.id]=clone({k:f.k,c:f.c});var ta=document.createElement('textarea');ta.className='cm-t';ta.setAttribute('aria-label','Comment');
  ta.value=f.c.text;v.replaceWith(ta);fit(ta);ta.focus()}
document.addEventListener('keydown',function(e){var v=e.target;if(e.key==='Enter'&&v.classList&&v.classList.contains('cm-v')&&!v.closest('.cl,.pr')){e.preventDefault();cmEdit(v)}});
document.addEventListener('input',function(e){var ta=e.target;if(!ta.classList||!ta.classList.contains('cm-t'))return;
  var f=cmFind(ta);if(!f)return;f.c.text=ta.value;f.c.updated=f.c.userAt=nowIso();fit(ta);touch()});
function commitReply(ta){var f=cmFind(ta),tx=ta.value.trim();if(!f)return;if(!tx){ta.remove();return}
  act(function(){var rs=f.c.replies=f.c.replies||[],t=nowIso();rs.push({id:'r'+Date.now().toString(36)+Math.random().toString(36).slice(2,5),author:PD.user||'You',by:'user',text:tx,created:t});
    f.c.updated=f.c.userAt=t;delete f.c.addressed;touch()});renderAllCm();flush()}
/* a comment edit is one undo step: the item as it was when the field opened (null for a new comment) against the item now */
function cmStep(id,k){var pre=CM0[id];delete CM0[id];var f=cmById(id),post=f?{k:f.k,c:clone(f.c)}:null;
  if(JSON.stringify(pre||null)!==JSON.stringify(post))pushHist({['comments/'+id]:post},{['comments/'+id]:pre||null})}
document.addEventListener('focusout',function(e){var ta=e.target;if(!ta.classList)return;
  if(ta.classList.contains('rp-t')){commitReply(ta);return}
  if(!ta.classList.contains('cm-t'))return;
  var f=cmFind(ta);if(!f)return;var cid=f.c.id;if(!f.c.text.trim()){var had=f.c.updated!==f.c.created;cmRemove(f);if(had){touch();cmStep(cid)}else delete CM0[cid];return}
  var v=document.createElement('div');v.className='cm-v';v.tabIndex=0;v.innerHTML=cmText(f.c.text);ta.replaceWith(v);cmStep(cid);if(pendR)setTimeout(refresh,0);flush()});
document.addEventListener('keydown',function(e){var ta=e.target;
  if(e.key==='Escape'&&ta.classList&&ta.classList.contains('cm-t')){var f=cmFind(ta);if(f){var pre=CM0[f.c.id];if(!pre){cmRemove(f);touch();return}f.c.text=pre?pre.c.text:'';f.c.updated=pre?pre.c.updated:f.c.created;if(pre&&uAt(pre.c))f.c.userAt=uAt(pre.c);ta.value=f.c.text;touch();ta.blur()}}
  if(e.key==='Enter'&&!e.shiftKey&&ta.classList&&ta.classList.contains('rp-t')){e.preventDefault();ta.blur()}
  if(e.key==='Escape'&&ta.classList&&ta.classList.contains('rp-t')){ta.value='';ta.blur()}});
/* ---- done marks: doc.done {key: {at, file, kind, where, old}}; a green check at the block's top-right, always shown ---- */
function doneEntry(k){var an=ANCH[k]||{},o={at:nowIso(),file:an.file||'',kind:an.kind||'',where:an.where||''};if(an.old)o.old=an.old;
  if(U[k])o.proposed=U[k]['new'];return o}
function setDone(k,on){doc.done=doc.done||{};if(on){if(!doc.done[k])doc.done[k]=doneEntry(k)}else delete doc.done[k]}
var CONT=[];Object.keys(ANCH).forEach(function(k){var c=ANCH[k].c;if(CONT.indexOf(c)<0)CONT.push(c)});
function keysIn(c){return Object.keys(ANCH).filter(function(k){return ANCH[k].c===c})}
function syncDone(){CONT.forEach(function(c){var ks=keysIn(c),nd=ks.filter(isRes).length,all=nd===ks.length&&nd>0;
    c.classList.toggle('is-done',all);var bd=c.__dn;
    if(!nd){if(bd){bd.remove();c.__dn=null}}
    else{if(!bd){bd=document.createElement('button');bd.type='button';bd.className='dn-badge';var w=c.querySelector(':scope>.where');
        if(w)w.appendChild(bd);else{c.classList.add('dn-abs');c.appendChild(bd)}c.__dn=bd}
      bd.classList.toggle('part',!all);bd.innerHTML=(IC.done||'')+(all?'':'<span>'+nd+'/'+ks.length+'</span>');
      bd.setAttribute('data-tip',all?'Finished; click to reopen':nd+' of '+ks.length+' parts finished');bd.setAttribute('aria-label',bd.getAttribute('data-tip'))}
    ks.forEach(function(k){if(k.slice(0,2)==='h:'){var t=c.querySelector(':scope>.where .dn-tog');if(t)t.hidden=isDone(k)}})});
  syncDoneList();syncMenus();renderResolved()}
/* a text block whose every part is ticked leaves the review flow for the collapsed Done list at the top (document
   order); unticking it there puts it back in place. A section left with no open block hides its heading. */
function dbox(P){if(P===TOPX)return DONEB;if(!P.__dl){var d=document.createElement('details');d.className='toplist done-list';d.hidden=true;
    d.innerHTML=dlHTML();P.insertBefore(d,P.firstChild);P.__dl=d}return P.__dl}
function doneKind(c){return keysIn(c).some(function(k){return !!(doc.reviewed&&doc.reviewed[k])})?'ticked':'auto'}
function latest(c,f){var t='';keysIn(c).forEach(function(k){var x=f(k)||'';if(x>t)t=x});return t}
function doneAt(c){return latest(c,function(k){var d=doc.done&&doc.done[k];return d?d.at:(doc.units[k]||{}).updated})}
function tickAt(c){var S=base.stamps||{};return latest(c,function(k){return doc.reviewed&&doc.reviewed[k]&&S['reviewed/'+k]})}
function orderDone(B){var body=B.querySelector('.dl-body'),cur=[].filter.call(body.children,function(x){return x.__ix!=null}),
    want=cur.slice().sort(DS==='latest'?function(a,b){var x=doneAt(a),y=doneAt(b);if(x===y){x=tickAt(a);y=tickAt(b)}return x<y?1:x>y?-1:a.__ix-b.__ix}:function(a,b){return a.__ix-b.__ix});
  if(want.some(function(x,i){return x!==cur[i]}))want.forEach(function(x){body.appendChild(x)})}
function syncDoneList(){if(!TOPX)return;var cnt=new Map(),moved=false;
  CONT.forEach(function(c,i){if(!c.classList.contains('change'))return;var P=c.closest('.panel-tab');if(!P||['text','tables','figs'].indexOf(P.id)<0)return;
    var B=dbox(P),body=B.querySelector('.dl-body');
    if(!c.__ph){if(!c.parentNode.classList.contains('diff'))return;c.__ph=document.createComment('pd');c.parentNode.insertBefore(c.__ph,c);c.__ix=i}
    if(c.classList.contains('is-done')){var n=cnt.get(B)||{ticked:0,auto:0},kd=doneKind(c);n[kd]++;cnt.set(B,n);c.classList.toggle('dl-off',kd!==DK);
      if(c.parentNode===body)return;
      var at=[].filter.call(body.children,function(x){return x.__ix>i})[0]||null;body.insertBefore(c,at);moved=true}
    else{c.classList.remove('dl-off');if(c.parentNode===body){c.__ph.parentNode.insertBefore(c,c.__ph.nextSibling);moved=true}}});
  ['text','tables','figs'].forEach(function(id){var P=document.getElementById(id);if(!P)return;var B=dbox(P),n=cnt.get(B)||{ticked:0,auto:0},tot=n.ticked+n.auto;
    B.hidden=!tot;B.querySelector('summary').innerHTML='Done <span class="cnt">'+tot+'</span><span class="dl-hint">ticked blocks move here when the agent finishes a pass</span><span class="dl-ctl"></span>';
    B.querySelector('.dl-ctl').innerHTML=seg('kind',DK,[['ticked','Ticked',n.ticked],['auto','No edit',n.auto]])+sortSeg();orderDone(B);
    [].forEach.call(P.querySelectorAll('.diff'),function(d){var empty=!d.querySelector(':scope>.change');d.classList.toggle('all-done',empty);
      var th=d.previousElementSibling;if(th&&th.classList.contains('topichead'))th.classList.toggle('all-done',empty)})});
  if(moved)renderAllCm()}
function setCnt(a,n){var c=a.querySelector('.cnt');if(!c)return;c.textContent=n;c.classList.toggle('dn-all',n===0);c.removeAttribute('data-tip')}
function menuIc(a,on){var i=a.querySelector('.dn-ic');if(on&&!i){i=document.createElement('span');i.className='dn-ic';i.innerHTML=IC.done||'';a.appendChild(i)}
  else if(!on&&i)i.remove()}
/* the number on a tab is what is still open in it (blocks not yet in Done) */
function syncMenus(){var T=0;
  [].forEach.call(document.querySelectorAll('details.menu[data-page="text"] .mlist a[data-jump^="sec-"]'),function(a){var h=document.getElementById(a.getAttribute('data-jump'));
    var d=h&&h.nextElementSibling;if(!d)return;var n=[].filter.call(d.querySelectorAll('.change'),function(x){return !x.classList.contains('is-done')}).length;T+=n;setCnt(a,n)});
  var P=document.getElementById('text'),ts=document.querySelector('details.menu[data-page="text"]>summary');
  if(ts)setCnt(ts,P?[].filter.call(P.querySelectorAll('.change'),function(x){return !x.classList.contains('is-done')}).length:T);
  [['tables','.tabsec'],['figs','.change']].forEach(function(pg){var pn=document.getElementById(pg[0]),open=0;
    [].forEach.call(document.querySelectorAll('details.menu[data-page="'+pg[0]+'"] .mlist a[data-jump]:not(.mall)'),function(a){
      var el=document.getElementById(a.getAttribute('data-jump'));if(!el)return;var cs=CONT.filter(function(c){return el===c||el.contains(c)});
      menuIc(a,cs.length>0&&cs.every(function(c){return c.classList.contains('is-done')}))});
    if(pn)open=[].filter.call(pn.querySelectorAll('.change'),function(x){return !x.classList.contains('is-done')}).length;
    var sm=document.querySelector('details.menu[data-page="'+pg[0]+'"]>summary');if(sm)setCnt(sm,open)})}
/* ---- review ticks: doc.reviewed {key: true} (key = unit id or 'h:' + block id); gray by default, green when ticked.
   The header filter (#rvf) hides fully ticked blocks and headings left empty; its on/off state is per browser. ---- */
var RVB={},RVF=false;try{RVF=localStorage.getItem('pd-rvf:'+PD.key)==='1'}catch(e){}
/* one control: the tick is the finished mark; older 'Mark finished' marks (doc.done) also show green */
function hasRej(k){var u=U[k];return !!u&&(isDisc(k)||(u.hunks||[]).some(function(h){return (doc.rejected||{})[h.id]}))}
function isAuto(k){var u=U[k];return !!u&&k!==openId&&!hasRej(k)&&u.old!=null&&u.old!==''&&current(k)===u.old}
function isRes(k){return isDone(k)||isAuto(k)}
function isRv(k){return !!((doc.reviewed&&doc.reviewed[k])||isRes(k))}
function rvBtn(k){var b=document.createElement('button');b.type='button';b.className='rv-tick';b.setAttribute('data-rk',k);
  b.innerHTML=IC.check||'';RVB[k]=b;return b}
Object.keys(ANCH).forEach(function(k){var host=null,b=rvBtn(k);
  if(k.slice(0,2)==='h:'){var c=ANCH[k].c,w=c.querySelector(':scope>.where'),sn=c.querySelector(':scope>.side.new');
    if(sn){host=sn.querySelector('p,div')||sn}else if(w){w.insertBefore(b,w.firstChild);return}else host=c}
  else host=(R[k]||L[k]).parentNode;
  if(!host.closest('.side'))b.classList.add('rv-in');host.classList.add('rv-host');host.insertBefore(b,host.firstChild)});
function syncRv(){var n=0;
  Object.keys(RVB).forEach(function(k){var on=isRv(k),b=RVB[k];if(!on)n++;b.setAttribute('aria-pressed',on?'true':'false');
    var w=(ANCH[k]&&ANCH[k].where)||'';b.setAttribute('data-tip',(on?'Ticked; click to untick':'Not ticked; click to tick')+(w?' ('+w+')':''));
    b.setAttribute('aria-label',b.getAttribute('data-tip'))});
  CONT.forEach(function(c){var ks=keysIn(c).filter(function(k){return RVB[k]});c.classList.toggle('rv-hide',RVF&&!DONEB.contains(c)&&ks.length>0&&ks.every(isRv))});
  [].forEach.call(document.querySelectorAll('.diff'),function(d){var ch=[].slice.call(d.querySelectorAll(':scope>.change,:scope>.tnotes'));
    var empty=RVF&&ch.length>0&&ch.every(function(x){return x.classList.contains('rv-hide')});d.classList.toggle('rv-hide',empty);
    var th=d.previousElementSibling;if(th&&th.classList.contains('topichead'))th.classList.toggle('rv-hide',empty)});
  [].forEach.call(document.querySelectorAll('.tabsec'),function(s){var cs=CONT.filter(function(c){return c!==s&&s.contains(c)});
    s.classList.toggle('rv-hide',RVF&&cs.length>0&&cs.every(function(c){return c.classList.contains('rv-hide')})&&
      keysIn(s).every(function(k){return !RVB[k]||isRv(k)}))});
  var f=document.getElementById('rvf');if(f){f.setAttribute('aria-pressed',RVF?'true':'false');
    f.setAttribute('data-tip',(RVF?'Showing only blocks not yet reviewed; click to show all':'Show only blocks not yet reviewed')+' ('+n+' of '+Object.keys(RVB).length+' not reviewed)');
    f.setAttribute('aria-label',f.getAttribute('data-tip'));var nn=document.getElementById('rvn');if(nn)nn.textContent=n}}
var rvf=document.getElementById('rvf');if(rvf)rvf.addEventListener('click',function(){RVF=!RVF;
  try{localStorage.setItem('pd-rvf:'+PD.key,RVF?'1':'0')}catch(e){}syncRv()});
/* ---- agent patches (<page>.agent.json): each applied once, recorded in doc.applied {patchId: {at, how, unit, note}} ---- */
function resolveKey(k){if(!k)return null;if(ANCH[k])return k;
  for(var id in doc.units)if(doc.units[id].migratedFrom===k&&ANCH[id])return id;return null}
/* ops patches {id, ops: [...]}, each applied once: comment ops (strip a regex, its first group kept as refs; add; set
   topic, refs or priority (true/false); reply; resolve; reopen), retire (an older patch no longer shown), keep (keep a unit's base text), propose (write `text` into the unit's right-hand proposal; the user's previous right-side text goes into a comment on the unit) */
/* an agent patch never overrides a decision the user made on the block after the patch was written (created; a patch
   without created yields to every decision of the user's): the user's edit, tick or untick, or a rejected change in it */
function userEdit(uid){var t='',S=base.stamps||{},e=doc.units[uid],u=U[uid];function m(x){if(x&&x>t)t=x}
  if(e&&(!e.agentPatch||e.discarded||e.pendingAgent)){m(e.updated);m(S['units/'+uid])}
  (u&&u.hunks||[]).forEach(function(h){var r=(doc.rejected||{})[h.id];if(r)m(r.at);m(S['rejected/'+h.id])});return t}
function userLast(uid){var t=userEdit(uid),S=base.stamps||{},d=(doc.done||{})[uid];function m(x){if(x&&x>t)t=x}
  if(d)m(d.at);m(S['done/'+uid]);m(S['reviewed/'+uid]);return t}
function yields(p,uid){var t=userLast(uid);return !!t&&t>(p.created||'')}
/* a proposal lands in the right-hand text. If the user edited that text after the patch was written, the user's text stays and the proposal waits
   behind the restore arrow (agentText); the answer to the user's comment, or one short note when no comment of the user's is involved, says so.
   A table proposal is merged per cell: it changes only the cells it names. A unit the user has open right now is deferred (-1) and lands on a later poll. */
function excerpt(t){t=String(t).replace(/\s+/g,' ').trim();return t.length>160?t.slice(0,157)+'...':t}
function proposalReply(o,p,t,ak,uid,lines,late,more){var f=o.comment?cmById(o.comment):null,txt=lines.filter(Boolean).join('\n\n');
  if(f){var rs=f.c.replies=f.c.replies||[],rid=p.id+'-pr-'+f.c.id;if(!rs.some(function(r){return r.id===rid})){var r0={id:rid,author:o.author||'Claude',text:txt,created:t};if(more&&more.length>160)r0.more=more;rs.push(r0)}f.c.updated=t;return}
  var cid=p.id+'-note-'+uid,an=ANCH[ak];if(!o.note||cmById(cid)||!an)return;
  var c={id:cid,text:o.note+(late?' '+lines[1]:''),created:o.created||t,updated:t,author:o.author||'Claude',file:an.file,kind:an.kind,where:an.where};if(an.old)c.old=an.old;
  (doc.comments[ak]=doc.comments[ak]||[]).push(c)}
function srcCell(h,c){var td=TBL[h]&&TBL[h].filter(function(x){return cellId(x)===c})[0];return td?td.getAttribute('data-src'):null}
function runPropose(o,p,t){var wait='Your text changed after this was written, so I left it; the restore arrow takes my proposal.',uid,e,mine,late,prior,pre;
  if(o.cells&&typeof o.cells==='object'){var h=String(o.unit||'').replace(/^h:/,'');if(!TBL[h])return 0;if(TE&&TE.h===h)return -1;
    uid=tkey(h);e=doc.units[uid];var cs=e&&e.cells||{},ag=clone(e&&e.agentCells||{}),pend=clone(e&&e.pendingCells||{}),nc=clone(cs),pr=[],wt=[],ch=0;
    Object.keys(o.cells).forEach(function(c){var v=o.cells[c],cur=has(cs,c)?cs[c]:srcCell(h,c);if(cur===null)return;
      var mineCell=has(cs,c)&&!(has(ag,c)&&ag[c]===cs[c]);ag[c]=v;
      if(cur===v){if(has(pend,c)){delete pend[c];ch++}return}
      ch++;if(mineCell){pend[c]=v;wt.push(c);return}
      nc[c]=v;delete pend[c]});
    if(!ch&&JSON.stringify(ag)===JSON.stringify(e&&e.agentCells||{}))return 0;
    pre=e?clone(e):null;
    var ne={kind:'table',file:'',where:(ANCH['h:'+h]||{}).where||'',cells:nc,agentCells:ag,agentPatch:p.id,updated:wt.length&&e?e.updated:(p.created||t)};
    if(e&&uAt(e))ne.userAt=uAt(e);if(Object.keys(pend).length){ne.pendingCells=pend;ne.pendingAgent=true}
    if(pr.length)ne.priorText=pr.join('\n');doc.units[uid]=ne;
    if(pr.length)pushHist({['units/'+uid]:clone(ne)},{['units/'+uid]:pre});
    proposalReply(o,p,t,'h:'+h,uid,[o.reply||o.note||'',wt.length?'Your text in cell'+(wt.length>1?'s ':' ')+wt.join(', ')+' changed after this was written, so I left it; the restore arrow takes my proposal.':pr.length?'Your text before this change:\n'+excerpt(pr.join('; ')):''],wt.length>0,pr.join('\n'));return 1}
  uid=resolveKey(o.unit);if(!uid||!U[uid]||typeof o.text!=='string')return 0;if(holds(uid))return -1;e=doc.units[uid];
  prior=current(uid);if(prior===o.text)return 0;
  mine=edited(uid)&&(!e.agentPatch||e.discarded||!!e.pendingAgent);late=mine&&(!p.created||userEdit(uid)>p.created);
  if(late){e.agentPatch=p.id;e.pendingAgent=true;e.agentText=o.text;
    proposalReply(o,p,t,uid,uid,[o.reply||o.note||'',wait],true);return 1}
  pre=e?clone(e):null;setText(uid,o.text,{agentPatch:p.id,agentText:o.text,updated:p.created||t});
  if(mine){doc.units[uid].priorText=prior;pushHist({['units/'+uid]:clone(doc.units[uid])},{['units/'+uid]:pre})}
  proposalReply(o,p,t,uid,uid,[o.reply||o.note||'',mine?'Your text before this change:\n'+excerpt(prior):''],false,mine?prior:'');return 1}
function runOp(o,p){var t=nowIso(),f=o.comment?cmById(o.comment):null,n=0;
  if(o.op==='strip'){var re=new RegExp(o.match);Object.keys(doc.comments).forEach(function(k){(doc.comments[k]||[]).forEach(function(c){
      if(o.comment&&c.id!==o.comment)return;var m=re.exec(c.text);if(!m)return;
      c.text=c.text.slice(0,m.index)+c.text.slice(m.index+m[0].length);if(m[1]&&!c.refs)c.refs=m[1];n++})});return n}
  if(o.op==='add'){var k=resolveKey(o.unit),an=ANCH[k];if(!an||cmById(o.id))return 0;
    var c={id:o.id,text:o.text||'',created:o.created||t,updated:t,file:an.file,kind:an.kind,where:an.where};if(an.old)c.old=an.old;
    ['author','topic','refs','priority'].forEach(function(x){if(o[x])c[x]=o[x]});(doc.comments[k]=doc.comments[k]||[]).push(c);return 1}
  if(o.op==='retire'){if(doc.applied[o.patch])return 0;doc.applied[o.patch]={at:t,how:'superseded',note:o.note||''};return 1}
  if(o.op==='keep'){var u=U[resolveKey(o.unit)];if(!u||!u.old||edited(u.id)||yields(p,u.id))return 0;doc.units[u.id]=entry(u,{text:u.old,discarded:true});return 1}
  if(o.op==='propose')return runPropose(o,p,t);
  if(o.op==='done'){(o.units||[o.unit]).forEach(function(k0){var k=resolveKey(k0);if(!k||isDone(k)||yields(p,k))return;setDone(k,true);doc.done[k].at=(o.ats&&o.ats[k0])||p.created||t;n++});return n}
  if(!f)return 0;
  if(o.op==='addressed'){if(f.c.addressed||(p.created&&uAt(f.c)>p.created))return 0;
    if(o.text){var rs0=f.c.replies=f.c.replies||[],rid0=o.id||p.id+'-ad-'+f.c.id;if(!rs0.some(function(r){return r.id===rid0}))rs0.push({id:rid0,author:o.author||'Claude',text:o.text,created:t})}
    f.c.addressed=t;f.c.updated=t;return 1}
  if(o.op==='resolve'){f.c.resolved=f.c.resolved||t;return 1}
  if(o.op==='reopen'){delete f.c.resolved;return 1}
  if(o.op==='set'){['topic','refs'].forEach(function(x){if(o[x]!=null)f.c[x]=o[x]});
    if(o.priority!=null){if(o.priority)f.c.priority=true;else delete f.c.priority}f.c.updated=t;return 1}
  if(o.op==='reply'){var rs=f.c.replies=f.c.replies||[],rid=o.id||'r'+rs.length;if(rs.some(function(r){return r.id===rid}))return 0;
    rs.push({id:rid,author:o.author||'Claude',text:o.text||'',created:t});if(o.resolve)f.c.resolved=t;return 1}
  return 0}
function processAgent(A){var P=(A&&A.patches)||[],ch=false;AWAIT=false;doc.applied=doc.applied||{};doc.done=doc.done||{};SUGG={};
  P.forEach(function(p){if(!p||!p.id||!p.ops||doc.applied[p.id])return;var n=0,dfr=false;p.ops.forEach(function(o){var r=runOp(o,p);if(r<0)dfr=true;else n+=r});
    if(dfr){AWAIT=true;ch=n>0||ch;return}doc.applied[p.id]={at:nowIso(),how:'ops',n:n};ch=true});
  P.forEach(function(p){if(!p||!p.id||p.ops)return;var rec=doc.applied[p.id];
    if(p.done_ids){if(rec)return;var n=0;p.done_ids.forEach(function(k){var kk=resolveKey(k);if(kk&&!isDone(kk)&&!yields(p,kk)){setDone(kk,true);n++}});
      doc.applied[p.id]={at:nowIso(),how:'done marks',n:n};ch=true;return}
    var uid=resolveKey(p.unit);if(!uid||!U[uid]){return}
    var cur=current(uid);
    /* mode "note": a note card only; mode "suggest": never applied automatically, always a card until Apply or Dismiss */
    if(p.mode==='note'){if(!rec){doc.applied[p.id]={at:nowIso(),how:'note',unit:uid,note:p.note||''};ch=true}return}
    if(p.mode==='suggest'){if(!rec&&cur!==p.text)(SUGG[uid]=SUGG[uid]||[]).push(p);return}
    if(rec)return;
    if(cur===p.text){doc.applied[p.id]={at:nowIso(),how:'already',unit:uid,note:p.note||''};if(p.done)setDone(uid,true);ch=true}
    else if(cur===p.expect&&!yields(p,uid)){setText(uid,p.text,{agentPatch:p.id,agentText:p.text});if(p.done)setDone(uid,true);
      doc.applied[p.id]={at:nowIso(),how:'applied',unit:uid,note:p.note||''};ch=true}
    else (SUGG[uid]=SUGG[uid]||[]).push(p)});
  return ch}
var AGA={};
function renderAg(k){var an=ANCH[k];if(!an)return;var cards=[];
  Object.keys(doc.applied||{}).forEach(function(pid){var a=doc.applied[pid];if(a.unit===k&&a.note&&!a.noteDismissed)
    cards.push('<div class="cm ag" data-p="'+esc(pid)+'"><div class="cm-head"><span class="ag-lab">Claude</span><time>'+esc(stamp(a.at))+'</time>'
      +ibtn('ag-x','x','Dismiss this note')+'</div><div class="ag-t">'+esc(a.note)+'</div></div>')});
  (SUGG[k]||[]).forEach(function(p){var cur=current(k),moved=p.expect!=null&&cur!==p.expect;
    cards.push('<div class="cm ag sug" data-p="'+esc(p.id)+'"><div class="cm-head"><span class="ag-lab">Claude suggests</span>'
      +ibtn('ag-apply','check','Apply this change')+ibtn('ag-dismiss','x','Dismiss this suggestion')+'</div>'
      +(p.note?'<div class="ag-t">'+esc(p.note)+'</div>':'')+(moved?'<div class="ag-moved">Your text changed since this was written; the diff is from your current text.</div>':'')+'<div class="ag-diff">'+fnx(renderRuns(diff(current(k),p.text),'both'),false)+'</div></div>')});
  var a=AGA[k];if(!cards.length){if(a){a.remove();delete AGA[k]}return}
  if(!a){a=document.createElement('div');a.className='cm-area ag-area';a.setAttribute('data-ak',k);an.c.insertBefore(a,AREA.get(an.c)||null);AGA[k]=a}
  setHTML(a,cards.join(''))}
function renderAllAg(){var ks={};Object.keys(doc.applied||{}).forEach(function(p){if(doc.applied[p].unit)ks[doc.applied[p].unit]=1});
  Object.keys(SUGG).forEach(function(k){ks[k]=1});Object.keys(AGA).forEach(function(k){ks[k]=1});Object.keys(ks).forEach(renderAg)}
function findSugg(pid){for(var k in SUGG)for(var i=0;i<SUGG[k].length;i++)if(SUGG[k][i].id===pid)return {k:k,i:i,p:SUGG[k][i]};return null}
/* ---- rejected changes (the x on a hunk, or a whole table or figure): doc.rejected {hunkId: {at, file, line, kind, where, old, new}};
   the browser copy (localStorage) stays as the backup and is merged into the doc once ---- */
var META={};(window.__pd&&window.__pd.meta||[]).forEach(function(h){META[h.id]=h});
function rejEntry(id){var h=META[id]||{};return {at:nowIso(),file:h.file||'',line:h.line||0,kind:h.kind||'',where:h.where||'',old:h.old==null?'':h.old,'new':h['new']==null?'':h['new']}}
document.addEventListener('pd-rej',function(e){var d=e.detail||{};doc.rejected=doc.rejected||{};
  act(function(){(d.ids||[]).forEach(function(id){if(d.on)doc.rejected[id]=doc.rejected[id]||rejEntry(id);else delete doc.rejected[id]});touch()})});
function syncRejected(){doc.rejected=doc.rejected||{};var P=window.__pd;if(!P||!P.set)return false;var local=P.rej(),ch=false;
  if(!doc.rejectedMerged){Object.keys(local).forEach(function(id){if(local[id]&&META[id]&&!doc.rejected[id]){doc.rejected[id]=rejEntry(id);ch=true}});
    doc.rejectedMerged=nowIso();ch=true}
  Object.keys(META).forEach(function(id){var on=!!doc.rejected[id];if(!!local[id]!==on)P.set(id,on)});
  return ch}
/* ---- migration of edits saved by older builds (ids hash the paragraph text, which changed with the formulas) ---- */
function fxPlain(s){return s.replace(/\\\([\s\S]*?\\\)|\\\[[\s\S]*?\\\]/g,function(t){return has(FX,t)?FX[t]:t.slice(2,-2)})}
function normT(s){return fxPlain(s||'').replace(/[\s  ≥≤±^]+/g,'')}
function sim(a,b){a=fxPlain(a||'').replace(/\s+/g,' ');b=fxPlain(b||'').replace(/\s+/g,' ');if(!a&&!b)return 1;
  var eq=0;diff(a,b).forEach(function(r){if(r[0]==='=')eq+=r[1].length});return 2*eq/(a.length+b.length)}
function keyText(x,isUnit){return x.old?x.old:(isUnit?x['new']:(x.proposed||''))}
function findUnit(e,taken){if(!e)return {};var id,u;
  /* a paragraph shown alone as an addition by an older build, now paired with its base text: same proposed text */
  if(!e.old&&e.proposed)for(id in U){u=U[id];if(u.file===e.file&&u.kind===e.kind&&u['new']===e.proposed&&!taken[id])return {id:id,how:'same proposed text'}}
  if(e.old==null)return {};var kt=keyText(e,false),no=normT(kt),best=null,bs=0,contained=false;
  for(id in U){u=U[id];if(u.file!==e.file||!!u.old!==!!e.old||taken[id])continue;
    if(normT(keyText(u,true))===no&&u.kind===e.kind)return {id:id,how:'same base text'+(e.old?'':' (new paragraph: same proposal)')}}
  for(id in U){u=U[id];if(u.file!==e.file||taken[id])continue;var nu=normT(keyText(u,true));
    if(no&&nu!==no&&nu.indexOf(no)>=0)contained=true;
    if((u.where||'')!==(e.where||'')||!!u.old!==!!e.old)continue;var s=sim(kt,keyText(u,true));if(s>bs){bs=s;best=id}}
  if(best&&bs>=0.85)return {id:best,how:'similar base text ('+bs.toFixed(3)+')'};
  return {contained:contained,best:bs}}
function rxq(s){return s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')}
function convertFx(text,u){var pairs=[],seen={};((u.old||'')+' '+(u['new']||'')).replace(/\\\([\s\S]*?\\\)|\\\[[\s\S]*?\\\]/g,function(t){
    if(!seen[t]&&has(FX,t)&&FX[t].length>=2&&FX[t]!==t){seen[t]=1;pairs.push([FX[t],t])}return t});
  if(!pairs.length)return text;pairs.sort(function(x,y){return y[0].length-x[0].length});
  var keep=[];var s=text.replace(/\\\([\s\S]*?\\\)|\\\[[\s\S]*?\\\]/g,function(t){keep.push(t);return String.fromCharCode(0xE800+keep.length-1)});
  pairs.forEach(function(p){s=s.replace(new RegExp('(^|[^A-Za-z0-9_])'+rxq(p[0])+'(?=$|[^A-Za-z0-9_])','g'),function(m,pre){
    keep.push(p[1]);return pre+String.fromCharCode(0xE800+keep.length-1)})});
  return s.replace(/[-]/g,function(ch){return keep[ch.charCodeAt(0)-0xE800]})}
function archive(d,item){for(var i=0;i<d.archived.length;i++)if(d.archived[i].id===item.id&&d.archived[i].reason===item.reason)return;
  item.archived=nowIso();d.archived.push(item)}
function migrate(d){var log=[],legacy=d.v!==2,taken={};
  d.units=d.units||{};d.comments=d.comments||{};d.archived=d.archived||[];
  Object.keys(d.units).forEach(function(k){if(U[k])taken[k]=1});
  Object.keys(d.units).forEach(function(k){var e=d.units[k];if(k.slice(0,2)==='t:')return;
    if(legacy&&e.text===''&&!e.deleted&&!e.discarded){e.discarded=true;e.fromDelete=true}  /* an old "" meant: keep the base text */
    if(U[k]&&!e.discarded&&e.text!==''&&e.text===U[k]['new']){archive(d,{id:k,newId:k,entry:e,reason:'the proposal now equals your text'});
      delete d.units[k];log.push({from:k,to:'archived',why:'proposal now equals the user text (same id)'});return}
    if(U[k]){var conv=false;if(e.discarded&&e.text!==U[k].old){e.text=U[k].old;conv=true}
      if(legacy||conv)log.push({from:k,to:k,why:'same id'+(e.discarded?'; kept original (discarded)':'')});return}
    var m=findUnit(e,taken);
    if(!m.id){
      if(e.discarded||e.text===''){if(!m.contained){archive(d,{id:k,entry:e,reason:'the proposal no longer changes this paragraph; the base text stands'});
          delete d.units[k];log.push({from:k,to:'archived',why:'no changed paragraph matches (best '+(m.best||0).toFixed(3)+')'})}
        else log.push({from:k,to:'orphan',why:'paragraph now part of a larger change'});return}
      log.push({from:k,to:'orphan',why:'no matching paragraph (best similarity '+(m.best||0).toFixed(3)+')'});return}
    var u=U[m.id],ne=entry(u,{});ne.updated=e.updated||ne.updated;ne.migratedFrom=k;
    if(e.discarded){ne.text=u.old;ne.discarded=true;if(e.fromDelete)ne.fromDelete=true}
    else if(e.text===''){ne.text='';ne.deleted=true}
    else{var t=convertFx(e.text,u);if(t!==e.text)ne.prevText=e.text;ne.text=t;
      if(t===u['new']){archive(d,{id:k,newId:m.id,entry:e,reason:'the proposal now equals your text'});delete d.units[k];
        log.push({from:k,to:'archived',why:'proposal now equals the user text ('+m.how+')'});return}
      if(t===u.old&&u.old)ne.discarded=true}
    taken[m.id]=1;delete d.units[k];d.units[m.id]=ne;log.push({from:k,to:m.id,why:m.how+(ne.prevText?'; formulas converted to LaTeX':'')+(ne.discarded?'; kept original (discarded)':'')})});
  Object.keys(d.comments).forEach(function(k){if(ANCH[k])return;var list=d.comments[k]||[],c0=list[0]||{},to=null,how='';
    if(k.slice(0,2)!=='h:'){var m=findUnit({file:c0.file,kind:c0.kind,where:c0.where,old:c0.old||''},{});if(m.id){to=m.id;how=m.how}}
    else{for(var a in ANCH)if(a.slice(0,2)==='h:'&&ANCH[a].where===c0.where&&ANCH[a].kind===c0.kind){to=a;how='same block title';break}}
    if(to){d.comments[to]=(d.comments[to]||[]).concat(list);delete d.comments[k];log.push({from:'comments '+k,to:to,why:how})}
    else log.push({from:'comments '+k,to:'orphan',why:'no matching paragraph or block'})});
  /* ids hash the base text, so a unit keeps its id when the proposal changes: its tick then asks for a new review */
  d.done=d.done||{};d.reviewed=d.reviewed||{};Object.keys(d.done).forEach(function(k){var e=d.done[k];
    if(U[k]&&e&&e.proposed!=null&&e.proposed!==U[k]['new']){delete d.done[k];delete d.reviewed[k];log.push({from:'done '+k,to:'dropped',why:'proposal changed: review again'})}});
  Object.keys(d.done).forEach(function(k){if(ANCH[k])return;var e=d.done[k]||{},to=null;
    if(k.slice(0,2)!=='h:'){var m=findUnit({file:e.file,kind:e.kind,where:e.where,old:e.old||'',proposed:e.proposed},{});if(m.id)to=m.id}
    else{for(var a in ANCH)if(a.slice(0,2)==='h:'&&ANCH[a].where===e.where&&ANCH[a].kind===e.kind){to=a;break}}
    /* a changed proposal must be reviewed again: a text mark moves only to a unit with the same proposed text (tables keep theirs) */
    if(to&&k.slice(0,2)!=='h:'&&!(U[to]&&e.proposed===U[to]['new']))to=null;
    if(to&&!d.done[to]){d.done[to]=e;if(d.reviewed[k])d.reviewed[to]=true}delete d.done[k];delete d.reviewed[k];log.push({from:'done '+k,to:to||'dropped',why:to?'re-keyed':'proposal changed: review again'})});
  d.v=2;
  var changed=log.some(function(x){return x.from!==x.to||/discarded|converted/.test(x.why)});
  window.__pdMigLog=(window.__pdMigLog||[]).concat(log);return changed}
/* ---- counts, and entries from an older build that match no paragraph here ---- */
var orph=null;
function counts(){var on=0,old=[];Object.keys(doc.units).forEach(function(id){if(R[id])on++;else if(id.slice(0,2)!=='t:')old.push(id)});
  var oc=Object.keys(doc.comments||{}).filter(function(k){return !ANCH[k]&&(doc.comments[k]||[]).length});
  var el=document.getElementById('ednum');if(el){el.textContent=on?on+' edited':'';el.setAttribute('data-tip',on?on+' paragraphs carry your edits':'')}
  var lg=document.querySelector('.legend'),me=lg&&lg.querySelector('.me-lg');
  if(lg&&on&&!me){me=document.createElement('span');me.className='me-lg';me.innerHTML='<ins class="me">your edits</ins> <del class="me">your deletions</del>';lg.appendChild(me)}
  else if(me&&!on)me.remove();
  var sec=document.getElementById('text');if(!sec)return;var ar=doc.archived||[];
  if(!old.length&&!oc.length&&!ar.length){if(orph){orph.remove();orph=null}return}
  if(!orph){orph=document.createElement('details');orph.className='orph';sec.insertBefore(orph,sec.firstChild)}
  var n=old.length+oc.length,wasOpen=orph.open;
  orph.innerHTML='<summary>'+(n?n+' saved item'+(n>1?'s':'')+' from an older build (kept in the edits file; the paragraph changed since)':
      ar.length+' older edit'+(ar.length>1?'s':'')+' no longer needed (archived in the edits file)')+'</summary><ul>'
    +old.map(function(id){var e=doc.units[id];return '<li><b>'+esc(e.where||e.kind||id)+'</b> ('+esc(e.file||'')+(e.line?':'+e.line:'')+'): '
      +(e.discarded?'<i>keep original</i>':e.text===''?'<i>deleted</i>':esc(e.text))+'</li>'}).join('')
    +oc.map(function(k){return (doc.comments[k]||[]).map(function(c){return '<li><b>Comment, '+esc(c.where||k)+'</b>: '+esc(c.text)+'</li>'}).join('')}).join('')
    +'</ul>'+(n&&ar.length?'<p class="arh">Archived, no longer needed</p>':'')
    +(ar.length?'<ul class="arl">'+ar.map(function(a){var e=a.entry||{};return '<li><b>'+esc(e.where||e.kind||a.id)+'</b>: '+esc(a.reason)
      +(e.text?'; your text: '+esc(e.text):'')+'</li>'}).join('')+'</ul>':'');
  orph.open=wasOpen;orph.classList.toggle('arch-only',!n);math(orph)}
/* ---- events ---- */
document.addEventListener('click',function(e){var t=e.target;if(!t.closest)return;
  var sb=t.closest('.seg-b');if(sb){var g=sb.getAttribute('data-g'),v=sb.getAttribute('data-v');
    if(g==='sort'){DS=v;try{localStorage.setItem('pd-ds:'+PD.key,DS)}catch(x){}}else{DK=v;try{localStorage.setItem('pd-dk:'+PD.key,DK)}catch(x){}}
    syncDoneList();renderClosed();renderResolved();return}
  var rv=t.closest('.rv-tick');if(rv){var rk=rv.getAttribute('data-rk');
    act(function(){doc.reviewed=doc.reviewed||{};
      if(isAuto(rk)&&!isDone(rk)){delete doc.reviewed[rk];restoreUnit(rk)}
      else if(isRv(rk)){delete doc.reviewed[rk];setDone(rk,false)}else{doc.reviewed[rk]=true;base.stamps=base.stamps||{};base.stamps['reviewed/'+rk]=nowIso()}touch()});
    if(isAuto(rk))refresh();syncDone();rv.setAttribute('aria-pressed',isRv(rk)?'true':'false');if(RVF)setTimeout(syncRv,350);else syncRv();return}
  var rm=t.closest('.rp-more');if(rm){var fu=rm.parentNode.querySelector('.rp-full');if(fu)fu.hidden=!fu.hidden;return}
  var ca=t.closest('.cm-add');if(ca){addComment(ca.getAttribute('data-k'));return}
  var ag=t.closest('.ag-x,.ag-apply,.ag-dismiss');if(ag){var pid=ag.closest('.ag').getAttribute('data-p');
    act(function(){doc.applied=doc.applied||{};
      if(ag.classList.contains('ag-x')){if(doc.applied[pid]){doc.applied[pid].noteDismissed=true}}
      else{var sg=findSugg(pid);if(sg){var p=sg.p;SUGG[sg.k].splice(sg.i,1);
        if(ag.classList.contains('ag-apply')){if(openId===sg.k)closeU(sg.k,false);setText(sg.k,p.text,{agentPatch:p.id,agentText:p.text});if(p.done)setDone(sg.k,true);
          doc.applied[pid]={at:nowIso(),how:'applied',by:'user',unit:sg.k,note:p.note||'',noteDismissed:true}}
        else doc.applied[pid]={at:nowIso(),how:'dismissed',unit:sg.k,note:p.note||'',noteDismissed:true}}}
      touch()});
    var au=(doc.applied[pid]||{}).unit;if(au){render(au);renderAg(au)}syncDone();return}
  var cd=t.closest('.cm-del');if(cd){var f=cmFind(cd);if(f){act(function(){cmRemove(f);touch()});flush()}return}
  var rb=t.closest('.rs-reopen');if(rb){var bc=RSP.__blocks[+rb.closest('.rs-b').getAttribute('data-bi')];
    if(bc){act(function(){doc.reviewed=doc.reviewed||{};keysIn(bc).forEach(function(k){delete doc.reviewed[k];setDone(k,false);if(isAuto(k))restoreUnit(k)});touch()});
      syncDone();refresh();flush()}return}
  var cp=t.closest('.cm-pri');if(cp){var fp=cmFind(cp);if(fp){act(function(){if(fp.c.priority)delete fp.c.priority;else fp.c.priority=true;fp.c.updated=fp.c.userAt=nowIso();touch()});renderAllCm();flush()}return}
  var cr=t.closest('.cm-res,.cm-reopen');if(cr){var fr=cmFind(cr);if(fr){act(function(){if(cr.classList.contains('cm-res'))fr.c.resolved=nowIso();else{delete fr.c.resolved;fr.c.userAt=nowIso();delete fr.c[OLD_AT]}fr.c.updated=nowIso();touch()});
    renderAllCm();flush()}return}
  var rp=t.closest('.cm-reply');if(rp){var card=rp.closest('.cm'),ta0=card.querySelector('.rp-t');
    if(!ta0){ta0=document.createElement('textarea');ta0.className='rp-t';ta0.rows=1;ta0.placeholder='Reply (Enter to send)';ta0.setAttribute('aria-label','Reply');card.appendChild(ta0)}ta0.focus();return}
  var cv=t.closest('.cm-v');if(cv&&!cv.closest('.cl,.pr')&&!t.closest('a')){cmEdit(cv);return}
  var btn=t.closest('.eu-bar .eu-btn');
  var hostOpen=openId?(openSide==='l'?L[openId]:R[openId]):null;
  if(openId&&!t.closest('header.top')&&!(hostOpen.contains(t)||BAR[openId].contains(t))){var c0=null;
    var rr=t.closest('.eu-r[data-e],.eu-l[data-e]');if(rr&&!btn)c0=caretFrom(e);closeU(openId,false);
    if(rr&&!btn&&!t.closest('button,a')&&R[rr.getAttribute('data-e')]){openU(rr.getAttribute('data-e'),c0,rr.classList.contains('eu-l')?'l':'r');return}}
  if(btn){var id=btn.closest('.eu-bar').getAttribute('data-e'),u=U[id];
    if(btn.classList.contains('eu-cm'))addComment(id);
    else if(btn.classList.contains('eu-keep')){if(openId===id)closeU(id,false);
      act(function(){var pv=doc.units[id],ag=pv&&pv.agentText!=null;doc.units[id]=entry(u,{text:u.old,discarded:true,agentText:ag?pv.agentText:undefined,agentPatch:ag?pv.agentPatch:undefined});touch()});
      render(id);flush();var rb=BAR[id].querySelector('.eu-rev');if(rb)rb.focus()}
    else if(btn.classList.contains('eu-rev')){if(openId===id)closeU(id,false);act(function(){restoreUnit(id);touch()});
      render(id);counts();flush();var kb=BAR[id].querySelector('.eu-keep');if(kb&&!kb.hidden)kb.focus()}
    return}
  var r=t.closest('.eu-r[data-e],.eu-l[data-e]');if(!r)return;var rid=r.getAttribute('data-e');if(!U[rid]||!R[rid])return;
  var side=r.classList.contains('eu-l')?'l':'r';if(rid===openId&&side===openSide)return;
  if(t.closest('button,a,.hk-x,.hk-undo,summary'))return;
  var sel=window.getSelection&&window.getSelection();if(sel&&!sel.isCollapsed&&r.contains(sel.anchorNode))return;
  openU(rid,caretFrom(e),side)});
document.addEventListener('keydown',function(e){if(e.key==='Escape'&&openId){e.preventDefault();closeU(openId,true)}});
/* ---- load: the disk copy is the state; changes this browser had not saved yet (localStorage) are replayed on it;
   a browser copy written by a page from before 2026-12-02 (a whole document) goes to the server, which merges it ---- */
Object.keys(R).forEach(mkBar);
var local=null;try{local=JSON.parse(localStorage.getItem(EK)||'null')}catch(e){local=null}
var unsaved=local&&local.v===3&&local.changes&&Object.keys(local.changes).length?local:null;
var oldCopy=local&&local.units&&typeof local.units==='object'?local:null;
if(location.protocol==='file:'){if(unsaved)doc=withChanges(doc,unsaved.changes);else if(oldCopy)doc=withChanges(oldCopy,{});migrate(doc)}
function renderAll(){Object.keys(R).forEach(function(id){if(id!==openId)render(id)});renderTbl();renderAllCm();renderAllAg();syncDone();counts();syncRv()}
renderAll();
function afterDisk(){var ch=syncRejected();
  fetch(AFILE,{cache:'no-store'}).then(function(r){return r.ok?r.text():null}).catch(function(){return null})
    .then(function(tx){var A=null;if(tx){aSig=tx;try{A=JSON.parse(tx)}catch(e){}}if(processAgent(A))ch=true;if(!openId)renderAll();if(ch)touch()})}
function mergeOld(disk){if(!oldCopy)return disk;
  return fetch(FILE,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(oldCopy),cache:'no-store'})
    .then(function(r){return r.json()}).then(function(j){return j&&j.ok&&j.doc?j.doc:disk})}
if(location.protocol==='file:'){if(Object.keys(doc.units).length)offline()}
else fetch(FILE,{cache:'no-store'}).then(function(r){if(r.status===404)return null;if(!r.ok)throw new Error('load');return r.json()})
  .then(mergeOld)
  .then(function(disk){base=disk&&typeof disk==='object'?disk:{};doc=withChanges(base,{});var ch=migrate(doc);
    if(unsaved){doc=withChanges(doc,unsaved.changes);lastT=unsaved.t||nowIso();ch=true}else if(ch)lastT=nowIso();
    loaded=true;renderAll();writeLocal();
    if(ch){dirty=true;flush()}else if(doc.updated)status('ok','Saved to disk '+hms(doc.updated),doc.updated);
    afterDisk()})
  .catch(function(){if(Object.keys(doc.units).length)offline()});
window.__pdEdits=function(){return doc};
window.__pdEditUnits={U:U,R:R,L:L,open:openU,close:closeU,diff:diff,baseline:baseline,migrate:migrate,addComment:addComment};
})();
