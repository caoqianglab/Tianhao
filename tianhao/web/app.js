'use strict';
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const content=$('#workspace'), dialog=$('#dialog'), filePick=$('#picker');
const session=location.hash.slice(1)||sessionStorage.getItem('tianhao')||'';
if(session)sessionStorage.setItem('tianhao',session);
history.replaceState(null,'','/');
const paths={
 partners:'M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7L12 5M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7L12 19',
 key:'M15 14a6 6 0 1 0-5-5L3 16v5h5v-3h3v-3l2-2M16 7h.2',
 folder:'M3 19V5a1 1 0 0 1 1-1h5l3 3h8a1 1 0 0 1 1 1v11a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1ZM4 10h16',
 help:'M12 22a10 10 0 1 0 0-20 10 10 0 1 0 0 20M9 9a3 3 0 1 1 5 2.4c-1.4 1-2 1-2 2.8M12 17h.01',
 layers:'M12 3 2 8l10 5 10-5-10-5ZM2 12l10 5 10-5M2 16l10 5 10-5',
 test:'M9 3h6M10 3v7L4 18a2 2 0 0 0 2 3h12a2 2 0 0 0 2-3l-6-8V3M8 14h9',
 panel:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
 chart:'M3 3v18h18M7 16V9M12 16V5M17 16v-4',
 plus:'M12 5v14M5 12h14', minus:'M5 12h14',close:'m6 6 12 12M6 18 18 6',
 upload:'M12 16V3M6 9l6-6 6 6M3 15v5h18v-5',download:'M12 3v13m-6-6 6 6 6-6M3 15v5h18v-5',
 next:'M4 12h16m-6-6 6 6-6 6',prev:'M20 12H4m6 6-6-6 6-6',
 image:'M4 3h16a1 1 0 0 1 1 1v16a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1Zm-1 13 5-5 5 5 3-3 5 5M15 9a1.5 1.5 0 1 0 0-3 1.5 1.5 0 1 0 0 3',
 eye:'M2 12s3-7 10-7 10 7 10 7-3 7-10 7S2 12 2 12ZM15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0Z',
 focus:'M3 9V4h5m8 0h5v5M3 15v5h5m8 0h5v-5M16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0Z',
 file:'M5 2h9l5 5v15H5ZM14 2v6h5M9 13h6M9 17h5',
 lock:'M5 10h14v11H5zM8 10V7a4 4 0 1 1 8 0v3M12 14v3',
 undo:'M9 4 3 10l6 6M4 10h10a6 6 0 1 1 0 12',
 check:'m4 12 5 5 11-11',reset:'M3 4v6h6M3 10a9 9 0 1 1 2 8',trash:'M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7',
 drop:'M12 2c2 4 7 9 7 13a7 7 0 0 1-14 0c0-4 5-9 7-13ZM9 15a3 3 0 0 0 3 3',
 more:'M4 5h16M4 12h16M4 19h16', save:'M4 3h13l4 4v14H4zM8 3v6h8V3M8 21v-7h9v7',
 book:'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14'
};
const icon=(k,s=17)=>`<svg aria-hidden="true" width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[k]}"/></svg>`;
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt=(x,d=3)=>x==null?'—':x!==0&&(Math.abs(x)<.5*10**(-d)||Math.abs(x)>=1e7)?Number(x).toExponential(2):Number(x).toFixed(d);
const pc=(x,d=1)=>x==null?'—':fmt(x*100,Math.abs(x)>0&&Math.abs(x)<.001?3:d)+'%';
const sign=(x,d=3)=>x==null?'—':(x>0?'+':'')+fmt(x,d);
const grade=i=>['0','1+','2+','3+'][i];
const btn=(a,t,ic='',cl='',disabled=false,v='')=>`<button data-action="${a}" data-v="${esc(v)}" class="${cl}" ${disabled?'disabled':''}>${ic?icon(ic):''}${esc(t)}</button>`;
const label=(s,c='')=>`<span class="pill ${c}">${esc(s)}</span>`;
const fact=(title,value,sub='')=>`<div class="fact"><span>${esc(title)}</span><b>${esc(value)}</b>${sub?`<small>${esc(sub)}</small>`:''}</div>`;
const table=(heads,rows)=>`<div class="scroll"><table><thead><tr>${heads.map(s=>`<th scope="col">${esc(s)}</th>`).join('')}</tr></thead><tbody>${rows.map(row=>`<tr>${row.map(v=>`<td>${v}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
const box=(title,ico,body,extra='')=>`<section class="card"><div class="head"><h3>${icon(ico,19)}${title}</h3>${extra}</div><div class="pad stack">${body}</div></section>`;
const choice=(v,t,on)=>`<option value="${esc(v)}"${on?' selected':''}>${esc(t)}</option>`;
const option=(a,ico,title,sub)=>`<button class="option" data-action="${a}">${icon(ico,22)}<span><b>${esc(title)}</b><small>${esc(sub)}</small></span></button>`;
$$('i[data-icon]').forEach(i=>i.outerHTML=icon(i.dataset.icon,i.dataset.icon==='help'?21:17));
let config,project,stage=0,current=0,view='tissue',alpha=.55,channel='probe',dirty=false,running=false,stop=false;
let provider='DeepSeek',focus='controls',lastReview=null,modelSettings={},prior=null,revision=0;
let queueScroll=0,ended=false,matchSet=null;
let pairSnapshot=null;
const tabs=['Specimens','Assays','Panel','Readout'],tabIcons=['layers','test','panel','chart'];
const modes={probe:'Probe ranks',reference:'Comparator ranks',contrast:'Probe − comparator',ordinal:'Ordinal IHC'};
const active=()=>project.items[current];
const included=()=>project.items.filter(i=>i.on);
const units=()=>new Set(included().map(i=>i.unit)).size;
const locked=()=>Boolean(project.key);
const sname=s=>s==='field'?'40× field':'Slide overview';
function blink(msg,bad=false){
 const div=document.createElement('div');div.textContent=msg;if(bad)div.className='warn';
 const slot=$('#notices');if(!slot)return;slot.replaceChildren(div);if(bad)div.scrollIntoView({block:'nearest'});setTimeout(()=>div.remove(),bad?8500:4200);
}
function fail(err){
 const msg=err?.message||String(err);
 if(dialog.open){let e=$('#error');if(e){e.hidden=false;e.textContent=msg;e.scrollIntoView({block:'nearest'});}}
 else blink(msg,true);
}
async function call(name,body={},raw=false){
 let r;
 try{r=await fetch('/api/'+name,{method:'POST',headers:{'X-Tianhao':session,'Content-Type':raw?'application/octet-stream':'application/json'},body:raw?body:JSON.stringify(body),cache:'no-store',redirect:'error'});}
 catch{throw Error('The local session is unavailable. Check the launch window.');}
 let a=await r.json(); if(!r.ok)throw Error(a.error||'Could not process this request.');return a;
}
function modal(title,html,wide=false){
 dialog.className=wide?'wide':'';
 dialog.innerHTML=`<div class="head"><h2 id="dtitle">${esc(title)}</h2><button class="icon" aria-label="Close" data-action="close">${icon('close',20)}</button></div><div class="pad stack">${html}<div id="error" role="alert" class="err" hidden></div></div>`;
 if(!dialog.open)dialog.showModal();dialog.scrollTop=0;
}
function close(){dialog.close();dialog.replaceChildren();}
dialog.addEventListener('close',()=>{if(!dialog.open)dialog.replaceChildren()});
function choose(accept,multi,action){
 filePick.accept=accept;filePick.multiple=multi;filePick.value='';
 filePick.onchange=()=>{const files=[...filePick.files];if(files.length)task(()=>action(files));};filePick.click();
}
async function task(fn){
 if(running)return; running=true;stop=false;
 try{await fn();}catch(e){fail(e);}finally{running=false;$('#busy').hidden=true;content.inert=false;document.querySelector('header').inert=false;}
}
function busy(msg,i,n,canStop=false){
 $('#busy').hidden=false;content.inert=true;document.querySelector('header').inert=true;
 $('#task').textContent=msg;$('#cancel').hidden=!canStop;$('#counter').textContent=n?`${i} of ${n}`:'';
 let p=$('progress');if(n){p.max=n;p.value=i;}else p.removeAttribute('value');
}
function download(name,body,type='text/plain'){
 const blob=new Blob([body],{type:type+';charset=utf-8'}),url=URL.createObjectURL(blob);
 const a=document.createElement('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),15000);
}
const csv=rows=>rows.map(row=>row.map(value=>{
 let v=String(value??'');if(typeof value==='string'&&/^\s*[=+\-@\t\r]/.test(v))v="'"+v;
 return '"'+v.replaceAll('"','""')+'"';
}).join(',')).join('\r\n')+'\r\n';
const saveCSV=(file,rows)=>download('Tianhao-'+file+'.csv','\ufeff'+csv(rows),'text/csv');
async function readCSV(f){if(f.size>900000)throw Error('Choose a CSV file smaller than 900 kB.');return new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer());}
async function fresh(){
 const a=config.assay,l=config.ligand;
 return {items:[],scale:'overview',a,l,assay:await call('profile',{assay:a}),ligands:await call('ligands',{ligands:l}),mode:'probe',k:3,plan:null,key:null,signals:'',back:null,serial:0};
}
function resetView(){stage=current=queueScroll=0;view='tissue';channel='probe';lastReview=null;prior=null;pairSnapshot=null;}
function changed(panel=true){
 if(panel){project.plan=null;project.signals='';project.back=null;}
 if(panel&&pairSnapshot)pairSnapshot.result=null;
 lastReview=null;dirty=true;revision++;
}
function jump(i){
 if(i!==stage)window.scrollTo(0,0);stage=i;render();
}
function heading(eye,title,sub,actions=''){
 return `<div class="titleline"><div><div class="overline">${eye}</div><h1>${title}</h1><p>${sub}</p><div id="notices" aria-live="polite"></div></div><div class="actions">${actions}</div></div>`;
}
function render(){
 releaseThumbs();
 const film=$('.film');if(film)queueScroll=film.scrollTop;
 $('#stages').innerHTML=tabs.map((t,i)=>`<button data-action="nav" data-v="${i}" class="${stage===i?'active':''}" ${stage===i?'aria-current="page"':''}><span class="index">0${i+1}</span>${t}</button>`).join('');
 $('#status').textContent=`Local session${dirty?' · Unsaved':''}${locked()?' · Panel locked':''}`;
 content.innerHTML=(locked()?`<div class="notice between marg"><span>${icon('lock')} &nbsp; Allocation locked · ${project.key.length} tokens. Save the project before leaving.</span>${btn('unlock','Release lock','','link')}</div>`:'')+[studio,assays,panelPage,readout][stage]();
 if(stage===0&&active()){
  const list=$('.film');list.scrollTop=queueScroll;
  const sel=$('.film .active');if(sel){if(sel.offsetTop-list.offsetTop<list.scrollTop||sel.offsetTop+sel.offsetHeight-list.offsetTop>list.scrollTop+list.clientHeight)list.scrollTop=sel.offsetTop-list.offsetTop-16;if(innerWidth<761)list.scrollLeft=sel.offsetLeft-list.offsetLeft-5;}
  draw(); 
 }
}
function drawing(){
 let waves='',dots='',curve='';
 for(let j=0;j<13;j++){
  const r=1-j*.058;let q='';
  for(let t=0;t<=230;t++){
   const u=t*2*Math.PI/230,x=245+145*r*Math.cos(u)+17*r*Math.sin(3*u)+14*r*r*Math.cos(7*u)+13*r*Math.sin(2*u)+8*j*.38,
     y=114+81*r*Math.sin(u)+12*r*Math.sin(4*u)+5*r*Math.cos(8*u)-10*r*Math.cos(2*u)-21*r*Math.cos(u);
   q+=`${t?'L':'M'}${x.toFixed(1)} ${y.toFixed(1)}`;
  }
  waves+=`<path d="${q}Z" fill="${j%4===0?'#d6e9df':'none'}" stroke="#548a7e" stroke-opacity="${.28+.026*j}" stroke-width="1.15"/>`;
 }
 for(let i=0;i<=17;i++){
  const x=65+i*24,y=135+31*Math.sin(i*.76)-3.5*i,r=i%3===1?6.5:4.5;
  curve+=`${i?'L':'M'}${x} ${y}`;
  dots+=`<circle cx="${x}" cy="${y}" r="${r}" fill="${i%3===1?'#ba674a':'#fff7e6'}" stroke="#9b563e" stroke-width="1.5"/>`;
 }
 return `<svg class="art" viewBox="0 0 538 226" role="img" aria-label="Illustration of tissue contours and a peptide strand"><defs><pattern id="pins" width="15" height="15" patternUnits="userSpaceOnUse"><circle cx="4" cy="4" r="1" fill="#b8ccc1"/></pattern></defs><rect x="24" y="8" width="490" height="207" fill="url(#pins)" opacity=".75"/>${waves}<path d="${curve}" fill="none" stroke="#b96b4c" stroke-width="2.5"/>${dots}<path d="M42 46V26h21m409 0h21v20M42 178v20h21m409 0h21v-20" fill="none" stroke="#6f988d" stroke-width="1.6"/><g stroke="#286b64" fill="none"><circle cx="320" cy="116" r="37" stroke-dasharray="3 5"/><path d="M320 70v19m0 54v19M274 116h19m54 0h19"/></g></svg>`;
}
function bars(prob){
 return `<div class="bars">${[0,1,2,3].map((v,i)=>`<div class="bar"><b>${grade(i)}</b><div class="track"><i style="width:${100*(prob?.[i]||0)}%"></i></div><span>${pc(prob?.[i])}</span></div>`).join('')}</div>`;
}
function scaleBox(){
 return `<label>Image scale<select id="scale" ${project.items.length?'disabled':''}>${choice('overview','Slide overview',project.scale==='overview')}${choice('field','40× field',project.scale==='field')}</select></label><small>${project.items.length?'Start a new project to change scale.':'Use one scale per project.'}</small>`;
}
const thumbs=new Map();
function thumb(d){
 if(!thumbs.has(d.digest))thumbs.set(d.digest,URL.createObjectURL(new Blob([png(d.preview)],{type:'image/png'})));
 return thumbs.get(d.digest);
}
function releaseThumbs(){
 const keep=new Set(project.items.map(i=>i.data.digest));
 for(const [key,url] of thumbs)if(!keep.has(key)){URL.revokeObjectURL(url);thumbs.delete(key);}
}
function studio(){
 const it=active(),a=it?.data,list=project.items,none=!list.length,lock=locked();
 let header=heading('HER2  /  Peptide imaging','Specimen studio','Inspect staining, define the tissue area and review model agreement.',
 (none?btn('example','Open reference set','layers'):'')+btn('add','Add images','plus','primary',lock));
 const deck=`<aside class="card deck"><div class="head"><h3>${icon('layers')} Specimens</h3>${label(String(list.length))}</div>${none?`<div class="empty"><div class="steps">${[['image','Choose a scale','Use de-identified HER2 immunostains.'],['focus','Review the tissue','Inspect local stain intensity and mark exclusions.'],['test','Connect an assay','Compare a peptide probe with a paired reference.']].map(s=>`<div><span>${icon(s[0])}</span><div><b>${s[1]}</b><small>${s[2]}</small></div></div>`).join('')}</div></div>`:`<div class="film">${list.map((u,i)=>`<button class="${i===current?'active ':''}${u.on?'':'muted'}" data-action="select" data-v="${i}" title="${esc(u.name)}"><img loading="lazy" alt="" src="${thumb(u.data)}"><span><b>${esc(u.unit)}</b><small>${!u.on?'On hold':u.data.flags.length?'Check · ':''}${u.on?pc(u.data.tissue,0)+' tissue':''}${u.data.excluded.length?' · M':''}</small></span></button>`).join('')}</div>`}<div class="cardfoot stack">${scaleBox()}${none?'':`<div><b>${units()} units</b> · ${included().length} active images<br>${btn('map','Batch specimen codes','','link',lock)}</div>`}</div></aside>`;
 const viewer=none?`<section class="card viewer"><div class="head"><h3>${icon('focus')} Tissue viewer</h3><span class="chip">${sname(project.scale)}</span></div>
 <div id="drop" class="landing">${drawing()}<h2>Start with a tissue image</h2><p>Drop files here or explore twelve open-access development images from ADEL.</p>${btn('add','Choose images','upload','primary')}</div>
 <div class="cardfoot between"><small>PNG · JPEG · TIFF · BMP · WebP</small><small>Single plane · 24 MiB · 32 MP each</small></div></section>`:
 `<section class="card viewer"><div class="head"><b>${esc(it.unit)}</b><div class="tabs">${[['tissue','Tissue'],['heat','DAB map'],['mask','Mask']].map(([k,t])=>btn('view',t,'',view===k?'active':'',false,k)).join('')}</div></div>
 <div class="slide" id="drop"><figure id="viewport"><canvas id="canvas" class="${view==='mask'?'masking':''}" aria-label="Selected tissue. Use Field list for keyboard masking."></canvas></figure><div id="tip" hidden class="readoutTip"></div></div>
 <div class="thin between">${view==='heat'?`<div class="row tight"><small>0</small><span class="ramp"></span><small>${fmt(maxMap(a),2)} DAB</small></div><label class="row">Opacity<input id="alpha" type="range" min="5" max="95" value="${Math.round(alpha*100)}"></label>`:`<small>${view==='mask'?'Click a tile to exclude or restore it.':esc(it.name)} · ${a.shape[1]} × ${a.shape[0]} px</small>${it.demo?label('Development image','amber'):label('Local image')}`}</div>
 <div class="cardfoot between"><div class="row tight">${btn('hot','Omit peak','focus','tiny',lock)}${btn('masklist','Field list','panel','tiny')}${btn('restoreMask','Restore','undo','tiny',lock||!a.excluded.length)}</div><small>${a.excluded.length} masked</small></div></section>`;
 const alt=a?a.alternative.reduce((r,p,i)=>r+p*i,0):0;
 const metrics=`<section class="card metrics"><div class="head"><h3>${icon('chart')} Optical profile</h3>${a?(a.flags.length?label('Check','amber'):label('Analysed')):'<span class="chip">Ready</span>'}</div>
 <div class="pad stack">
 <div><div class="between"><b>Mean IHC score</b><span class="big">${fmt(a?.expected,2)}</span></div><small>Vote-weighted index · 0 to 3</small></div>
 ${bars(a?.prob)}
 <div class="duo">${[['Tissue area',pc(a?.tissue)],['Valid tiles',a?`${a.valid} / 144`:'—'],['Mean DAB',fmt(a?.mean)],['Brown area',pc(a?.brown)]].map(([t,v])=>`<div><small>${t}</small><div class="num">${v}</div></div>`).join('')}</div>
 ${a?`<div class="notice ${a.flags.length?'amber':''}"><b>${a.flags.length?esc(a.flags.join(' · ')):'Scale check'}</b><br>Alternate model ${fmt(alt,2)} · Δ ${sign(alt-a.expected,2)}<br>${a.outside} features beyond training range.${a.excluded.length?`<br>Mask effect ${sign(a.expected-it.base,3)} on index.`:''}</div>
 <div><label for="unit">Specimen code</label><div class="edit"><input id="unit" maxlength="48" value="${esc(it.unit)}" ${lock?'disabled':''}>${btn('code','Apply','','',lock)}</div><small>Use the same code for replicate fields.</small></div>
 <div class="between">${btn('toggle',it.on?'Hold out':'Include',it.on?'minus':'plus','tiny',lock)}${btn('delete','Remove','trash','tiny danger',lock)}</div>`:`<div class="notice"><b>Local by design</b><br>Images stay on this computer. The optional model review uses aggregate counts.</div><p class="small">The four bars show class votes. Check the original stain before selecting controls.</p>`}
 </div><div class="cardfoot">${btn('nav','Review probe assays','next','full soft',false,1)}</div></section>`;
 return header+`<div class="studio">${deck}${viewer}${metrics}</div>`;
}


const maxMap=a=>Math.max(.001,...a.grid.map(x=>x||0));
function draw(){
 const cvs=$('#canvas'),box=$('#viewport'),a=active().data;
 const im=new Image();
 im.onload=()=>{
  if(!cvs.isConnected)return;
  const w=im.width,h=im.height,ctx=cvs.getContext('2d');
  cvs.width=w*2;cvs.height=h*2;ctx.scale(2,2);ctx.drawImage(im,0,0);
  const fit=()=>{let ratio=Math.min(box.clientWidth/w,box.clientHeight/h);cvs.style.width=w*ratio+'px';cvs.style.height=h*ratio+'px';};
  fit(); if(prior)prior.disconnect();prior=new ResizeObserver(fit);prior.observe(box);
  const peak=maxMap(a);
  for(let i=0;i<144;i++){
   let x=i%12*w/12,y=Math.floor(i/12)*h/12,dx=w/12,dy=h/12,skip=a.excluded.includes(i),v=a.grid[i];
   if(view==='heat'&&v!=null){
    const pal=[[239,232,214],[238,190,118],[191,98,74],[98,61,77]],z=Math.max(0,Math.min(3,3*v/peak)),m=Math.min(2,Math.floor(z)),r=z-m;
    const rgb=pal[m].map((k,j)=>Math.round(k*(1-r)+pal[m+1][j]*r));
    ctx.fillStyle=`rgba(${rgb.join(',')},${alpha})`;ctx.fillRect(x,y,dx,dy);
   }
   if(skip){ctx.fillStyle='rgba(24,44,47,.74)';ctx.fillRect(x,y,dx,dy);ctx.beginPath();ctx.moveTo(x,y+dy);ctx.lineTo(x+dx,y);ctx.strokeStyle='#f1d199';ctx.lineWidth=1;ctx.stroke();}
   if(view==='mask'||(view==='heat'&&v!=null)){ctx.lineWidth=.6;ctx.strokeStyle=view==='mask'?'rgba(17,65,67,.64)':'#ffffff95';ctx.strokeRect(x,y,dx,dy);}
   if(view!=='tissue'&&a.hot===i){ctx.strokeStyle='#123f40';ctx.lineWidth=1.8;ctx.strokeRect(x+1,y+1,dx-2,dy-2);}
  }
 };
 im.src=a.preview;
 const cell=e=>{const r=cvs.getBoundingClientRect();return Math.min(11,Math.max(0,Math.floor((e.clientY-r.top)*12/r.height)))*12+Math.min(11,Math.max(0,Math.floor((e.clientX-r.left)*12/r.width)));};
 cvs.onmousemove=e=>{let i=cell(e),t=$('#tip');t.hidden=false;t.textContent=`${coord(i)} · ${a.excluded.includes(i)?'Masked':a.grid[i]==null?'No qualifying tissue':`DAB ${fmt(a.grid[i])} · ${pc(a.region[i])} tissue`}`;};
 cvs.onmouseleave=()=>$('#tip').hidden=true;
 cvs.onclick=e=>{if(view==='mask'&&!locked())task(()=>mask(cell(e)));};
}
const coord=i=>'ABCDEFGHIJKL'[Math.floor(i/12)]+(1+i%12);
function png(src){
 if(typeof src!=='string'||!src.startsWith('data:image/png;base64,')||src.length>2400000)throw Error('Invalid analysis image.');
 return Uint8Array.from(atob(src.split(',')[1]),c=>c.charCodeAt(0));
}
async function analyseBlob(bytes,scale,exclude=[],reduced=false){
 return call(`image?scale=${scale}&reduced=${Number(reduced)}&exclude=${exclude.join(',')}`,bytes,true);
}
async function mask(i){
 const it=active(),a=it.data;
 let s=new Set(a.excluded);
 if(i===-1)s.clear();else if(s.has(i))s.delete(i);else s.add(i);
 const updated=await analyseBlob(png(a.preview),project.scale,[...s],true);
 if(updated.digest!==a.digest)throw Error('Analysis pixels changed. Reopen the source.');
 it.data=updated;changed();render();blink(`${s.size} masked · score change ${sign(updated.expected-a.expected,3)}`);
}
async function addFiles(files,demo=false){
 if(locked())throw Error('Release the panel lock first.');
 if(demo&&project.items.length)throw Error('Open a new project to start the example.');
 const total=demo?12:files.length;
 if(total+project.items.length>600)throw Error('A project accepts up to 600 images.');
 let issues=[],added=0;
 if(demo)project.scale='overview';
 const known=new Set(project.items.map(r=>r.data.digest)),codes=new Set(project.items.map(r=>r.unit));
 for(let i=0;i<total&&!stop;i++){
  busy(demo?'Opening ADEL images':'Reading tissue images',i+1,total,true);
  let name=demo?`ADEL ${String(i+1).padStart(2,'0')}`:files[i].name;
  try{
   if(!demo&&files[i].size>24*1024**2)throw Error('Over the 24 MiB limit.');
   const data=demo?await call('example',{index:i+1}):await analyseBlob(files[i],project.scale);
   if(known.has(data.digest))throw Error('Duplicate analysis pixels.');
   let unit;do{unit=(demo?'A':'S')+String(++project.serial).padStart(3,'0');}while(codes.has(unit));
   known.add(data.digest);codes.add(unit);
   project.items.push({data,name,unit,on:true,demo:data.example,base:data.expected});added++;
  }catch(e){issues.push([name,e.message]);}
 }
 if(added){current=project.items.length-added;view='tissue';changed();render();}
 if(issues.length)modal('Import review',`<p>${added} images added. ${issues.length} set aside.${stop?' Import stopped.':''}</p>${table(['Input','Reason'],issues.map(r=>r.map(esc)))}${btn('close','Done','check','primary')}`);
 else blink(`${added} images added${stop?' · stopped':''}`);
}
function chartProfile(obj){
 const a=project.assay;let art='';
 for(let i=0;i<4;i++){
  const y=47+i*61,x=p=>96+465*p;
  art+=`<text x="8" y="${y-4}" font-weight="600">${grade(i)}</text><text x="8" y="${y+14}">n = ${a.counts[i]}</text><path d="M96 ${y}H561" stroke="#d9e5df"/>`;
  for(let j=0;j<5;j++)art+=`<path d="M${x(j/4)} ${y-16}v32" stroke="#e2eae4"/>`;
  const group=obj.points.filter(p=>p.grade===i).sort((u,v)=>u.rank-v.rank);
  group.forEach((p,j)=>{art+=`<circle cx="${x(p.rank)}" cy="${y-8+(j%3)*8}" r="4.5" stroke="#498b7f" fill="#a7cec3" fill-opacity=".54"><title>Ratio ${fmt(p.value)} · rank ${fmt(p.rank)}</title></circle>`;});
  art+=`<path d="M${x(obj.lo[i])} ${y+18} H${x(obj.hi[i])}" stroke="#b36141" stroke-width="4" stroke-linecap="round"/><path d="M${x(obj.weights[i])} ${y-18}v41" stroke="#163e3e" stroke-width="2.4"/><text text-anchor="end" x="622" y="${y+5}">${fmt(obj.weights[i])}</text>`;
 }
 for(let j=0;j<5;j++)art+=`<text x="${96+465*j/4}" text-anchor="middle" y="277">${fmt(j/4,2)}</text>`;
 return `<svg class="chart" role="img" aria-label="Grade-specific subject ranks, mean and omission range" viewBox="0 0 632 292">${art}</svg>`;
}
function assays(){
 const a=project.assay,l=project.ligands,z=a[channel];
 const stock=a.original,main=stock?'HP-Ark2':'Probe',control=stock?'FDG':'Comparator';
 const title=heading('Paired evidence  /  AIDD','Probe assays','Review grade-specific imaging ratios and the agreement between computed energy and measured affinity.',
 btn('importA','Import ratios','upload','',locked())+btn('nav','Design a panel','next','primary',false,2));
 const plot=box('Imaging profile','test',`<div class="between"><div class="tabs">${btn('channel',main,'',channel==='probe'?'active':'',false,'probe')}${a.reference?btn('channel',control,'',channel==='reference'?'active':'',false,'reference'):''}</div>${label(stock?'Published series':'Imported series')}</div>
 <div class="facts">${fact('Subjects',a.subjects,`${a.rows} measurements`)}${fact('With repeats',a.multiple,'One mean per subject')}${fact('Rank contrast',sign(z.contrast),'2+/3+ minus 0/1+')}</div>
 ${chartProfile(z)}
 <p class="small">Dots mark subjects. The vertical lines show mean ranks. Copper bars show the range after omitting one subject at a time.</p>
 ${table(['IHC','Subjects','Median ratio','Mean rank','Omission range'],a.counts.map((n,i)=>[grade(i),n,fmt(z.medians[i]),fmt(z.weights[i]),fmt(z.lo[i])+' – '+fmt(z.hi[i])]))}
 <div class="notice ${Math.min(...a.counts)<5?'amber':''}">${z.flat?'Ranks are identical across grades. Select a different profile.':`Smallest stratum · ${Math.min(...a.counts)} subjects. ${Math.min(...a.counts)<5?'Inspect omission sensitivity before selecting controls.':'Ranks are relative to this series.'}`}${stock?'<br>Shi et al. (2023), Table 1. The study participants are independent of the image collections.':''}</div>
 <div class="between">${btn('exportA','Export ratios','download','tiny')}${btn('formatA','CSV format','file','link')}${!stock?btn('defaultA','Restore published series','undo','tiny',locked()):''}</div>`);
 let linked=box('Ligand rank audit','chart',`<div class="between">${label(l.original?'HER2 series':'Imported series')}${btn('importL','Import energies','upload','tiny')}</div>
 <p>Check whether lower calculated energies order the candidates in the same way as lower measured dissociation constants.</p>
 <div class="facts">${fact('Agreement',pc(l.concordance,1),`${l.concordant} concordant pairs`)}${fact('Rank reversals',l.discordant,`${l.ties} tied pairs set aside`)}</div>
 ${table(['Candidate','Energy','Kᴅ (nM)','pKᴅ'],l.rows.map(r=>[esc(r.name),fmt(r.energy,2),fmt(r.kd,2),fmt(r.pkd,2)]))}
 ${l.conflicts.length?`<details><summary>Inspect reversals · first ${l.conflicts.length}</summary>${table(['Lower energy','Lower Kᴅ'],l.conflicts.map(g=>g.map(esc)))}</details>`:''}
 <p class="small">${l.original?'Geng et al. (2016). Four selected peptides, with calculated energy in kcal/mol and binding by surface plasmon resonance imaging. ':''}Use one assay and one energy convention. These values do not weight tissue images.</p>
 <div class="between">${btn('exportL','Export series','download','tiny')}${btn('formatL','CSV format','file','link')}${l.original?'':btn('defaultL','Restore series','undo','tiny')}</div>`);
 return title+`<div class="split">${plot}<div class="stack">${linked}<div class="card pad stack"><h3>How the channels connect</h3><p>The imaging profile weights tissue selection through the four shared IHC categories. Each ligand series stays linked to its own assay. Lock a panel before collecting new probe signals.</p>${btn('sources','Methods & sources','book','soft')}</div></div></div>`;
}
function payload(p=project){
 return {k:p.k,mode:p.mode,assay:p.a,items:p.items.filter(r=>r.on).map(({unit,data:d})=>({unit,digest:d.digest,prob:d.prob,tissue:d.tissue,brown:d.brown,alternative:d.alternative}))};
}
function drawRanks(p){
 const n=p.n,dx=620/n,y=v=>179-143*v;
 let parts='';
 for(let k=0;k<=4;k++)parts+=`<path d="M44 ${y(k/4)}h620" stroke="#dfe7df"/><text x="34" y="${y(k/4)+5}" text-anchor="end">${fmt(k/4,2)}</text>`;
 p.cases.forEach((c,i)=>{
  const col=c.arm==='lower'?'#267169':c.arm==='upper'?'#b35a40':'#abc3b8';
  parts+=`<rect x="${44+dx*i+dx*.07}" y="${y(c.score)}" width="${Math.max(.7,dx*.86)}" height="${Math.max(.4,179-y(c.score))}" rx="${Math.min(2,dx/4)}" fill="${col}"><title>${esc(c.unit)} · ${fmt(c.score)} · ${c.arm}</title></rect>`;
 });
 return `<svg viewBox="0 0 688 213" class="chart" role="img" aria-label="Specimen rank scores with selected arms">${parts}<text x="44" y="202">Lower arm</text><text x="664" y="202" text-anchor="end">Upper arm</text><text x="355" y="18" text-anchor="middle">Relative selection index</text></svg>`;
}
// Snapshots stay in this tab only, separate from the project and its allocation key.
function panelPairs(plan){
 const rows=Array.from({length:plan.k},()=>({}));
 for(const {pair,arm,unit,tissue} of plan.cases){
  if(!pair)continue;
  const row=rows[pair-1];
  row[arm]=unit;
  row[arm==='lower'?'lo':'hi']=tissue;
 }
 return rows;
}
function profileName(mode){
 if(project.assay.original&&mode==='probe')return 'HP-Ark2 ranks';
 if(project.assay.original&&mode==='reference')return 'FDG ranks';
 return modes[mode];
}
function continuityPage(plan){
 const s=pairSnapshot,k=plan?.k;
 const ready=k>=1&&k<=10&&!locked();
 const action=s?btn('clearPairs','Clear snapshot','close','tiny'):btn('savePairs','Save snapshot','save','tiny soft',!ready);
 const name=s?label(s.name+' · '+s.before.length+' '+(s.before.length===1?'pair':'pairs')):'';
 let prompt='Save the current pairs in this tab. Change the profile or eligible specimens, then rebuild with the same number of pairs.';
 if(locked())prompt='The panel is locked. Pair comparisons are available before locking.';
 else if(s&&k!==s.before.length)prompt=`Build a panel with ${s.before.length} ${s.before.length===1?'pair':'pairs'} to compare it with this snapshot.`;
 else if(!ready)prompt='Build a panel with 1 to 10 pairs to compare partners across selections.';
 const compare=s&&ready&&k===s.before.length;
 const controls=compare?`<div class="between">
  <p class="small grow">The recommendation keeps as many original pairs as possible while limiting mean tissue mismatch to the minimum plus your allowance. Your planned blinded assignment stays unchanged.</p>
  <div class="row pair-controls"><label>Extra mismatch (percentage points)<input id="pairAllowance" type="number" min="0" max="100" step="any" required value="${esc(s.points)}"></label>${btn('comparePairs','Compare pairs','panel','soft')}</div>
 </div>`:`<p class="small">${prompt}</p>`;
 const original=s?`<details class="pair-original"><summary>Snapshot pairs · lower → upper</summary><div class="row">${s.before.map(([a,b])=>label(a+' → '+b)).join('')}</div></details>`:'';
 return `<div class="between"><div class="row"><h3>${icon('partners',19)}Pair continuity</h3>${name}</div>${action}</div>
 ${original}${controls}<div id="pairAdvice" aria-live="polite">${compare&&s.result?pairAdvice(s):''}</div>`;
}
function pairAdvice(s){
 const r=s.result,n=s.before.length;
 const original=new Map(s.before),planned=new Map(panelPairs(project.plan).map(p=>[p.lower,p.upper]));
 const rows=r.pairs.map(([lower,upper])=>{
  const saved=original.get(lower),current=planned.get(lower);
  const status=saved===upper?(current===upper?'Kept':'Restored'):saved?'Changed':'New lower';
  return [esc(lower),esc(saved??'—'),esc(current),'<b>'+esc(upper)+'</b>',label(status,saved===upper?'':'rust')];
 });
 return `<div class="facts">
  ${fact('Original pairs eligible',r.eligible+' / '+n,'Both specimens still on the same sides')}
  ${fact('Kept in current plan',r.baseline+' / '+n,profileName(project.plan.mode))}
  ${fact('Kept in recommendation',r.intact+' / '+n,'Original lower and upper together')}
  ${fact('Mean tissue mismatch',pc(r.mismatch,2),'Minimum '+pc(r.minimum,2)+' · '+fmt(r.extra*100,2)+' extra points')}
 </div>
 ${table(['Lower','Snapshot upper','Planned upper','Recommended upper','Original pair'],rows)}
 <div class="between"><small>Only current lower specimens are listed. The CSV contains private specimen codes.</small>${btn('pairCSV','Recommendation CSV','download','tiny')}</div>`;
}
async function comparePairs(){
 const s=pairSnapshot,plan=project.plan,input=$('#pairAllowance');
 if(!input.reportValidity())return;
 const allowance=input.valueAsNumber/100;
 const result=await call('continuity',{before:s.before,after:panelPairs(plan),allowance});
 if(project.plan!==plan||s!==pairSnapshot||input.valueAsNumber/100!==allowance)return;
 s.points=input.value;s.result=result;
 $('#pairAdvice').innerHTML=pairAdvice(s);
}
function exportRecommendation(){
 const s=pairSnapshot,plan=project.plan,after=panelPairs(plan),original=new Map(s.before);
 const rows=s.result.pairs.map(([lower,upper])=>{
  const current=after.find(p=>p.lower===lower),partner=after.find(p=>p.upper===upper);
  return [s.mode,plan.mode,lower,original.get(lower),current.upper,upper,current.lo,partner.hi,+s.points/100,s.result.mismatch];
 });
 saveCSV('pair-recommendation',[['snapshot_rule','current_rule','lower','snapshot_upper','planned_upper','recommended_upper','lower_tissue','recommended_upper_tissue','allowance','mean_mismatch'],...rows]);
}
// The transfer dialog holds its input and result only while it is open.
const transferColumns='tissue dab_mean dab_sd dab_p10 dab_p50 dab_p75 dab_p90 dab_p95 dab_p99 haem_mean haem_sd haem_p10 haem_p50 haem_p75 haem_p90 haem_p95 haem_p99 share_mean share_sd share_p10 share_p50 share_p75 share_p90 share_p95 share_p99 brown_mean brown_sd brown_p10 brown_p50 brown_p75 brown_p90 brown_p95 brown_p99 density_mean density_sd density_p10 density_p50 density_p75 density_p90 density_p95 density_p99 above_0.05 above_0.1 above_0.2 above_0.4 above_0.65 brown_area relative_dab field_dab_mean field_dab_sd field_dab_p10 field_dab_p50 field_dab_p75 field_dab_p90 field_dab_p95 field_dab_p99 field_share_mean field_share_sd field_share_p10 field_share_p50 field_share_p75 field_share_p90 field_share_p95 field_share_p99 field_brown_mean field_brown_sd field_brown_p10 field_brown_p50 field_brown_p75 field_brown_p90 field_brown_p95 field_brown_p99 field_hot field_spread dab_edge dab_edge90 haem_edge haem_edge90'.split(' ');
function studySchema(type){
 if(type==='device'){
  const source=studySchema('transfer');
  source.title='Tianhao | Labelled source for device calibration';
  source.required=['X','y'];delete source.properties.Z;
  source.properties.kind={const:'breast'};
  source.properties.base.description='Optional. One probability vector per original image file in the order shown, including excluded files.';
  return source;
 }
 const grade={type:'integer',minimum:0,maximum:3};
 const matrix=(low,high,row)=>({type:'array',minItems:low,maxItems:high,items:row});
 const votes={...matrix(4,4,{type:'number',minimum:0,maximum:1}),description:'Four class probabilities in increasing label order. Each row must sum to one.'};
 const optics={...matrix(78,78,{type:'number'}),description:'One numeric row per specimen. Use the 78 optical columns in the order given in x-optical-columns.'};
 const paired={type:'number',minimum:1e-12,maximum:1e12};
 const schema={$schema:'https://json-schema.org/draft/2020-12/schema',type:'object',additionalProperties:false};
 if(type==='robust')return {...schema,title:'Tianhao | Robust tracer panel',required:['prob','lesions'],properties:{
  prob:matrix(4,12,votes),
  lesions:{...matrix(8,600,{type:'object',required:['subject','grade','ratio','reference'],additionalProperties:false,
   properties:{subject:{type:'string',minLength:1,maxLength:48,description:'De-identified subject code. Give all lesions from one subject the same grade.'},grade,ratio:paired,reference:paired}}),
   description:'Use at least two distinct participants per grade. Each lesion has a positive probe ratio and a corresponding reference ratio.'}
 }};
 return {...schema,title:'Tianhao | Optical transfer',required:['X','y','Z','kind'],'x-optical-columns':transferColumns,properties:{
  X:matrix(12,2500,optics),y:{...matrix(12,2500,grade),description:'One training label for each row of X.'},
  Z:matrix(1,3000,optics),base:{...matrix(1,3000,votes),description:'Optional. One initial probability vector for each target row in Z.'},
  domain:{...matrix(12,2500,{type:'integer'}),description:'Optional. One source group identifier for each row of X.'},
  kind:{enum:['breast','atlas'],description:'Use breast for IHC grades or atlas for staining intensities.'}
 }};
}
function devicePayload(files){
 if(!files.length||files.length>3000)throw Error('Choose 1 to 3,000 image files from a single acquisition setting.');
 const word=n=>{const b=new ArrayBuffer(4);new DataView(b).setUint32(0,n);return b;};
 const parts=[word(files.length)];
 let bytes=4;
 for(const [i,f] of Array.from(files).entries()){
  if(!f.size||f.size>24*1024**2)throw Error('File '+i+' must contain 1 byte to 24 MiB.');
  bytes+=4+f.size;
  if(bytes>256*1024**2)throw Error('Choose a batch under 256 MiB, including file lengths.');
  parts.push(word(f.size),f);
 }
 return new Blob(parts,{type:'application/octet-stream'});
}
function opticalCSV(r){
 const row=new Map(r.indices.map((i,j)=>[i,j]));
 const names=['raw_','corrected_'].flatMap(prefix=>r.columns.map(k=>prefix+k));
 return [['file_index','target_index','planes','used','reason','digest',...names],
  ...r.records.map(x=>{
   const j=row.get(x.index);
   return [x.index,j,x.planes,x.used,x.reason,x.digest,...(j===undefined?names.map(()=>''):[...r.raw[j],...r.corrected[j]])];
  })];
}
function calibrationSummary(r,files){
 const row=new Map(r.indices.map((i,j)=>[i,j]));
 const preview=r.records.map(x=>[x.index,esc(files[x.index].name),row.get(x.index)??'—',esc(x.used)+' / '+x.planes,esc(x.reason||'Included')]);
 const warnings=r.warnings.map(s=>'<div class="err">'+esc(s)+'</div>').join('');
 return `<div class="facts">${fact('Applied order',r.order,r.mode==='raw'?'As stored':r.mode==='auto'?'Automatic':'Manual')}
 ${fact('Channel vote',pc(r.confidence),'Evidence strength')}${fact('Optical density',fmt(r.gain,3)+' ×','Applied gain')}
 ${fact('Retained',r.indices.length+' / '+files.length,'Target files')}</div>
 <small>Median vote ${fmt(r.score,3)} · agreement ${pc(r.agreement)} · density ${fmt(r.density,3)} · chromatic IQR ${fmt(r.chromaIQR,3)}. Verify the order on a known control.</small>
 ${warnings}<small>Indices begin at zero. The browser keeps the file names here. Matching exports use indices and pixel digests.</small>
 ${table(['File','Local name','Target','Used / total planes','Status'],preview)}`;
}
function deviceDialog(){
 modal('Device calibration',`<div class="device stack">
 <div class="between"><div class="kicker">01 · Incoming images</div>${btn('transferStudy','Transfer study','layers','tiny')}</div>
 <p>Select one breast HER2 acquisition batch. Use one de-identified file per observation. TIFF planes are evaluated together. Separate different scanners or channel conventions.</p>
 <div class="study-form">
 <label>Target images<input id="deviceFiles" type="file" multiple accept=".png,.jpg,.jpeg,.tif,.tiff"></label>
 <label class="mode">Channel handling<select id="deviceMode">
 <option value="auto">Auto · detect &amp; correct</option><option value="rgb">RGB · adjust density</option>
 <option value="bgr">BGR · swap &amp; adjust</option><option value="raw">Raw · as stored</option></select></label>
 <button class="primary" id="calibrate" disabled>Calibrate batch</button></div>
 <small>Up to 24 MiB per file and 256 MiB per batch · 16 planes per TIFF · local processing</small>
 <div id="deviceStatus" role="status"></div>
 <section id="deviceResult" class="stack" hidden>
 <div class="between"><h3>Calibration report</h3><div class="row">
 <button class="soft" id="deviceJSON">Report JSON</button><button class="soft" id="deviceCSV">Optical CSV</button></div></div>
 <div id="deviceSummary" class="stack"></div>
 <div class="kicker">02 · Four-grade transfer</div>
 <p>Use the corrected target rows with a labelled source. Supply <code>X</code> and <code>y</code> in transfer schema order. Optional fields are <code>domain</code>, <code>kind</code> (breast) and <code>base</code> (one probability vector per input file in the order above).</p>
 <div class="study-form">
 <label>Source JSON<input id="deviceSource" type="file" accept=".json,application/json"></label>
 ${btn('studySchema','Source schema','download','tiny',false,'device')}
 <button class="primary" id="deviceTransfer" disabled>Run transfer</button></div>
 <small>Omit Z from this file. The combined study must fit within 24 MiB.</small>
 <div id="deviceTransferStatus" role="status"></div>
 <div id="studyResult" class="stack" hidden><div class="between"><h3>Target probabilities</h3>${btn('saveTransfer','Result JSON','download','soft')}</div>
 <div id="studySummary" class="stack"></div></div>
 </section></div>`,true);
 const files=$('#deviceFiles'),mode=$('#deviceMode'),calibrate=$('#calibrate'),status=$('#deviceStatus');
 const source=$('#deviceSource'),run=$('#deviceTransfer'),transferStatus=$('#deviceTransferStatus');
 const results=$('#deviceResult'),summary=$('#deviceSummary'),save=$('[data-action="saveTransfer"]');
 let report;
 function clearTransfer(){
  $('#error').hidden=$('#studyResult').hidden=true;save.output=null;
  $('#studySummary').replaceChildren();transferStatus.textContent='';
  run.disabled=!source.files.length;
 }
 function reset(){
  report=null;source.value='';clearTransfer();summary.replaceChildren();results.hidden=true;
  calibrate.disabled=!files.files.length;
  status.textContent=calibrate.disabled?'':files.files.length+' files selected. Ready to calibrate.';
 }
 files.onchange=mode.onchange=reset;source.onchange=clearTransfer;
 $('#deviceJSON').onclick=()=>download('Tianhao-calibration.json',JSON.stringify(report),'application/json');
 $('#deviceCSV').onclick=()=>saveCSV('optical',opticalCSV(report));
 calibrate.onclick=async()=>{
  reset();files.disabled=mode.disabled=calibrate.disabled=true;
  status.textContent='Evaluating image planes and channel order…';
  try{
   const result=await call('device?mode='+mode.value,devicePayload(files.files),true);
   if(!files.isConnected)return;
   summary.innerHTML=calibrationSummary(result,files.files);report=result;
   results.hidden=false;status.textContent='Calibration complete. Export before closing.';
   results.scrollIntoView({block:'nearest'});
  }catch(e){if(files.isConnected){status.textContent='';fail(e);}}
  finally{files.disabled=mode.disabled=calibrate.disabled=false;}
 };
 run.onclick=async()=>{
  clearTransfer();files.disabled=mode.disabled=calibrate.disabled=source.disabled=run.disabled=true;
  transferStatus.textContent='Estimating grade probabilities…';
  try{
   const file=source.files[0],limit=24*1024**2;
   if(!file?.size||file.size>limit)throw Error('Choose a non-empty JSON file up to 24 MiB.');
   const buffer=await file.arrayBuffer();if(!source.isConnected)return;
   let data;
   try{data=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(buffer));}
   catch{throw Error('Check the JSON syntax and UTF-8 encoding.');}
   if(!data||typeof data!=='object'||Array.isArray(data)||'Z' in data||('kind' in data&&data.kind!=='breast'))
    throw Error('Use a breast source JSON file without Z. The batch supplies all target rows.');
   data.kind='breast';data.Z=report.corrected;studyType(data);
   if(data.base!==undefined){
    if(!Array.isArray(data.base)||data.base.length!==report.records.length)throw Error('Supply one base row per original file.');
    if(data.base.some(p=>!Array.isArray(p)||p.length!==4||p.some(x=>!Number.isFinite(x)||x<0)||Math.abs(p.reduce((a,b)=>a+b,0)-1)>1e-6))
     throw Error('Provide four nonnegative probabilities summing to one for every input file.');
    data.base=report.indices.map(i=>data.base[i]);
   }
   if(new Blob([JSON.stringify(data)]).size>limit)throw Error('The combined transfer exceeds 24 MiB.');
   const answer=await call('transfer',data);
   if(!source.isConnected)return;
   $('#studySummary').innerHTML=studySummary('transfer',answer);
   save.output={type:'transfer',answer:{...answer,calibration:report}};
   $('#studyResult').hidden=false;transferStatus.textContent='Transfer complete. Predictions CSV includes original file indices.';
   $('#studyResult').scrollIntoView({block:'nearest'});
  }catch(e){if(source.isConnected){transferStatus.textContent='';fail(e);}}
  finally{files.disabled=mode.disabled=calibrate.disabled=source.disabled=run.disabled=false;}
 };
}
function transferDialog(){
 modal('Transfer study',`<p>Choose an analysis by loading one JSON file. Calculations run on this computer, separately from the current panel. Download the result before closing.</p>
 <div class="between"><strong>Start from target images</strong>${btn('deviceStudy','Device calibration','layers','soft')}</div>
 <div class="duo study-guides">
 <section><div class="kicker">Optical transfer</div><h3>Estimate class probabilities</h3>
 <p>Supply labelled <code>X</code> and <code>y</code>, unlabelled <code>Z</code> and a <code>kind</code> of breast or atlas. Each optical row uses 78 measurements in schema order.</p>
 ${btn('studySchema','Transfer schema','download','tiny',false,'transfer')}</section>
 <section><div class="kicker">Robust tracer panel</div><h3>Reserve two per arm</h3>
 <p>Supply <code>prob</code> for 4–12 breast specimens and paired <code>lesions</code>. Use at least two participants per grade. Each profile omits one participant.</p>
 ${btn('studySchema','Panel schema','download','tiny',false,'robust')}</section></div>
 <div class="study-form"><label>Study file<input id="transferFile" type="file" accept=".json,application/json" aria-describedby="studyHint"></label>
 ${btn('runTransfer','Run study','next','primary',true)}</div>
 <small id="studyHint">UTF-8 JSON · up to 24 MiB · use de-identified records. Both schemas contain field definitions only.</small>
 <div id="studyStatus" role="status" aria-live="polite"></div>
 <section id="studyResult" class="stack" hidden><div class="between"><h3 id="studyTitle"></h3>${btn('saveTransfer','Result JSON','download','soft')}</div>
 <div id="studySummary" class="stack"></div></section>`,true);
 const input=$('#transferFile');
 input.addEventListener('change',()=>{
  $('#error').hidden=true;$('#studyResult').hidden=true;$('#studySummary').replaceChildren();
  $('[data-action="saveTransfer"]').output=null;
  const file=input.files[0];
  $('[data-action="runTransfer"]').disabled=!file;
  $('#studyStatus').textContent=file?'Ready to analyse on this computer.':'';
 });
}
function studyType(data){
 if(!data||typeof data!=='object'||Array.isArray(data))throw Error('Choose one JSON object for a transfer study or a tracer panel.');
 const robust='prob' in data||'lesions' in data;
 const type=robust?'robust':'transfer',schema=studySchema(type);
 if(schema.required.some(k=>!(k in data)))throw Error('Required fields for this file are '+schema.required.join(', ')+'.');
 if(Object.keys(data).some(k=>!Object.hasOwn(schema.properties,k)))throw Error('Unexpected fields. Use one schema per file and omit extra columns.');
 if(robust){
  if(!Array.isArray(data.prob)||!Array.isArray(data.lesions))throw Error('Supply arrays for prob and lesions.');
 }else{
  if(!['breast','atlas'].includes(data.kind))throw Error('Choose breast or atlas for kind.');
  if(![data.X,data.y,data.Z].every(Array.isArray))throw Error('Supply arrays for X, y and Z.');
  if(data.y.length!==data.X.length)throw Error('Supply one training label per source row.');
 }
 return type;
}
function transferRows(a){
 const breast=a.kind==='breast';
 const names=breast?['0','1+','2+','3+']:['Negative','Weak','Moderate','Strong'];
 const rows=a.prob.map((p,i)=>{
  const top=names[p.indexOf(Math.max(...p))];
  const gap=100*(p[2]-Math.max(p[0],p[1],p[3]));
  return {i,p,top,gap};
 });
 return {breast,names,rows};
}
function transferCSV(a){
 const {breast,names,rows}=transferRows(a);
 const columns=breast?['p0','p1plus','p2plus','p3plus']:names.map(v=>'p_'+v.toLowerCase());
 return [['index','kind',...columns,'leading_class',...(breast?['margin_2plus_pp']:[])],
  ...rows.map(({i,p,top,gap})=>[i,a.kind,...p,top,...(breast?[gap]:[])])];
}
function studySummary(type,a){
 if(type==='robust'){
  const summary=fact('Lower indices',a.lower.join(', '))+fact('Upper indices',a.upper.join(', '))+fact('Worst regret',fmt(a.regret,5));
  return `<div class="facts">${summary}</div><p>Indices start at 0 in the supplied probability matrix. Worst regret measures the largest loss of arm separation relative to the best panel for each profile.</p><small>${a.regrets.length} profiles · the JSON lists probe and paired contrast in that order for each omitted subject, sorted by subject code.</small>`;
 }
 const {breast,names,rows}=transferRows(a);
 const preview=rows.slice(0,8).map(({i,p,top,gap})=>[i,...p.map(n=>pc(n,2)),'<strong>'+top+'</strong>',...(breast?[fmt(gap,2)]:[])]);
 return `<div class="facts">${fact('Source rows',a.source)}${fact('Target rows',a.target)}${fact('Label scale',a.kind==='atlas'?'Intensity':'IHC grade')}</div>
 <div class="between"><strong>Four-category transfer</strong>${btn('saveTransferCSV','Predictions CSV','download','soft')}</div>
 <small>First ${preview.length} of ${rows.length} target rows · indices start at 0. Both exports include every row.</small>
 ${table(['Index',...names,'Leading',...(breast?['2+ margin (pp)']:[])],preview)}
 <small>Leading class uses unrounded values, with ties resolved in column order.${breast?' The margin is the probability of 2+ minus the largest competing probability, in percentage points.':''}</small>`;
}
async function runTransfer(){
 const input=$('#transferFile'),file=input?.files[0],button=$('[data-action="runTransfer"]');
 if(!file||button.disabled)return;
 const status=$('#studyStatus'),result=$('#studyResult'),save=$('[data-action="saveTransfer"]');
 const limit=24*1024**2;
 result.hidden=true;save.output=null;$('#error').hidden=true;
 input.disabled=button.disabled=true;
 status.textContent='Checking the input file…';
 try{
  if(!file.size||file.size>limit)throw Error('Choose a non-empty JSON file up to 24 MiB.');
  const buffer=await file.arrayBuffer();
  if(!input.isConnected)return;
  let data;
  try{data=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(buffer));}
  catch{throw Error('Check the JSON syntax and UTF-8 encoding.');}
  const type=studyType(data);
  status.textContent=type==='robust'?'Comparing tracer panels…':'Estimating target probabilities…';
  const answer=await call(type,data);
  if(!input.isConnected)return;
  $('#studySummary').innerHTML=studySummary(type,answer);
  $('#studyTitle').textContent=type==='robust'?'Robust tracer panel':'Target probabilities';
  save.output={type,answer};result.hidden=false;
  status.textContent='Analysis complete.';
  result.scrollIntoView({block:'nearest'});
 }catch(err){
  if(input.isConnected){status.textContent='';fail(err);}
 }finally{input.disabled=button.disabled=false;}
}

function panelPage(){
 let p=project.plan,n=units(),kmax=Math.floor(n/2),a=project.assay,lock=locked();
 const h=heading('Control design  /  Specimen level','Panel design','Reserve two opposing arms and pair controls by tissue coverage.',btn('transferStudy','Transfer study','layers','soft')+btn('exportPanel','Export ranking','download','',!p)+btn(lock?'nav':'lock',lock?'Go to readout':'Lock & blind',lock?'next':'lock','primary',!p||p.flat,3));
 let c=`<div class="panel-controls"><label>Selection profile<select id="mode" ${lock?'disabled':''}>${Object.entries(modes).filter(([k])=>!['reference','contrast'].includes(k)||a.reference).map(([k,v])=>choice(k,k==='probe'&&a.original?'HP-Ark2 ranks':k==='reference'&&a.original?'FDG ranks':v,k===project.mode)).join('')}</select></label><label>Pairs<input id="k" type="number" min="1" step="1" max="${Math.max(1,kmax)}" value="${p?project.k:Math.min(project.k,Math.max(1,kmax))}" ${lock?'disabled':''}></label>${btn('build','Build panel','panel','primary',lock||!kmax)}</div>
 <div class="facts">${fact('Active images',included().length)}${fact('Distinct units',n)}${fact('Pair capacity',kmax)}</div>`;
 if(p)c+=`${drawRanks(p)}<div class="between">${label('Lower · '+p.k)}<span class="chip">Reserve · ${p.n-2*p.k}</span>${label('Upper · '+p.k,'rust')}</div>
 <div class="facts">${fact('Arm gap',fmt(p.gap),'Mean index difference')}${fact('Tissue mismatch',pc(p.mismatch),'Mean absolute difference')}${fact('Smallest cut gap',fmt(Math.min(...p.cuts),4),'Review near ties')}</div>
 ${p.boundary_tie?`<div class="notice amber">${p.flat?'No score contrast. Blinding is unavailable.':'A boundary contains equal scores. Selection uses specimen digest order within ties.'}</div>`:''}`;
 else c+=`<div class="empty sheet">${icon('panel',34)}<h2>${n<2?'Add two or more specimens':'Choose a pair budget'}</h2><p>${n<2?'Load your images or open the development set to compare panels.':'Each specimen contributes to one arm at most. Repeated images share equal weight within a specimen.'}</p>${n<2?btn('nav','Open studio','prev','',false,0):''}</div>`;
 let side=p?box('Allocation sensitivity','chart',`<p>Selected specimens that retain their original arm under a different rule.</p>
 ${table(['Alternative','Retained','Reversed'],[['ordinal','Ordinal IHC'],['brown','Brown area'],['probe','Probe ranks'],['reference','Comparator'],['contrast','Rank contrast'],['other','Other scale']].filter(([k])=>k!==p.mode&&p.compare[k]).map(([k,t])=>[t,`${p.compare[k].same} / ${2*p.k}`,p.compare[k].flipped]))}
 ${p.mode==='ordinal'?'':`<div class="notice"><b>Subject omission</b><br>${p.cases.filter(c=>c.pair&&c.stability<1).length} of ${2*p.k} selected controls leave their arm in at least one repeat. Each repeat omits one of ${a.subjects} assay subjects.</div>`}
 <h4>Grade weights</h4>${bars(p.weights)}<small>${p.mode==='contrast'?'Each weight equals 0.5 plus half the paired difference between probe and comparator ranks.':'Each weight is a relative grade position. Weights need not sum to one.'}</small>`):
 box('Design logic','layers',`<p>Mean class votes from each specimen are multiplied by the four assay ranks. The resulting index orders the specimens for control selection.</p><p>The ordinal profile uses equally spaced weights. The paired contrast profile weights grades by the difference between probe and comparator ranks. A brown-area rule and another image model provide sensitivity checks.</p><div class="notice">Check the source of each measurement. A high design index is a selection priority, not a measured uptake value.</div>${btn('nav','Check assays','prev','',false,1)}`);
 let ledger=p?`<div class="marg">${box('Specimen ranking','file',`<p class="small">Select a code to review the corresponding image. Stability is the share of subject omissions retaining the same arm.</p>
 ${table(['Code','Images','Tissue','IHC index','Design index','Arm','Pair','Stability'],p.cases.map(r=>[btn('find',r.unit,'','link',false,r.unit),r.n,pc(r.tissue),fmt(r.expected),fmt(r.score,4),label(r.arm,r.arm==='upper'?'rust':''),r.pair||'—',pc(r.stability)]))}`)} </div>`:'';
 return h+`<div class="split">${box('Allocation','panel',c,label(sname(project.scale)))}${side}</div>
 <section class="card marg pad stack" id="continuity">${continuityPage(p)}</section>${ledger}`;
}
function resultsBlock(b){
 if(!b.paired)return '';
 return `<div class="notice"><b>Paired channels</b><p>Both channels use the same complete pairs. The last row subtracts the comparator log₂ ratio from the probe log₂ ratio within each pair.</p></div>${table(['Contrast','Median','Up / down','Sign p'],[['Probe',b],['Comparator',b.comparator],['Difference',b.interaction]].map(([t,c])=>[t,fmt(c.median,4),c.up+' / '+c.down,c.sign_p==null?'—':c.sign_p<.0001?'&lt;0.0001':fmt(c.sign_p,4)]))}`;
}
function pairTable(b){
 return b.paired?table(['Pair','Lower','Upper','log₂ ratio','Ref. log₂ ratio','Difference'],b.pairs.map(r=>[r.pair,fmt(r.lower,4),fmt(r.upper,4),sign(r.delta),sign(r.reference),sign(r.difference)])):table(['Pair','Lower','Upper','log₂ ratio'],b.pairs.map(r=>[r.pair,fmt(r.lower,4),fmt(r.upper,4),sign(r.delta)]));
}
function readout(){
 const k=project.key,b=project.back;
 const h=heading('Blinded return  /  Paired signals','Signal readout','Reconcile returned measurements by token and inspect complete pairs.',
 btn('report','Open report','file','',!project.items.length)+btn('signals','Import signals','upload','primary',!k));
 if(!k)return h+`<div class="card empty" style="min-height:430px">${icon('lock',38)}<h2>Reserve the panel first</h2><p>Lock the selection to create a randomised plate map, a separate assignment key and a token-matched signal sheet.</p>${btn('nav','Go to panel design','panel','primary',false,2)}</div>`;
 let out=b?`<div class="facts">${fact('Complete pairs',b.complete+' / '+(k.length/2))}${fact('Median log₂ ratio',fmt(b.median),'Upper / lower')}${fact('Sign test',b.sign_p==null?'—':b.sign_p<.0001?'<0.0001':fmt(b.sign_p,4),'Two-sided, ties omitted')}</div>
 <div class="between">${label(`${b.up} higher`)}${label(`${b.down} lower`,'rust')}<span class="chip">${b.ties} ties</span><span class="chip">${k.length-b.signals} missing</span></div>
 ${resultsBlock(b)}${pairTable(b)}
 <div class="row">${btn('results','Export pairs','download','tiny')}${btn('clearSignals','Clear readings','reset','tiny')}</div>`:
 `<div class="empty sheet">${icon('chart',35)}<h2>Awaiting measured signals</h2><p>Return a CSV with <code>token,signal</code>. Add <code>reference</code> to measure a paired comparator. Position is optional. Leave missing readings blank in both channels. Use positive signals on a common scale.</p>${btn('sheet','Download blank sheet','download','primary')}</div>`;
 return h+`<div class="split">${box('Paired contrast','chart',out+`<p class="small">The exact sign test compares non-tied complete pairs against equal sign probabilities. Independent pairs are required. Missing signals are never imputed.</p>`,label('Locked'))}
 <div class="stack">${box('Assignment files','lock',`<p>${k.length} random tokens · ${k.length/2} matched pairs</p>
 ${option('sheet','download','Blind signal sheet','Positions and tokens only. Supply to the reader.')}
 ${option('double','layers','Two-channel sheet','Add a matched comparator for each token.')}${option('key','key','Private assignment key','Specimen, position, pair and arm. Keep separate.')}
 ${option('save','save','Save the locked project','Includes images and the key. Store privately.')}
 <div class="notice amber">Closing this session discards unsaved assignments. Project files contain the complete allocation.</div>`)}</div></div>`;
}


function projectDialog(){
 modal('Project',`<div class="notice">${project.items.length} images · ${units()} active units · ${sname(project.scale)}${dirty?' · Unsaved changes':''}</div>
 ${option('save','save','Save a private project','Lossless analysis pixels, codes, masks, assay values, assignments and readings. No API key or original filenames.')}
 ${option('open','folder','Open a project','Recompute image measurements and verify the allocation.')}
 ${option('overlap','layers','Check for reused images','Compare private pixel fingerprints and review training-image matches.')}${option('exportImages','download','Export measurements','Image-level CSV with provenance, quality flags and votes.')}
 ${option('report','file','Create a report','Open a self-contained report in a new tab for printing or saving.')}
 ${option('help','book','Read the field guide','Learn the methods, formats and recommended order of operations.')}
 ${btn('new','New project','reset','danger')}`);
}
function overlapDialog(result=null){
 const rows=project.items;
 if(!rows.length)throw Error('Load tissue images before checking fingerprints.');
 matchSet=result?new Set(result.duplicates):null;
 const q=rows.filter(i=>i.demo||matchSet?.has(i.data.digest));
 modal('Image overlap',`<p>Tianhao compares SHA-256 fingerprints of the resized RGB pixels before masking. Pixel matches can identify exact reuse, including a file renamed across studies. Cropped, rotated or recompressed images may differ.</p>
 <div class="facts">${fact('Current images',rows.length)}${fact('Training matches',rows.filter(i=>i.demo).length)}${fact('Catalogue matches',matchSet?matchSet.size:'—')}</div>
 <div class="row">${btn('importPrints','Compare a list','upload','primary')}${btn('exportPrints','Export fingerprints','download')}</div>
 ${result?`<p class="small">Compared with ${result.unique} distinct fingerprints from ${result.rows} entries.</p>`:''}
 ${q.length?`<div style="max-height:28vh;overflow:auto">${table(['Image','Unit','Source','Status'],q.map(i=>[esc(i.name),esc(i.unit),[i.demo?'Training':'',matchSet?.has(i.data.digest)?'List':''].filter(Boolean).join(' + '),i.on?'Active':'Held']))}</div>
 <div class="row">${btn('holdMatches','Hold matched units','minus','soft',locked())}${btn('exportMatches','Export audit','download')}</div>`:'<div class="notice">No matches to the sources checked.</div>'}
 <small>Hold removes all fields belonging to a matched unit from selection. Use the studio to reinstate individual images. Keep fingerprint lists private.</small>`,true);
}
function save(){
 const p=project;
 const obj={version:config.version,scale:p.scale,assay:p.a,ligands:p.l,mode:p.mode,k:p.k,serial:p.serial,planned:!!p.plan,key:p.key,signals:p.signals,
 items:p.items.map(r=>({unit:r.unit,on:r.on,digest:r.data.digest,pixels:r.data.preview,excluded:r.data.excluded}))};
 if(obj.items.reduce((n,i)=>n+i.pixels.length,0)>225e6)throw Error('This image set exceeds the project file limit. Export the measurement table and split future projects into smaller batches.');
 download('Tianhao-private.tianhao',JSON.stringify(obj),'application/json');
 dirty=false;render();close();blink('Download started. Confirm the private file is saved before closing.');
}
function validCode(s){return typeof s==='string'&&/^[\p{L}\p{N}_][\p{L}\p{N}_ .()+-]{0,47}$/u.test(s);}
async function openProject(f){
 if(f.size>245e6)throw Error('This project is too large to load.');
 busy('Checking private project');
 let d;try{d=JSON.parse(await f.text());}catch{throw Error('Choose a Tianhao project file.');}
 if(d?.version!==config.version||!['field','overview'].includes(d.scale)||!Array.isArray(d.items)||d.items.length>600||typeof d.planned!=='boolean'||!Object.hasOwn(modes,d.mode)||!Number.isSafeInteger(d.k)||d.k<1||d.k>300||typeof d.signals!=='string'||!Number.isSafeInteger(d.serial)||d.serial<0||d.serial>1e7)throw Error('Check the project version and header.');
 const a=d.assay,l=d.ligands,assay=await call('profile',{assay:a}),ligands=await call('ligands',{ligands:l});
 if(['reference','contrast'].includes(d.mode)&&!assay.reference)throw Error('Missing comparator.');
 const p={scale:d.scale,a,l,assay,ligands,items:[],mode:d.mode,k:d.k,key:null,signals:'',back:null,serial:d.serial,plan:null};
 const known=new Set();
 for(const [i,r] of d.items.entries()){
  busy('Verifying analysis pixels',i+1,d.items.length,true);
  if(stop)throw Error('Project load cancelled. The previous project is unchanged.');
  if(!validCode(r.unit)||r.unit!==r.unit.trim()||typeof r.on!=='boolean'||!Array.isArray(r.excluded)||r.excluded.length>144||r.excluded.some(i=>!Number.isInteger(i)||i<0||i>143)||new Set(r.excluded).size!==r.excluded.length)throw Error('Check the specimen code or mask.');
  const raw=png(r.pixels),data=await analyseBlob(raw,d.scale,r.excluded,true);
  if(data.digest!==r.digest||known.has(data.digest))throw Error('Duplicate or changed analysis pixels.');
  known.add(data.digest);
  const base=r.excluded.length?(await analyseBlob(raw,d.scale,[],true)).expected:data.expected;
  p.items.push({unit:r.unit,on:r.on,data,base,demo:data.example,name:`Image ${i+1}`});
 }
 if(d.planned){
  if(d.key){const result=await call('restore',{...payload(p),key:d.key});p.plan=result.plan;p.key=result.key;}
  else p.plan=await call('plan',payload(p));
 }else if(d.key)throw Error('Allocation has no panel.');
 if(d.signals){
  if(!p.key)throw Error('Signals require a locked panel.');
  p.back=await call('readback',{key:p.key,signals:d.signals});p.signals=d.signals;
 }
 project=p;dirty=false;resetView();jump(p.key?3:p.plan?2:0);blink('Project reopened and recomputed.');
}
function exportImages(){
 if(!project.items.length)throw Error('Add an image first.');
 saveCSV('measurements',[['image','unit','active','scale','sha256','development_example','analysis_width','analysis_height','excluded_fields','tissue_fraction','tissue_pixels','valid_fields','dab','brown_fraction','p0','p1','p2','p3','index','unmasked_index','entropy','features_outside','other_p0','other_p1','other_p2','other_p3','flags'],
 ...project.items.map(({unit,on,demo,base,data:d},i)=>[i+1,unit,+on,d.scale,d.digest,+demo,d.shape[1],d.shape[0],d.excluded.map(coord).join('|'),d.tissue,d.pixels,d.valid,d.mean,d.brown,...d.prob,d.expected,base,d.entropy,d.outside,...d.alternative,d.flags.join('|')])]);close();
}
function report(){
 if(!project.items.length)throw Error('Load tissue images to start a report.');
 const p=project,a=p.assay,plan=p.plan,r=p.back,l=p.ligands,q=v=>v==null?'—':Number(v).toPrecision(5);
 const win=window.open('','_blank');
 if(!win)throw Error('Allow local report pop-ups or export the measurement table.');
 const f=win.document;win.opener=null;f.title='Tianhao · laboratory report';
 const sheet=f.createElement('style');sheet.textContent='body{max-width:960px;margin:32px auto;padding:10px;font:16px/1.45 Georgia,serif;color:#102d30}table{width:100%;font:14px Arial;text-align:right;border-collapse:collapse}td,th{border-bottom:1px solid #aaa;padding:7px;overflow-wrap:anywhere}h2{break-after:avoid;color:#164942}tr{break-inside:avoid}td:first-child,th:first-child{text-align:left}.scroll{overflow:auto}small{font:14px Arial} @page{margin:18mm}@media print{body{color:black;font-size:11pt;margin:0;padding:0}table{font-size:9pt}.scroll{overflow:visible}}';f.head.append(sheet);
 f.body.innerHTML=`<small>TIANHAO  /  ${esc(config.version)}  ·  RESEARCH USE  ·  PRIVATE REPORT</small><h1>Peptide imaging control panel</h1>
 <p>${sname(p.scale)} · ${p.items.length} images · ${units()} active units · ${p.items.filter(i=>i.demo).length} development examples.</p>
 <h2>Imaging evidence</h2><p>${a.original?'Shi et al. (2023), doi:10.1186/s12967-022-03865-y. HP-Ark2 and FDG.':'Imported series.'} ${a.rows} rows aggregated to ${a.subjects} subjects. Mean relative ranks weight the four image votes. The index orders specimens for control selection.</p>
 ${table(['IHC','Subjects','Median ratio','Rank','Omit min','Omit max','Comparator rank'],a.counts.map((n,i)=>[grade(i),n,q(a.probe.medians[i]),q(a.probe.weights[i]),q(a.probe.lo[i]),q(a.probe.hi[i]),q(a.reference?.weights[i])]))}
 <h2>Image measurements</h2>${table(['Unit','Use','Tissue','DAB','Index','Masked tiles','Flags'],p.items.map(({unit,on,data:d})=>[esc(unit),on?'Yes':'Held',pc(d.tissue),q(d.mean),q(d.expected),esc(d.excluded.map(coord).join(' '))||'—',esc(d.flags.join(', '))||'—']))}
 ${plan?`<h2>Allocation · ${modes[plan.mode]}</h2><p>${plan.k} pairs · mean gap ${q(plan.gap)} · mean absolute tissue mismatch ${pc(plan.mismatch)}. ${plan.boundary_tie?'Digest order resolves ties at a boundary.':''} ${p.key?'Assignment locked.':'Provisional allocation.'}</p>
 ${table(['Unit','Arm','Pair','Index','Stability'],plan.cases.map(c=>[esc(c.unit),c.arm,c.pair||'—',q(c.score),pc(c.stability)]))}`:''}
 ${r?`<h2>Measured return</h2><p>${r.complete} complete pairs, ${p.key.length-r.signals} missing signals. Median log₂ ratio ${q(r.median)}. Two-sided sign test p = ${q(r.sign_p)}. ${r.ties} ties omitted from the test.</p>${resultsBlock(r)}${pairTable(r)}`:''}
 <h2>Separate ligand audit</h2><p>${l.original?'Geng et al. (2016), doi:10.7150/thno.14302.':'Imported measurements.'} ${l.concordant} concordant, ${l.discordant} reversed, ${l.ties} tied comparisons.</p>
 ${table(['Candidate','Energy','Kᴅ (nM)','pKᴅ'],l.rows.map(c=>[esc(c.name),q(c.energy),q(c.kd),q(c.pkd)]))}
 <h2>Interpretation</h2><p>The selection index combines an optical classification model with a grade profile. Tissue and assay cohorts originate separately. Signals in the measured return come from the supplied token file. Use the source slides and study protocol for interpretation.</p>
 <small>Image models · ADEL doi:10.5281/zenodo.15872690 and HER2-IHC-40x doi:10.5281/zenodo.15179608. See the private measurement export for pixel digests and class votes.</small>`;
 close();
}
function summary(){
 const p=project,a=p.assay,t=p.plan;
 return {images:p.items.length,masked:p.items.filter(i=>i.data.excluded.length).length,flagged:p.items.filter(i=>i.data.flags.length).length,
 cases:units(),pairs:t?.k||0,alternative_changed:t?2*t.k-t.compare.other.same:0,unstable:t?t.cases.filter(r=>r.stability!=null&&r.stability<1).length:0,
 subjects:a.subjects,minimum_stratum:Math.min(...a.counts),ties_at_cut:t?.boundary_tie?1:0,candidates:p.ligands.rows.length,reversals:p.ligands.discordant,
 complete_pairs:p.back?.complete||0,returned:p.back?.signals||0};
}
function connect(){
 const [origin,model]=config.providers[provider],known=modelSettings[provider]||{};
 modal('Model review',`<p>Prioritise three verified review cards. The model receives aggregate counts and card text. Numerical results stay fixed.</p>
 <div class="duo"><label>Provider<select id="provider">${Object.keys(config.providers).map(k=>choice(k,k,provider===k)).join('')}</select></label><label>Model ID<input id="model" spellcheck="false" autocomplete="off" value="${esc(known.model||model)}"></label></div>
 <label>Base URL<input id="base" autocomplete="off" value="${esc(origin||known.base||'')}" placeholder="https://provider.example/v1" ${provider==='Custom'?'':'readonly'}></label>
 <div><label for="secret">API key · this request only</label><div class="edit"><input type="password" spellcheck="false" id="secret" autocomplete="new-password" placeholder="${provider==='Ollama'?'Optional on this computer':'Paste a provider key'}">${btn('show','Show','eye')}</div></div>
 <label>Review focus<select id="focus">${[['controls','Control allocation'],['quality','Stain quality and scale'],['probe','Assay evidence'],['return','Returned signals']].map(([v,t])=>choice(v,t,v===focus)).join('')}</select></label>
 <div class="notice"><b>Only send to a provider you trust.</b> Verify the destination first. The provider receives your model ID and the text below. Service charges may apply. No images, specimen codes or raw signals are included.</div>
 <details><summary>Inspect the exact prompt</summary><pre id="preview">Preparing locally…</pre></details>
 <div class="row">${btn('ask','Send for review','next','primary')}${btn('close','Close')}</div>
 <div id="cards" class="stack">${lastReview?displayReview(lastReview):''}</div>`);
 refreshPrompt().catch(fail);
}
async function refreshPrompt(){
 const node=$('#preview'),f=focus,r=await call('preview',{summary:summary(),focus:f});
 if(node&&node.isConnected&&focus===f)node.textContent=r.prompt;
}
function displayReview(result){return `<div class="notice"><b>${esc(result.provider)} · ${esc(result.model)} · ${esc(result.focus)}</b><ol>${result.cards.map(s=>`<li>${esc(s)}</li>`).join('')}</ol></div>`;}
async function ask(){
 const model=$('#model').value.trim(),base=$('#base').value.trim(),key=$('#secret').value.trim(),d=$('#cards'),focusAt=focus,who=provider,rev=revision;
 $('#secret').value='';$('#secret').type='password';
 if(!base||!model)throw Error('Enter the provider URL and model ID.');
 if(!key&&!/^http[s]?:\/\/(?:localhost|127\.0\.0\.1)([:/]|$)/.test(base))throw Error('Provide the API key for this request.');
 if(provider==='Custom'&&!confirm(`Send the key and aggregate prompt to ${base} ?`))return;
 modelSettings[who]={model,base};d.innerHTML='<div class="row"><span class="spin"></span> Waiting for the provider…</div>';
 const sendBtn=$('[data-action="ask"]');sendBtn.disabled=true;
 dialog.querySelectorAll('input,select').forEach(el=>el.disabled=true);
 try{
  const res=await call('review',{model,key,base,provider:who,focus:focusAt,summary:summary()});
  if(rev===revision){lastReview={...res,provider:who,model,focus:focusAt};d.innerHTML=displayReview(lastReview);d.scrollIntoView({block:'nearest'});}
 }catch(e){d.innerHTML='';throw e;}
 finally{sendBtn.disabled=false;dialog.querySelectorAll('input,select').forEach(el=>el.disabled=false);}
}
function sources(){
 modal('Methods & sources',`<h3>Two image scales</h3><p>Use overview images with the ADEL model and comparable 40× patches with the field model. Tianhao downsamples the longer side to at most 576 pixels and fits a 12 × 12 grid. White-referenced haematoxylin and DAB optical densities produce 77 descriptors for 192 extremely randomised trees. Class votes give a mean score on the 0–3 scale. The alternate model is a sensitivity check.</p>
 <p>Only tiles with at least 4% tissue and eight tissue pixels contribute to local summaries. Masking reruns optical measurements. Brown area is a foreground fraction. A high mean score does not determine amplification, treatment eligibility or a diagnosis.</p>
 <h3>Control selection</h3><p>After averaging repeated observations per subject, a ratio with average rank r among N subjects receives (r − 0.5) / N. Each IHC category takes its subjects’ mean rank. The dot product of these four values with each specimen’s mean votes orders the controls. Upper and lower sets are disjoint. Pairing in tissue fraction order minimises total absolute tissue mismatch for those sets.</p>
 <h3>Data credits</h3><ul>
 <li>Dunenova et al. ADEL. Development images and overview model. <a target="_blank" rel="noopener noreferrer" href="https://doi.org/10.5281/zenodo.15872690">Zenodo 15872690</a> · CC BY 4.0.</li>
 <li>Nabi et al. HER2-IHC-40x. WSI-based training split, field model. <a target="_blank" rel="noopener noreferrer" href="https://doi.org/10.5281/zenodo.15179608">Zenodo 15179608</a> · CC BY-SA 4.0.</li>
 <li>Shi et al. <a target="_blank" rel="noopener noreferrer" href="https://doi.org/10.1186/s12967-022-03865-y">J Transl Med 2023</a>, Table 1. Reindexed paired ratios and grades · CC BY 4.0.</li>
 <li>Geng et al. <a target="_blank" rel="noopener noreferrer" href="https://doi.org/10.7150/thno.14302">Theranostics 2016</a>. Four published energy and affinity measurements.</li></ul>
 <p class="small">Software · MIT. See the distribution notices for data terms and model provenance.</p>`,true);
}
function help(){
 modal('Field guide',`<ol><li><b>Specimens.</b> Select the scale before adding images. Review the DAB map and the alternate-model difference. Select Mask to exclude a tile. Use Restore to return to the original analysis.</li>
 <li><b>Specimen codes.</b> Group fields from the same unit using identical, case-sensitive codes. Review the batch list before allocation. A held image stays visible but leaves the panel.</li>
 <li><b>Assays.</b> Inspect published ratios or import subject data. Compare one series at a time. Use the separate ligand audit to count ranking reversals.</li>
 <li><b>Panel.</b> Choose a profile and the number of pairs. Check mask effects, tissue mismatch, boundary ties and omission sensitivity. Lock the panel and save the private project.</li>
 <li><b>Readout.</b> Send the blank sheet to the reader. Keep the assignment key separate. Import the sheet with positive measurements to compare matched arms.</li></ol>
 <div class="notice">Use Project → Check for reused images to compare pixel fingerprints across projects. Use the optional Model &amp; API control to prioritise review checks. Analysis and file export work offline. End session stops the local service.</div>
 <div class="row">${btn('sources','Methods & sources','book')}${btn('transferStudy','Transfer study','layers','soft')}${btn('close','Back to work','next','primary')}</div>`,true);
}


async function updateAssay(s){
 const a=await call('profile',{assay:s});project.a=s;project.assay=a;
 project.mode=a.probe.flat?'ordinal':'probe';channel='probe';changed();render();blink('Imaging profile recalculated.');
}
async function updateLigands(s){
 const l=await call('ligands',{ligands:s});project.l=s;project.ligands=l;changed(false);render();blink('Ligand comparisons recalculated.');
}
function format(a){
 modal(a?'Imaging ratios':'Ligand measurements',
 `<p>${a?'Use one row per measurement, with a stable, pseudonymous subject code. Provide at least two subjects in each grade. Repeat rows are averaged within a subject. A reference column is optional and must be complete if present.':'Use one row per candidate. Enter energies from one computational protocol and positive measured dissociation constants in nanomolar units. Lower values in both columns indicate a stronger interaction.'}</p>
 <pre>${a?'subject,grade,ratio,reference':'candidate,energy,kd_nm'}</pre>
 <p>UTF-8 CSV · comma separated · decimal point · up to ${a?600:200} rows. Keep identifiers short and remove personal information.</p>
 ${btn(a?'templateA':'templateL','Download header','download','primary')}`);
}
function mapCodes(){
 modal('Batch specimen codes',`<p>Assign a shared code to replicate images. Codes are case-sensitive. Use de-identified codes throughout.</p>
 <div style="max-height:46vh;overflow:auto">${table(['Image','Specimen code'],project.items.map((r,i)=>[esc(r.name),`<input maxlength="48" aria-label="Image ${i+1} code" class="unitItem" value="${esc(r.unit)}">`]))}</div>
 <div class="row">${btn('applyMap','Apply codes','check','primary')}${btn('close','Cancel')}</div>`,true);
}
function needUnlock(a){
 if(locked()&&['savePairs','comparePairs','pairCSV'].includes(a))throw Error('The panel is locked.');
 if(locked()&&['code','toggle','delete','add','map','applyMap','hot','field','restoreMask','importA','defaultA','build','lock','example'].includes(a))throw Error('Release the existing allocation lock first.');
}
const act=async(a,v,el)=>{
 needUnlock(a);
 const p=project,it=active();
 if($('#error'))$('#error').hidden=true;
 switch(a){
 case 'nav':jump(+v);break;
 case 'project':projectDialog();break;
 case 'close':close();break;
 case 'sources':sources();break;
 case 'help':help();break;
 case 'connect':connect();break;
 case 'ask':await ask();break;
 case 'show':{const field=$('#secret');field.type=field.type==='password'?'text':'password';el.textContent=field.type==='password'?'Show':'Hide';break;}
 case 'new':
  if(!dirty||confirm('Discard unsaved changes and begin a new project?')){const next=await fresh();project=next;resetView();dirty=false;close();jump(0);}
  break;
 case 'save':save();break;
 case 'open':
  if(!dirty||confirm('Replace this workspace after the selected project passes validation?')){close();choose('.tianhao',false,fs=>openProject(fs[0]));}
  break;
 case 'overlap':overlapDialog();break;
 case 'importPrints':choose('.csv,.txt',false,async files=>{
  if(files[0].size>2100000)throw Error('Choose a list of up to 30,000 fingerprints.');
  overlapDialog(await call('overlap',{items:p.items.map(r=>r.data.digest),catalogue:await files[0].text()}));
 });break;
 case 'exportPrints':saveCSV('fingerprints',[['sha256'],...p.items.map(r=>[r.data.digest])]);break;
 case 'exportMatches':saveCSV('overlap',[['unit','sha256','training','catalogue','active'],...p.items.map(r=>[r.unit,r.data.digest,+r.demo,matchSet?Number(matchSet.has(r.data.digest)):null,+r.on])]);break;
 case 'holdMatches':{
  if(locked())throw Error('Release the panel lock first.');
  const set=new Set(p.items.filter(r=>r.demo||matchSet?.has(r.data.digest)).map(r=>r.unit));
  if(!confirm(`Hold every image for ${set.size} matched specimen codes?`))return;
  p.items.forEach(r=>{if(set.has(r.unit))r.on=false;});close();changed();jump(0);break;}
 case 'exportImages':exportImages();break;
 case 'report':report();break;
 case 'add':choose('.png,.jpg,.jpeg,.bmp,.webp,.tif,.tiff',true,fs=>addFiles(fs));break;
 case 'example':await addFiles([],true);break;
 case 'select':current=+v;render();break;
 case 'find':current=p.items.findIndex(i=>i.unit===v&&i.on);view='tissue';jump(0);break;
 case 'view':view=v;render();break;
 case 'hot':await mask(it.data.hot);break;
 case 'restoreMask':await mask(-1);break;
 case 'masklist':
  modal('Field list',`<p>Row letters run from top to bottom. Numbers run from left to right. Review DAB values and restore omitted tiles here.</p>
  <div style="max-height:55vh;overflow:auto">${table(['Tile','Tissue','Mean DAB','Mask'],it.data.grid.map((f,i)=>[coord(i),pc(it.data.region[i]),fmt(f),btn('field',it.data.excluded.includes(i)?'Restore':'Exclude','','tiny',locked(),i)]))}</div>`);
  break;
 case 'field':close();view='mask';await mask(+v);break;
 case 'map':mapCodes();break;
 case 'applyMap':{
  const vals=$$('.unitItem').map(i=>i.value.trim());if(vals.some(v=>!validCode(v)))throw Error('Use up to 48 letters, numbers, spaces, . ( ) + - or _. Start with a letter, digit or underscore.');
  vals.forEach((v,i)=>p.items[i].unit=v);close();changed();render();break;}
 case 'code':{
  const u=$('#unit').value.trim();if(!validCode(u))throw Error('Start with a letter, digit or underscore. Use spaces, . ( ) + - or _ only.');
  it.unit=u;changed();render();blink(`${units()} specimen units active.`);break;}
 case 'toggle':it.on=!it.on;changed();render();break;
 case 'delete':
  if(confirm('Remove the current image from this project?')){p.items.splice(current,1);current=Math.max(0,Math.min(current,p.items.length-1));changed();render();}
  break;
 case 'channel':channel=v;render();break;
 case 'formatA':format(true);break;
 case 'formatL':format(false);break;
 case 'templateA':download('Tianhao-imaging.csv','subject,grade,ratio,reference\r\n','text/csv');break;
 case 'templateL':download('Tianhao-ligand.csv','candidate,energy,kd_nm\r\n','text/csv');break;
 case 'importA':choose('.csv',false,async fs=>updateAssay(await readCSV(fs[0])));break;
 case 'importL':choose('.csv',false,async fs=>updateLigands(await readCSV(fs[0])));break;
 case 'defaultA':await updateAssay(config.assay);break;
 case 'defaultL':await updateLigands(config.ligand);break;
 case 'exportA':download('Tianhao-imaging.csv',p.a,'text/csv');break;
 case 'exportL':download('Tianhao-ligands.csv',p.l,'text/csv');break;
 case 'build':{
  const k=Number($('#k').value),mode=$('#mode').value;
  if(!Number.isInteger(k)||k<1||k>Math.floor(units()/2))throw Error('Enter a whole number of pairs within capacity.');
  const plan=await call('plan',{...payload(),mode,k});p.mode=mode;p.k=k;changed();p.plan=plan;render();break;}
 case 'exportPanel':saveCSV('panel',[['unit','n','mean_tissue','ihc_index','rule','score','arm','pair','stability','member_sha256'],...p.plan.cases.map(c=>[c.unit,c.n,c.tissue,c.expected,p.mode,c.score,c.arm,c.pair,c.stability,c.members.join('|')])]);break;
 case 'deviceStudy':deviceDialog();break;
 case 'transferStudy':transferDialog();break;
 case 'studySchema':download('Tianhao-'+v+'-schema.json',JSON.stringify(studySchema(v),null,2),'application/json');break;
 case 'saveTransferCSV':{
  const out=$('[data-action="saveTransfer"]').output;
  if(out?.type==='transfer'){
   const rows=transferCSV(out.answer),report=out.answer.calibration;
   if(report)rows.forEach((row,i)=>row.push(i?report.indices[i-1]:'file_index'));
   saveCSV('transfer-predictions',rows);
  }
  break;}
 case 'saveTransfer':{
  const out=el.output;
  if(out)download('Tianhao-'+out.type+'-result.json',JSON.stringify(out.answer,null,2),'application/json');
  break;}
 case 'savePairs':{
  const before=panelPairs(p.plan).map(r=>[r.lower,r.upper]);
  pairSnapshot={before,mode:p.plan.mode,name:profileName(p.plan.mode),points:'0',result:null};
  $('#continuity').innerHTML=continuityPage(p.plan);
  $('#pairAllowance').focus({preventScroll:true});break;}
 case 'clearPairs':
  pairSnapshot=null;$('#continuity').innerHTML=continuityPage(p.plan);break;
 case 'comparePairs':await comparePairs();break;
 case 'pairCSV':exportRecommendation();break;
 case 'lock':{
  if(!p.plan||p.plan.flat)throw Error('Build a panel with measurable contrast first.');
  if(!confirm(`Assign ${p.plan.k*2} random tokens and lock this selection?${p.plan.boundary_tie?' A selection boundary contains ties.':''}`))return;
  const result=await call('blind',payload());p.key=result.key;p.plan=result.plan;changed(false);jump(3);break;}
 case 'unlock':
  if(confirm('Remove this key and all returned signals from the workspace? Save the private project first to retain the assignment.')){p.key=null;p.back=null;p.signals='';changed(false);jump(2);}break;
 case 'key':saveCSV('private-key',[['position','token','unit','pair','arm','specimen_sha256'],...p.key.map(r=>[r.position,r.token,r.unit,r.pair,r.arm,r.key])]);break;
 case 'double':saveCSV('paired-sheet',[['position','token','signal','reference'],...p.key.map(r=>[r.position,r.token,'',''])]);break;
 case 'sheet':saveCSV('blind-sheet',[['position','token','signal'],...p.key.map(r=>[r.position,r.token,''])]);break;
 case 'signals':choose('.csv',false,async files=>{
  let signals=await readCSV(files[0]);const back=await call('readback',{key:p.key,signals});
  if(p.back&&!confirm('Replace existing signals with this return file?'))return;
  p.signals=signals;p.back=back;changed(false);render();blink(`${back.complete} complete pairs.`);
 });break;
 case 'results':saveCSV('pairs',[['pair','lower','upper','log2_ratio','ref_lower','ref_upper','ref_log2_ratio','difference'],...p.back.pairs.map(r=>[r.pair,r.lower,r.upper,r.delta,r.ref_lower,r.ref_upper,r.reference,r.difference])]);break;
 case 'clearSignals':if(confirm('Clear all signals while retaining the assignment?')){p.signals='';p.back=null;changed(false);render();}break;
 case 'end':
  if(confirm(dirty?'End the session and discard unsaved changes?':'Stop this local session?')){
   await call('quit');ended=true;dirty=false;sessionStorage.removeItem('tianhao');document.body.innerHTML='<main class="empty"><h1>Session closed</h1><p>Relaunch Tianhao to begin again. This tab can be closed.</p></main>';project=null;pairSnapshot=null;
  }break;
 }
};
document.addEventListener('click',e=>{
 const el=e.target.closest('button[data-action]');if(!el||el.disabled)return;
 const a=el.dataset.action;if(a==='cancel'){stop=true;return;}
 if(a==='close'){close();return;}
 if(a==='runTransfer'){runTransfer();return;}
 if(project)task(()=>act(a,el.dataset.v,el));
});
document.addEventListener('change',e=>{
 const u=e.target;if(running||!project)return;
 if(u.id==='scale'&&!project.items.length){project.scale=u.value;render();}
 if(u.id==='alpha'){alpha=+u.value/100;draw();}
 if(u.id==='provider'){provider=u.value;connect();}
 if(u.id==='focus'){focus=u.value;refreshPrompt().catch(fail);}
});
document.addEventListener('input',e=>{
 if(e.target.id==='pairAllowance'&&pairSnapshot){
  pairSnapshot.points=e.target.value;pairSnapshot.result=null;$('#pairAdvice').replaceChildren();
 }
 if((e.target.id==='k'||e.target.id==='mode')&&project?.plan&&!locked()){
  const k=$('#k').value,m=$('#mode').value,f=e.target.id;
  changed();render();$('#k').value=k;$('#mode').value=m;$('#'+f).focus();
 }
});
document.addEventListener('keydown',e=>{
 if(e.key==='Enter'&&e.target.id==='unit')task(()=>act('code'));
 if(e.key==='Enter'&&e.target.id==='pairAllowance')task(()=>act('comparePairs'));
});
document.addEventListener('dragover',e=>{if(e.dataTransfer.types.includes('Files')){e.preventDefault();if(stage===0&&!dialog.open)$('#drop')?.classList.add('dropActive');}});
document.addEventListener('dragleave',()=>$('#drop')?.classList.remove('dropActive'));
document.addEventListener('drop',e=>{
 e.preventDefault();$('#drop')?.classList.remove('dropActive');
 if(!project||dialog.open||stage!==0||!e.dataTransfer.files.length)return;
 const files=[...e.dataTransfer.files];task(()=>addFiles(files));
});
window.addEventListener('beforeunload',e=>{if(dirty&&!ended){e.preventDefault();e.returnValue='';}});
async function start(){
 try{config=await call('info');project=await fresh();$('#version').textContent='v'+config.version;render();
 setInterval(()=>{if(!ended&&document.visibilityState==='visible')call('alive').catch(()=>{$('#status').textContent='Session unavailable';});},300000);
 }catch{content.innerHTML='<div class="empty"><h2>Open a private session</h2><p>Launch Tianhao on this computer to open the workspace.</p></div>';}
}
start();

