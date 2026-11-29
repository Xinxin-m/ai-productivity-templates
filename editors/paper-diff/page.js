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
(function(){var PAGES=[].map.call(document.querySelectorAll('.panel-tab'),function(p){return p.id});
var menus=[].slice.call(document.querySelectorAll('details.menu'));if(!menus.length)return;
function hdr(){var t=document.querySelector('header.top');var h=t?t.offsetHeight:0;
  document.documentElement.style.setProperty('--hdr',h+'px');return h}
function pageOf(el){var p=el&&el.closest?el.closest('.panel-tab'):null;return p&&PAGES.indexOf(p.id)>=0?p.id:null}
function show(id){if(PAGES.indexOf(id)<0||!document.getElementById(id))id=PAGES[0];
  [].forEach.call(document.querySelectorAll('.panel-tab'),function(p){p.classList.toggle('on',p.id===id)});
  menus.forEach(function(m){var on=m.getAttribute('data-page')===id;m.classList.toggle('cur',on);
    var s=m.querySelector('summary');if(s){if(on)s.setAttribute('aria-current','page');else s.removeAttribute('aria-current')}});
  try{localStorage.setItem('pd-tab:'+PD.key,id)}catch(e){}return id}
function scrollToEl(el){var off=hdr()+8;var d=el.closest&&el.closest('.diff');
  if(d&&el!==d){var ch=d.querySelector('.colhead');if(ch&&ch.offsetHeight)off+=ch.offsetHeight}
  window.scrollTo(0,Math.max(0,el.getBoundingClientRect().top+window.pageYOffset-off))}
function jump(target,push){var el=target?document.getElementById(target):null;
  var isPage=PAGES.indexOf(target)>=0;var pg=isPage?target:pageOf(el);var shown=show(pg||PAGES[0]);
  if(push){try{history.replaceState(null,'','#'+(el?target:shown))}catch(e){}}
  if(el&&!isPage){scrollToEl(el);requestAnimationFrame(function(){scrollToEl(el)})}
  else{window.scrollTo(0,0);setTimeout(function(){window.scrollTo(0,0)},0)}}
function closeAll(except){menus.forEach(function(m){if(m!==except&&m.open)m.open=false})}
menus.forEach(function(m){m.addEventListener('toggle',function(){if(m.open)closeAll(m)})});
document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[data-jump]');
  if(a){e.preventDefault();closeAll(null);jump(a.getAttribute('data-jump'),true);return}
  menus.forEach(function(m){if(m.open&&!m.contains(e.target))m.open=false})});
document.addEventListener('keydown',function(e){if(e.key!=='Escape')return;var o=menus.filter(function(m){return m.open});
  if(!o.length)return;o.forEach(function(m){m.open=false});var s=o[0].querySelector('summary');if(s)s.focus()});
window.addEventListener('resize',hdr);
window.addEventListener('hashchange',function(){var x=location.hash.slice(1);if(x&&document.getElementById(x))jump(x,false)});
hdr();
var h=decodeURIComponent((location.hash||'').slice(1)),s=null;try{s=localStorage.getItem('pd-tab:'+PD.key)}catch(e){}
if(h&&document.getElementById(h)){jump(h,false);if(PAGES.indexOf(h)<0)setTimeout(function(){jump(h,false)},60);
  else setTimeout(function(){window.scrollTo(0,0)},0)}
else{var el=s?document.getElementById(s):null;show(PAGES.indexOf(s)>=0?s:(pageOf(el)||PAGES[0]));setTimeout(function(){window.scrollTo(0,0)},0)}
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
/* Display of source markup (raw only in the editor): \footnote{X} in the reader's text becomes a superscript marker with the
   note in a small line below the paragraph; emphasis, citations, references, links and LaTeX quotes and dashes render
   lightly. Formulas are left to KaTeX. Every rule matches inside one token of TOKRE, so a diff never splits it. */
var FNRE=/\\footnote\{((?:[^{}]|\{[^{}]*\})*)\}/g;
var MD=PD.fmt==='md';
var PRETTY=[[/\\(?:emph|textit)\{([^{}]*)\}/g,'<i>$1</i>'],[/\\textbf\{([^{}]*)\}/g,'<b>$1</b>'],[/\\texttt\{([^{}]*)\}/g,'<code>$1</code>'],
  [/\\(?:cite[pt]?|citeauthor|citeyear|parencite|textcite)\*?(?:\[[^\]]*\])*\{([^{}]*)\}/g,'<span class="ref">[$1]</span>'],
  [/\\(?:ref|eqref|[cC]ref|autoref|pageref)\{([^{}]*)\}/g,'<span class="ref">$1</span>'],[/\\url\{([^{}]*)\}/g,'$1'],[/\\label\{[^{}]*\}/g,''],
  [/\[\^(\w+)\]/g,'<sup class="fn">$1</sup>']].concat(MD?[[/\*\*(?=\S)([^*\n]+?)(?<=\S)\*\*/g,'<b>$1</b>'],
  [/\[([^\]\n]+)\]\(([^)\s]+)\)/g,'<span class="lnk" title="$2">$1</span>']]:
  [[/\\%/g,'%'],[/\\&amp;/g,'&amp;'],[/\\\$/g,'$'],[/\\([#_])/g,'$1'],[/~/g,'\u00a0'],[/``/g,'\u201c'],[/''/g,'\u201d'],[/---/g,'\u2014'],[/--/g,'\u2013']]);
var SKIP=MD?/(\\\([\s\S]*?\\\)|\\\[[\s\S]*?\\\]|`[^`\n]+`)/:/(\\\([\s\S]*?\\\)|\\\[[\s\S]*?\\\])/;
function pretty(h){return h.split(SKIP).map(function(x,i){if(i%2)return x[0]==='`'?'<code>'+x.slice(1,-1)+'</code>':x;
  PRETTY.forEach(function(r){x=x.replace(r[0],r[1])});return x}).join('')}
function fnx(h,notes,raw){var list=[];if(!raw)h=pretty(h);h=h.replace(FNRE,function(m,x){list.push(x);
    return '<sup class="fnx" title="Footnote: '+x.replace(/<[^>]*>/g,'').replace(/"/g,'&quot;')+'">'+(notes?list.length:'fn')+'</sup>'});
  if(notes&&list.length)h+='<span class="fnx-notes">'+list.map(function(x,i){return '<span class="fnx-n"><sup>'+(i+1)+'</sup>'+x+'</span>'}).join('')+'</span>';
  return h}
function ibtn(cls,ic,label){return '<button type="button" class="eu-btn '+cls+'" aria-label="'+esc(label)+'" title="'+esc(label)+'">'+(IC[ic]||'')+'</button>'}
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
  if(before&&after)return esc(t.slice(0,ws[KEEP-1][1]))+' … '+esc(t.slice(ws[ws.length-KEEP][0]));
  if(after)return '… '+esc(t.slice(ws[ws.length-KEEP][0]));
  return esc(t.slice(0,ws[KEEP-1][1]))+' …'}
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
  b.innerHTML=ibtn('eu-edit','pencil','Edit the '+PD.new+' text')+ibtn('eu-done','check','Done (Esc)')
    +ibtn('eu-dn','done','Mark finished')+ibtn('eu-keep','undo','Keep the '+PD.old+' text (discard this change)')+ibtn('eu-cm','comment','Add a comment')
    +ibtn('eu-del','trash','Delete this paragraph from the '+PD.new+' text')+ibtn('eu-rev','eraser','Back to the '+PD.new+' text (remove your edit)');
  host.insertBefore(b,host.firstChild);BAR[id]=b}
function syncBar(id){var b=BAR[id];if(!b)return;var ed=edited(id),op=openId===id,disc=isDisc(id),dl=isDel(id),u=U[id];
  b.querySelector('.eu-edit').hidden=op;b.querySelector('.eu-done').hidden=!op;
  b.querySelector('.eu-keep').hidden=op||disc||!u.old;b.querySelector('.eu-del').hidden=op||dl;
  b.querySelector('.eu-rev').hidden=!ed;b.classList.toggle('on',op);
  var dn=b.querySelector('.eu-dn'),isd=isDone(id);dn.hidden=op;dn.setAttribute('aria-pressed',isd?'true':'false');
  dn.title=isd?'Finished; click to reopen':'Mark finished';dn.setAttribute('aria-label',dn.title);
  R[id].classList.toggle('edited',ed);R[id].classList.toggle('disc',disc);if(L[id])L[id].classList.toggle('disc',disc)}
/* ---- the rendered text of a unit. Her text stays source (doc.units[id].text). On screen it is drawn from segments:
   plain words, numbers and spaces as they are, everything else (formulas, \cmd{..}, escapes, quotes, dashes, line breaks)
   as one locked segment. Green: the proposal's (or an applied agent patch's) insertions; pink: the reader's; pink struck: words
   of the proposal the reader deleted. ---- */
var SEGRE=MD?/\\\([\s\S]*?\\\)|\\\[[\s\S]*?\\\]|\\[A-Za-z]+\*?(?:\[[^\]]*\])*\{(?:[^{}]|\{[^{}]*\})*\}|\[\^\w+\]|\*\*(?=\S)[^*\n]+?(?<=\S)\*\*|`[^`\n]+`|\[[^\]\n]+\]\([^)\s]+\)|[ \t]*\n\s*|[ \t]+|[A-Za-z]+|\d[\d,.]*%?|[\s\S]/gu
  :/\\\([\s\S]*?\\\)|\\\[[\s\S]*?\\\]|\\[A-Za-z]+\*?(?:\[[^\]]*\])*\{(?:[^{}]|\{[^{}]*\})*\}|\[\^\w+\]|\\[A-Za-z]+\*?|\\[^A-Za-z]|\$[^$\n]+\$|~|``|''|---|--|[ \t]*\n\s*|[ \t]+|[A-Za-z]+|\d[\d,.]*|[\s\S]/gu;
var SPECIAL=MD?/\n/:/[\\$%&#^_{}~\n]/;
function segs(s){var out=[],m;SEGRE.lastIndex=0;while((m=SEGRE.exec(s)))out.push({t:m[0],s:m.index});return out}
function isPlain(t){return /^(?:[ \t]+|[A-Za-z]+|\d[\d,.]*)$/.test(t)||(Array.from(t).length===1&&!SPECIAL.test(t))}
/* text the reader types, as source */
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
/* items of the reader's text S against the reference (proposal or agent text) and the base: {c: ''|'pi'|'hi'|'hd', x: segment, at} */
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
    if(w.length>MAXW&&(before||after))out=out.concat(before?run.slice(0,w[KEEP-1]+1):[],[{c:'gap'}],after?run.slice(w[w.length-KEEP]):[]);
    else out=out.concat(run);
    i=j}
  return out}
function drawItems(items){var html='',i=0,j;
  function sp(s,t){return '<span data-s="'+s+'">'+esc(t)+'</span>'}
  while(i<items.length){var c=items[i].c;for(j=i;j<items.length&&items[j].c===c;j++);
    var part=items.slice(i,j),inner='',buf='',bs=0;
    if(c==='gap')inner=' … ';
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
  if(openId===id){syncBar(id);return}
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
/* the reader's text read back from the page, for input the editor did not handle itself (IME composition) */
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
function closeU(id,refocus){if(openId!==id)return;var h=ED.host;openId=null;openSide=null;ED=null;
  ['contenteditable','role','aria-multiline','aria-label','spellcheck'].forEach(function(a){h.removeAttribute(a)});
  if(h===L[id]){setHTML(h,snapL[id]);syncRej(h);h.classList.remove('open')}
  render(id);
  if(refocus){var b=BAR[id]&&BAR[id].querySelector('.eu-edit');if(b)b.focus()}flush()}
/* ---- the edits document ---- */
function entry(u,extra){var o={file:u.file,line:u.line,where:u.where||'',kind:u.kind,old:u.old,proposed:u['new'],updated:nowIso()};
  for(var k in extra)if(extra[k]!==undefined)o[k]=extra[k];return o}
function setText(id,text,extra){var u=U[id],prev=doc.units[id];
  if(text===u['new']||(text!==''&&text===baseline(u))){if(!edited(id))return false;delete doc.units[id];return true}
  if(text===u.old&&u.old!=='')doc.units[id]=entry(u,{text:u.old,discarded:true});
  else doc.units[id]=entry(u,{text:text,deleted:text===''?true:undefined});
  if(prev&&prev.agentText!=null&&!extra)doc.units[id].agentText=prev.agentText;
  if(extra)for(var k in extra)doc.units[id][k]=extra[k];return true}
function setEdit(id,text){if(setText(id,text)){touch();syncBar(id)}}
function touch(){doc.updated=nowIso();doc.page=PAGE;doc.v=2;writeLocal();counts();schedule()}
function writeLocal(){try{localStorage.setItem(EK,JSON.stringify(doc))}catch(e){}}
var st=document.getElementById('save');
function status(kind,msg,iso){if(!st)return;st.className='st-'+kind;st.title=msg;st.setAttribute('aria-label',msg);
  st.innerHTML=(IC[kind==='ok'?'saved':kind==='off'?'offline':'saving']||'')
    +(kind==='ok'?'<span>'+hm(iso)+'</span>':kind==='off'?'<span>not on disk</span>':'')}
function offline(){status('off','Not saved to disk (server offline); kept in this browser')}
var timer=null,dirty=false,busy=false,again=false;
function schedule(){dirty=true;status('busy','Saving…');clearTimeout(timer);timer=setTimeout(flush,600)}
function flush(){clearTimeout(timer);timer=null;if(!dirty)return;if(busy){again=true;return}
  dirty=false;busy=true;var body=JSON.stringify(doc,null,1);
  if(location.protocol==='file:'){busy=false;offline();return}
  fetch(FILE,{method:'PUT',headers:{'Content-Type':'application/json'},body:body,cache:'no-store'})
    .then(function(r){return r.json().then(function(j){if(!r.ok||!j||!j.ok)throw new Error('save');status('ok','Saved to disk '+hms())})})
    .catch(function(){dirty=true;offline()})
    .then(function(){busy=false;if(again){again=false;flush()}})}
function flushNow(){if(!dirty||location.protocol==='file:')return;clearTimeout(timer);dirty=false;
  try{fetch(FILE,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(doc),keepalive:true,cache:'no-store'})
    .catch(function(){})}catch(e){}}
document.addEventListener('visibilitychange',function(){if(document.visibilityState==='hidden')flushNow()});
window.addEventListener('pagehide',flushNow);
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
  b.innerHTML=ibtn('eu-dn','done','Mark finished')+ibtn('eu-cm','comment','Add a comment');host.insertBefore(b,host.firstChild);BAR[id]=b});
[].forEach.call(document.querySelectorAll('.blk[data-h]'),function(el){var k='h:'+el.getAttribute('data-h'),w=el.querySelector('.where');
  var sec=el.closest('.tabsec'),h2=sec&&sec.querySelector('h2');
  var where=h2?h2.textContent.trim():(w&&w.firstChild&&w.firstChild.nodeType===3?w.firstChild.textContent.trim():'');
  var kind=el.classList.contains('gridblk')||el.querySelector('table')?'table':'figure';
  ANCH[k]={c:el,file:'',kind:kind,where:where,old:'',label:KLAB[kind]};
  if(w){var s=document.createElement('span');s.innerHTML=ibtn('dn-tog','done','Mark finished')+ibtn('cm-add','comment','Add a comment');
    [].slice.call(s.children).forEach(function(b){b.setAttribute('data-k',k);w.appendChild(b)})}});
var NIN=new Map();Object.keys(ANCH).forEach(function(k){var c=ANCH[k].c;NIN.set(c,(NIN.get(c)||0)+1)});
function cmCard(k,c){var an=ANCH[k],lab=an&&NIN.get(an.c)>1?an.label:'';
  return '<div class="cm" data-c="'+esc(c.id)+'"><div class="cm-head">'+(IC.comment||'')
    +(lab?'<span class="cm-lab">'+esc(lab)+'</span>':'')+'<time datetime="'+esc(c.created)+'" title="Last change '+esc(stamp(c.updated||c.created))+'">'
    +esc(stamp(c.created))+'</time>'+ibtn('cm-del','trash','Delete this comment')+'</div>'
    +'<textarea class="cm-t" rows="'+Math.max(1,(c.text.match(/\n/g)||[]).length+1)+'" aria-label="Comment" placeholder="Write a comment">'+esc(c.text)+'</textarea></div>'}
function fit(ta){if(!ta)return;ta.style.height='auto';if(ta.scrollHeight)ta.style.height=ta.scrollHeight+'px'}
function renderCm(k){var an=ANCH[k];if(!an)return;var list=doc.comments[k]||[],a=AREA[k];
  if(!list.length){if(a){a.remove();delete AREA[k]}return}
  if(!a){a=document.createElement('div');a.className='cm-area';a.setAttribute('data-k',k);an.c.appendChild(a);AREA[k]=a}
  a.innerHTML=list.map(function(c){return cmCard(k,c)}).join('');
  [].forEach.call(a.querySelectorAll('.cm-t'),fit)}
function renderAllCm(){Object.keys(AREA).forEach(function(k){if(!(doc.comments[k]||[]).length){AREA[k].remove();delete AREA[k]}});
  Object.keys(doc.comments).forEach(renderCm)}
function cmFind(el){var card=el.closest('.cm'),area=el.closest('.cm-area');if(!card||!area)return null;
  var k=area.getAttribute('data-k'),list=doc.comments[k]||[],id=card.getAttribute('data-c');
  for(var i=0;i<list.length;i++)if(list[i].id===id)return {k:k,i:i,c:list[i],list:list};return null}
function cmRemove(f){f.list.splice(f.i,1);if(!f.list.length)delete doc.comments[f.k];renderCm(f.k)}
function addComment(k){var an=ANCH[k];if(!an)return;var t=nowIso();
  var c={id:'c'+Date.now().toString(36)+Math.random().toString(36).slice(2,6),text:'',created:t,updated:t,
    file:an.file,kind:an.kind,where:an.where};if(an.old)c.old=an.old;
  (doc.comments[k]=doc.comments[k]||[]).push(c);renderCm(k);
  var ta=AREA[k]&&AREA[k].querySelector('.cm[data-c="'+c.id+'"] .cm-t');if(ta){ta.focus();ta.scrollIntoView({block:'nearest'})}}
document.addEventListener('input',function(e){var ta=e.target;if(!ta.classList||!ta.classList.contains('cm-t'))return;
  var f=cmFind(ta);if(!f)return;f.c.text=ta.value;f.c.updated=nowIso();fit(ta);touch()});
document.addEventListener('focusout',function(e){var ta=e.target;if(!ta.classList||!ta.classList.contains('cm-t'))return;
  var f=cmFind(ta);if(f&&!f.c.text.trim()){var had=f.c.updated!==f.c.created;cmRemove(f);if(had)touch()}else flush()});
/* ---- done marks: doc.done {key: {at, file, kind, where, old}}; a green check at the block's top-right, always shown ---- */
function doneEntry(k){var an=ANCH[k]||{},o={at:nowIso(),file:an.file||'',kind:an.kind||'',where:an.where||''};if(an.old)o.old=an.old;
  if(U[k])o.proposed=U[k]['new'];return o}
function setDone(k,on){doc.done=doc.done||{};if(on){if(!doc.done[k])doc.done[k]=doneEntry(k)}else delete doc.done[k]}
var CONT=[];Object.keys(ANCH).forEach(function(k){var c=ANCH[k].c;if(CONT.indexOf(c)<0)CONT.push(c)});
function keysIn(c){return Object.keys(ANCH).filter(function(k){return ANCH[k].c===c})}
function syncDone(){CONT.forEach(function(c){var ks=keysIn(c),nd=ks.filter(isDone).length,all=nd===ks.length&&nd>0;
    c.classList.toggle('is-done',all);var bd=c.__dn;
    if(!nd){if(bd){bd.remove();c.__dn=null}}
    else{if(!bd){bd=document.createElement('button');bd.type='button';bd.className='dn-badge';var w=c.querySelector(':scope>.where');
        if(w)w.appendChild(bd);else{c.classList.add('dn-abs');c.appendChild(bd)}c.__dn=bd}
      bd.classList.toggle('part',!all);bd.innerHTML=(IC.done||'')+(all?'':'<span>'+nd+'/'+ks.length+'</span>');
      bd.title=all?'Finished; click to reopen':nd+' of '+ks.length+' parts finished';bd.setAttribute('aria-label',bd.title)}
    ks.forEach(function(k){if(k.slice(0,2)==='h:'){var t=c.querySelector(':scope>.where .dn-tog');if(t)t.hidden=isDone(k)}})});
  Object.keys(BAR).forEach(function(id){var dn=BAR[id].querySelector('.eu-dn');if(dn){var d=isDone(id);dn.setAttribute('aria-pressed',d?'true':'false');
    dn.title=d?'Finished; click to reopen':'Mark finished';dn.setAttribute('aria-label',dn.title)}});
  syncMenus()}
function menuCnt(a,d,n){var c=a.querySelector('.cnt');if(!c)return;if(!c.hasAttribute('data-n'))c.setAttribute('data-n',c.textContent);
  var base=c.getAttribute('data-n');c.textContent=d?d+'/'+n:base;c.classList.toggle('dn-part',d>0&&d<n);c.classList.toggle('dn-all',d>0&&d===n);
  c.title=d?d+' of '+n+' finished':''}
function menuIc(a,on){var i=a.querySelector('.dn-ic');if(on&&!i){i=document.createElement('span');i.className='dn-ic';i.innerHTML=IC.done||'';a.appendChild(i)}
  else if(!on&&i)i.remove()}
function syncMenus(){
  [].forEach.call(document.querySelectorAll('details.menu'),function(m){var panel=document.getElementById(m.getAttribute('data-page'));if(!panel)return;
    var all=panel.querySelectorAll('.change'),N=all.length,D=[].filter.call(all,function(x){return x.classList.contains('is-done')}).length;
    [].forEach.call(m.querySelectorAll('.mlist a[data-jump^="sec-"]'),function(a){var h=document.getElementById(a.getAttribute('data-jump'));
      var d=h&&h.nextElementSibling;if(!d)return;var ch=d.querySelectorAll('.change'),n=ch.length,k=[].filter.call(ch,function(x){return x.classList.contains('is-done')}).length;
      menuCnt(a,k,n)});
    menuCnt(m.querySelector('summary'),D,N)})}
/* ---- review ticks: doc.reviewed {key: true} (key = unit id or 'h:' + block id); gray by default, green when ticked.
   The header filter (#rvf) hides fully ticked blocks and headings left empty; its on/off state is per browser. ---- */
var RVB={},RVF=false;try{RVF=localStorage.getItem('pd-rvf:'+PD.key)==='1'}catch(e){}
/* one control: the tick is the finished mark; older 'Mark finished' marks (doc.done) also show green */
function isRv(k){return !!((doc.reviewed&&doc.reviewed[k])||isDone(k))}
function rvBtn(k){var b=document.createElement('button');b.type='button';b.className='rv-tick';b.setAttribute('data-rk',k);
  b.innerHTML=IC.check||'';RVB[k]=b;return b}
Object.keys(ANCH).forEach(function(k){var host=null,b=rvBtn(k);
  if(k.slice(0,2)==='h:'){var c=ANCH[k].c,w=c.querySelector(':scope>.where'),sn=c.querySelector(':scope>.side.new');
    if(sn){host=sn.querySelector('p,div')||sn}else if(w){w.insertBefore(b,w.firstChild);return}else host=c}
  else host=(R[k]||L[k]).parentNode;
  if(!host.closest('.side'))b.classList.add('rv-in');host.classList.add('rv-host');host.insertBefore(b,host.firstChild)});
function syncRv(){var n=0;
  Object.keys(RVB).forEach(function(k){var on=isRv(k),b=RVB[k];if(!on)n++;b.setAttribute('aria-pressed',on?'true':'false');
    var w=(ANCH[k]&&ANCH[k].where)||'';b.title=(on?'Reviewed; click to mark not reviewed':'Not reviewed; click to tick')+(w?' ('+w+')':'');
    b.setAttribute('aria-label',b.title)});
  CONT.forEach(function(c){var ks=keysIn(c).filter(function(k){return RVB[k]});c.classList.toggle('rv-hide',RVF&&ks.length>0&&ks.every(isRv))});
  [].forEach.call(document.querySelectorAll('.diff'),function(d){var ch=[].slice.call(d.querySelectorAll(':scope>.change,:scope>.tnotes'));
    var empty=RVF&&ch.length>0&&ch.every(function(x){return x.classList.contains('rv-hide')});d.classList.toggle('rv-hide',empty);
    var th=d.previousElementSibling;if(th&&th.classList.contains('topichead'))th.classList.toggle('rv-hide',empty)});
  [].forEach.call(document.querySelectorAll('.tabsec'),function(s){var cs=CONT.filter(function(c){return c!==s&&s.contains(c)});
    s.classList.toggle('rv-hide',RVF&&cs.length>0&&cs.every(function(c){return c.classList.contains('rv-hide')})&&
      keysIn(s).every(function(k){return !RVB[k]||isRv(k)}))});
  var f=document.getElementById('rvf');if(f){f.setAttribute('aria-pressed',RVF?'true':'false');
    f.title=(RVF?'Showing only blocks not yet reviewed; click to show all':'Show only blocks not yet reviewed')+' ('+n+' of '+Object.keys(RVB).length+' not reviewed)';
    f.setAttribute('aria-label',f.title);var nn=document.getElementById('rvn');if(nn)nn.textContent=n}}
var rvf=document.getElementById('rvf');if(rvf)rvf.addEventListener('click',function(){RVF=!RVF;
  try{localStorage.setItem('pd-rvf:'+PD.key,RVF?'1':'0')}catch(e){}syncRv()});
/* ---- agent patches (<page>.agent.json): each applied once, recorded in doc.applied {patchId: {at, how, unit, note}} ---- */
function resolveKey(k){if(!k)return null;if(ANCH[k])return k;
  for(var id in doc.units)if(doc.units[id].migratedFrom===k&&ANCH[id])return id;return null}
function processAgent(A){var P=(A&&A.patches)||[],ch=false;doc.applied=doc.applied||{};doc.done=doc.done||{};SUGG={};
  P.forEach(function(p){if(!p||!p.id)return;var rec=doc.applied[p.id];
    if(p.done_ids){if(rec)return;var n=0;p.done_ids.forEach(function(k){var kk=resolveKey(k);if(kk&&!isDone(kk)){setDone(kk,true);n++}});
      doc.applied[p.id]={at:nowIso(),how:'done marks',n:n};ch=true;return}
    var uid=resolveKey(p.unit);if(!uid||!U[uid]){if(!rec)console.log('[paper-diff] agent patch '+p.id+': unit '+p.unit+' not on this page');return}
    var cur=current(uid);
    /* mode "note": a note card only; mode "suggest": never applied automatically, always a card until Apply or Dismiss */
    if(p.mode==='note'){if(!rec){doc.applied[p.id]={at:nowIso(),how:'note',unit:uid,note:p.note||''};ch=true}return}
    if(p.mode==='suggest'){if(!rec&&cur!==p.text)(SUGG[uid]=SUGG[uid]||[]).push(p);return}
    if(rec){/* a stale tab wrote the old text back: put the applied text back */
      if(rec.how==='applied'&&p.expect!==p.text&&cur===p.expect){setText(uid,p.text,{agentPatch:p.id,agentText:p.text});ch=true}
      return}
    if(cur===p.text){doc.applied[p.id]={at:nowIso(),how:'already',unit:uid,note:p.note||''};if(p.done)setDone(uid,true);ch=true}
    else if(cur===p.expect){setText(uid,p.text,{agentPatch:p.id,agentText:p.text});if(p.done)setDone(uid,true);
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
  if(!a){a=document.createElement('div');a.className='cm-area ag-area';a.setAttribute('data-ak',k);an.c.insertBefore(a,AREA[k]||null);AGA[k]=a}
  setHTML(a,cards.join(''))}
function renderAllAg(){var ks={};Object.keys(doc.applied||{}).forEach(function(p){if(doc.applied[p].unit)ks[doc.applied[p].unit]=1});
  Object.keys(SUGG).forEach(function(k){ks[k]=1});Object.keys(AGA).forEach(function(k){ks[k]=1});Object.keys(ks).forEach(renderAg)}
function findSugg(pid){for(var k in SUGG)for(var i=0;i<SUGG[k].length;i++)if(SUGG[k][i].id===pid)return {k:k,i:i,p:SUGG[k][i]};return null}
/* ---- rejected changes (the x on a hunk, or a whole table or figure): doc.rejected {hunkId: {at, file, line, kind, where, old, new}};
   the browser copy (localStorage) stays as the backup and is merged into the doc once ---- */
var META={};(window.__pd&&window.__pd.meta||[]).forEach(function(h){META[h.id]=h});
function rejEntry(id){var h=META[id]||{};return {at:nowIso(),file:h.file||'',line:h.line||0,kind:h.kind||'',where:h.where||'',old:h.old==null?'':h.old,'new':h['new']==null?'':h['new']}}
document.addEventListener('pd-rej',function(e){var d=e.detail||{};doc.rejected=doc.rejected||{};
  (d.ids||[]).forEach(function(id){if(d.on)doc.rejected[id]=doc.rejected[id]||rejEntry(id);else delete doc.rejected[id]});touch()});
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
function findUnit(e,taken){if(!e||e.old==null)return {};var kt=keyText(e,false),no=normT(kt),best=null,bs=0,contained=false,id,u;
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
  Object.keys(d.units).forEach(function(k){var e=d.units[k];
    if(legacy&&e.text===''&&!e.deleted&&!e.discarded){e.discarded=true;e.fromDelete=true}  /* an old "" meant: keep the base text */
    if(U[k]&&!e.discarded&&e.text!==''&&e.text===U[k]['new']){archive(d,{id:k,newId:k,entry:e,reason:'the proposal now equals your text'});
      delete d.units[k];log.push({from:k,to:'archived',why:'proposal now equals the edited text (same id)'});return}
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
        log.push({from:k,to:'archived',why:'proposal now equals the edited text ('+m.how+')'});return}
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
    if(k.slice(0,2)!=='h:'){var m=findUnit({file:e.file,kind:e.kind,where:e.where,old:e.old||''},{});if(m.id)to=m.id}
    else{for(var a in ANCH)if(a.slice(0,2)==='h:'&&ANCH[a].where===e.where&&ANCH[a].kind===e.kind){to=a;break}}
    /* a changed proposal must be reviewed again, so a text mark is not carried to a new id (tables keep theirs) */
    if(to&&k.slice(0,2)!=='h:')to=null;
    if(to&&!d.done[to])d.done[to]=e;delete d.done[k];log.push({from:'done '+k,to:to||'dropped',why:to?'re-keyed':'proposal changed: review again'})});
  d.v=2;
  var changed=log.some(function(x){return x.from!==x.to||/discarded|converted/.test(x.why)});
  if(log.length){try{console.log('[paper-diff] edits migration: '+log.length+' entries');console.table(log)}catch(e){}}
  window.__pdMigLog=(window.__pdMigLog||[]).concat(log);return changed}
/* ---- counts, and entries from an older build that match no paragraph here ---- */
var orph=null;
function counts(){var on=0,old=[];Object.keys(doc.units).forEach(function(id){if(R[id])on++;else old.push(id)});
  var oc=Object.keys(doc.comments||{}).filter(function(k){return !ANCH[k]&&(doc.comments[k]||[]).length});
  var el=document.getElementById('ednum');if(el){el.textContent=on?on+' edited':'';el.title=on?on+' paragraphs carry your edits':''}
  var lg=document.querySelector('.legend'),me=lg&&lg.querySelector('.me-lg');
  if(lg&&on&&!me){me=document.createElement('span');me.className='me-lg';me.innerHTML='<ins class="me">your edits</ins> <del class="me">your deletions</del>';lg.appendChild(me)}
  else if(me&&!on)me.remove();
  var sec=document.querySelector('.panel-tab');if(!sec)return;var ar=doc.archived||[];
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
  var rv=t.closest('.rv-tick');if(rv){var rk=rv.getAttribute('data-rk');doc.reviewed=doc.reviewed||{};
    if(isRv(rk)){delete doc.reviewed[rk];setDone(rk,false)}else{doc.reviewed[rk]=true;setDone(rk,true)}touch();syncDone();
    rv.setAttribute('aria-pressed',isRv(rk)?'true':'false');if(RVF)setTimeout(syncRv,350);else syncRv();return}
  var ca=t.closest('.cm-add');if(ca){addComment(ca.getAttribute('data-k'));return}
  var dt=t.closest('.dn-tog');if(dt){var an0=ANCH[dt.getAttribute('data-k')];
    /* a table or figure: its grid, caption and notes are finished together */
    var scope=an0?(an0.c.closest('.tabsec')||an0.c):null;setDone(dt.getAttribute('data-k'),true);
    if(scope)Object.keys(ANCH).forEach(function(k){if(scope===ANCH[k].c||scope.contains(ANCH[k].c))setDone(k,true)});touch();syncDone();return}
  var db=t.closest('.dn-badge');if(db){var cc=CONT.filter(function(c){return c.__dn===db})[0];
    if(cc){keysIn(cc).forEach(function(k){setDone(k,false)});touch();syncDone()}return}
  var ag=t.closest('.ag-x,.ag-apply,.ag-dismiss');if(ag){var pid=ag.closest('.ag').getAttribute('data-p');doc.applied=doc.applied||{};
    if(ag.classList.contains('ag-x')){if(doc.applied[pid]){doc.applied[pid].noteDismissed=true;renderAg(doc.applied[pid].unit)}}
    else{var sg=findSugg(pid);if(sg){var p=sg.p;SUGG[sg.k].splice(sg.i,1);
      if(ag.classList.contains('ag-apply')){if(openId===sg.k)closeU(sg.k,false);setText(sg.k,p.text,{agentPatch:p.id,agentText:p.text});if(p.done)setDone(sg.k,true);
        doc.applied[pid]={at:nowIso(),how:'applied',by:'reader',unit:sg.k,note:p.note||'',noteDismissed:true};render(sg.k)}
      else doc.applied[pid]={at:nowIso(),how:'dismissed',unit:sg.k,note:p.note||'',noteDismissed:true};
      renderAg(sg.k);syncDone()}}
    touch();return}
  var cd=t.closest('.cm-del');if(cd){var f=cmFind(cd);if(f){cmRemove(f);touch()}return}
  var btn=t.closest('.eu-bar .eu-btn');
  var hostOpen=openId?(openSide==='l'?L[openId]:R[openId]):null;
  if(openId&&!(hostOpen.contains(t)||BAR[openId].contains(t))){var c0=null;
    var rr=t.closest('.eu-r[data-e],.eu-l[data-e]');if(rr&&!btn)c0=caretFrom(e);closeU(openId,false);
    if(rr&&!btn&&!t.closest('button,a')&&R[rr.getAttribute('data-e')]){openU(rr.getAttribute('data-e'),c0,rr.classList.contains('eu-l')?'l':'r');return}}
  if(btn){var id=btn.closest('.eu-bar').getAttribute('data-e'),u=U[id];
    if(btn.classList.contains('eu-edit'))openU(id,null,'r');
    else if(btn.classList.contains('eu-done'))closeU(id,true);
    else if(btn.classList.contains('eu-cm'))addComment(id);
    else if(btn.classList.contains('eu-dn')){setDone(id,!isDone(id));touch();syncDone()}
    else if(btn.classList.contains('eu-keep')){if(openId===id){openId=null;openSide=null}
      doc.units[id]=entry(u,{text:u.old,discarded:true});touch();render(id);flush();var rb=BAR[id].querySelector('.eu-rev');if(rb)rb.focus()}
    else if(btn.classList.contains('eu-del')){if(openId===id){openId=null;openSide=null}setEdit(id,'');render(id);flush()}
    else if(btn.classList.contains('eu-rev')){if(openId===id){openId=null;openSide=null}if(edited(id)){delete doc.units[id];touch()}
      render(id);counts();var eb=BAR[id].querySelector('.eu-edit');if(eb)eb.focus()}
    return}
  var r=t.closest('.eu-r[data-e],.eu-l[data-e]');if(!r)return;var rid=r.getAttribute('data-e');if(!U[rid]||!R[rid])return;
  var side=r.classList.contains('eu-l')?'l':'r';if(rid===openId&&side===openSide)return;
  if(t.closest('button,a,.hk-x,.hk-undo,summary'))return;
  var sel=window.getSelection&&window.getSelection();if(sel&&!sel.isCollapsed&&r.contains(sel.anchorNode))return;
  openU(rid,caretFrom(e),side)});
document.addEventListener('keydown',function(e){if(e.key==='Escape'&&openId){e.preventDefault();closeU(openId,true)}});
/* ---- load: browser copy first, then the disk copy if it is newer (else push the browser copy); migrate either ---- */
Object.keys(R).forEach(mkBar);
function asDoc(x,other){var d={v:x.v,page:PAGE,updated:x.updated||null,units:x.units||{},comments:x.comments,archived:x.archived||[]};
  /* a page from an older build writes no comments: keep the ones this browser holds */
  if(!d.comments)d.comments=(other&&other.comments)||{};
  ['done','applied','rejected','reviewed'].forEach(function(f){d[f]=x[f]||(other&&other[f])||{}});
  if(x.rejectedMerged||(other&&other.rejectedMerged))d.rejectedMerged=x.rejectedMerged||other.rejectedMerged;
  if(other&&other.archived)other.archived.forEach(function(a){archive(d,a)});return d}
var local=null;try{local=JSON.parse(localStorage.getItem(EK)||'null')}catch(e){local=null}
if(local&&local.units&&typeof local.units==='object'){doc=asDoc(local,null);migrate(doc)}
function renderAll(){Object.keys(R).forEach(render);renderAllCm();renderAllAg();syncDone();counts();syncRv()}
renderAll();
function afterDisk(){var ch=syncRejected();
  fetch(AFILE,{cache:'no-store'}).then(function(r){return r.ok?r.json():null}).catch(function(){return null})
    .then(function(A){if(processAgent(A))ch=true;if(!openId)renderAll();if(ch)touch()})}
if(location.protocol==='file:'){if(Object.keys(doc.units).length)offline()}
else fetch(FILE,{cache:'no-store'}).then(function(r){if(r.status===404)return null;if(!r.ok)throw new Error('load');return r.json()})
  .then(function(disk){var lu=doc.updated||'';
    if(disk&&disk.units&&(disk.updated||'')>=lu){var keep=doc;doc=asDoc(disk,keep);var ch=migrate(doc);writeLocal();
      if(!openId)renderAll();else counts();if(ch)touch();else if(doc.updated)status('ok','Saved to disk '+hms(doc.updated),doc.updated)}
    else if(lu&&(disk||Object.keys(doc.units).length)){dirty=true;flush()}
    afterDisk()})
  .catch(function(){if(Object.keys(doc.units).length)offline()});
window.__pdEdits=function(){return doc};
window.__pdEditUnits={U:U,R:R,L:L,open:openU,close:closeU,diff:diff,baseline:baseline,migrate:migrate,addComment:addComment};
})();
