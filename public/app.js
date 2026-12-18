const $=s=>document.querySelector(s), all=s=>[...document.querySelectorAll(s)]
const esc=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const icon=n=>'<svg class="icon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linejoin="round" stroke-linecap="round">'+icons[n]+'</svg>'
all('[data-i]').forEach(i=>i.outerHTML=icon(i.dataset.i))
function wave(){
 const c=$('canvas'),w=c.clientWidth,h=c.clientHeight,k=Math.min(2,devicePixelRatio)
 c.width=w*k;c.height=h*k
 const ctx=c.getContext('2d')
 ctx.scale(k,k)
 for(let row=0;row<86;row++){
  const t=row/85
  for(let x=0;x<w*.61+40;x+=4.6){
   const u=x/(w*.61),a=u*8-3+t*2.75
   const y=h*(.55+.54*(t-.5)+.27*Math.sin(a)+.11*Math.cos(u*14-t*2)+.045*Math.sin(t*6+u*7))
   const f=Math.min(1,Math.max(0,(u-.18)*1.7))
   ctx.fillStyle='hsla('+(186-102*t*t)+',93%,63%,'+f*(.35+.51*Math.sin(Math.PI*t))+')'
   ctx.beginPath();ctx.arc(w*.39+x+Math.sin(t*3+u*8)*35,y,.4+f*(.68+.39*Math.sin(t*10+u*8)),0,Math.PI*2);ctx.fill()
  }
 }
}
new ResizeObserver(wave).observe($('#hero'))
function theme(dark){document.body.classList.toggle('dark',dark);$('#theme').innerHTML=icon(dark?'sun':'moon');localStorage.dark=dark}
theme(localStorage.dark==='true')
$('#theme').onclick=()=>theme(!document.body.classList.contains('dark'))
let jobs=[],saved=JSON.parse(localStorage.relaySaved||'[]'),searches=JSON.parse(localStorage.relayQueries||'[]'),savedOnly=false,limit=15,data
const dialog=$('dialog'),q=$('#query'),p=$('#place')
function modal(content){$('#detail').innerHTML=content;if(!dialog.open)dialog.showModal();dialog.scrollTop=0}
$('#close').onclick=()=>dialog.close()
dialog.onclick=e=>{if(e.target===dialog)dialog.close()}
function age(ts){
 if(!ts)return ''
 let m=Math.floor((Date.now()/1000-ts)/60)
 return m<1?'Just now':m<60?m+'m ago':m<1440?Math.floor(m/60)+'h ago':Math.floor(m/1440)+'d ago'
}
const groups={mode:'Work model',category:'Job category',source:'Source',kind:'Job type',salary:'Salary'}
function filters(selected=[]){
 $('#options').innerHTML=Object.entries(groups).map(([key,name])=>{
 const values=[...new Set(jobs.map(j=>j[key]).filter(Boolean).concat(selected.filter(([k])=>k===key).map(([,v])=>v)))].sort((a,b)=>jobs.filter(j=>j[key]===b).length-jobs.filter(j=>j[key]===a).length)
 if(key==='category')values.sort((a,b)=>Object.keys(fields).indexOf(a)-Object.keys(fields).indexOf(b))
 if(key==='mode')values.sort((a,b)=>a==='Remote'?-1:b==='Remote'?1:0)
 return '<details '+(['category','mode'].includes(key)?'open':'')+'><summary>'+name+icon('chevron-down')+'</summary>'+values.map(v=>'<label><input type="checkbox" name="'+key+'" value="'+esc(v)+'">'+esc(v)+'<small></small></label>').join('')+'</details>'
 }).join('')
 $('#locations').innerHTML=[...new Set(jobs.map(j=>j.location.split(/[,;/]/)[0].trim()))].sort().map(l=>'<option value="'+esc(l)+'"></option>').join('')
}
let tab=''
function state(){return {tab,query:q.value.trim(),place:p.value.trim(),checks:all('aside input:checked').map(c=>[c.name,c.value])}}
function restore(s={}){
 q.value=s.query||'';p.value=s.place||''
 all('aside input').forEach(c=>c.checked=s.checks?.some(([k,v])=>k===c.name&&v===c.value)||false)
 render()
}
function page(s,params={}){
 savedOnly=s
 tab=params.tab||''
 restore(params)
}
const scopes={africa:'Roles listing an African location, EMEA, or worldwide hiring. Check the listed country and work authorization requirements before applying.',sponsorship:'These employers explicitly mention visa sponsorship. Eligibility depends on the role, location and candidate. Open a job to read the employer’s wording.'}
all('[data-tab]').forEach(b=>b.onclick=()=>page(false,{...state(),tab:b.dataset.tab}))
$('#reset').onclick=()=>restore()
$('#options').onchange=()=>render()
$('#order').onchange=()=>render()
$('#more').onclick=()=>{limit+=15;render(false)}
$('#mobile').onclick=()=>$('aside').classList.toggle('show')
for(let mode of ['grid','list'])$('#'+mode).onclick=()=>{
 $('#cards').classList.toggle('grid',mode==='grid')
 all('#view button').forEach(b=>b.classList.toggle('active',b.id===mode))
}
$('#searchForm').onsubmit=e=>{e.preventDefault();render();$('.tools').scrollIntoView({behavior:'smooth',block:'start'})}
q.oninput=p.oninput=()=>render()
function identity(j,book){
 const label=saved.includes(j.url)?'Remove from saved':'Save job'
 return '<div class="identity"><div class="logo">'+(j.logo?'<img alt="" src="logos/'+j.logo+'.png">':esc(j.company.slice(0,2).toUpperCase()))+'</div><div><h3>'+(book?'<button>'+esc(j.title)+'</button>':esc(j.title))+'</h3><div class="meta"><b>'+esc(j.company)+'</b><em></em>'+icon('map-pin')+esc(j.location)+'</div></div>'+(book?'<button class="book '+(saved.includes(j.url)?'on':'')+'" aria-label="'+label+'" title="'+label+'">'+icon('bookmark')+'</button>':'')+'</div><div class="tags">'+[['cat',j.category],['',j.kind],['mode',j.mode],['pay',j.pay],['pay',j.sponsor?'Visa sponsorship':'']].map(([c,v])=>v?'<span class="'+c+'">'+esc(v)+'</span>':'').join('')+'<time>'+age(j.posted)+'</time></div>'
}
function show(j){
 modal(identity(j,false)+(j.sponsor?'<blockquote><strong>Visa sponsorship</strong>'+esc(j.sponsor)+'</blockquote>':'')+'<p>Via '+esc(j.source)+' · '+(j.posted?new Date(j.posted*1000).toLocaleDateString():'Date unavailable')+'</p><a class="primary" target="_blank" rel="noopener" href="'+esc(j.url)+'">View job & apply '+icon('arrow-up-right')+'</a><p>'+esc(j.description||'See the original listing for responsibilities, requirements and application details.')+(j.description.length>=4490?'…':'')+'</p>')
}
function render(reset=true){
 if(reset)limit=15
 let s=state(),checks={}
 for(let [k,v] of s.checks)(checks[k]??=[]).push(v)
 const match=(j,except)=>Object.entries(checks).every(([k,vals])=>k===except||vals.includes(j[k]))
 const scope=tab==='africa'?j=>j.region:tab==='sponsorship'?j=>j.sponsor:()=>true
 all('[data-tab]').forEach(b=>b.classList.toggle('selected',!savedOnly&&tab===b.dataset.tab))
 $('#scope').textContent=scopes[tab]||''
 const params=new URLSearchParams()
 if(tab)params.set(tab,'')
 if(savedOnly)params.set('saved','')
 if(s.query)params.set('q',s.query)
 if(s.place)params.set('place',s.place)
 for(const [k,v] of s.checks)params.append(k,v)
 history.replaceState(null,'',location.pathname+(params.size?'?'+params:''))
 highlightNav()
 const searchMatch=matchesSearch(s.query)
 const base=jobs.filter(j=>scope(j)&&(!savedOnly||saved.includes(j.url))&&(j.location+' '+j.mode).toLowerCase().includes(s.place.toLowerCase())&&searchMatch(j))
 all('aside input').forEach(c=>c.nextElementSibling.textContent=base.filter(j=>j[c.name]===c.value&&match(j,c.name)).length)
 let results=base.filter(j=>match(j))
 const score=j=>j.posted+86400*((j.pay?2:0)+(j.logo?1:0)+(j.mode?1:0)+(j.kind?1:0))
 const order=$('#order').value
 if(order==='Recommended'){
  results.sort((a,b)=>score(b)-score(a))
  const freq={}
  for(let j of results)j.rank=score(j)-86400*5*((freq[j.company]=(freq[j.company]||0)+1)-1)
  results.sort((a,b)=>b.rank-a.rank)
  // Show different kinds of work before repeating a category.
  const seen=new Set(),first=[],rest=[]
  for(const j of results){
   if(seen.has(j.category))rest.push(j)
   else{first.push(j);seen.add(j.category)}
  }
  results=first.concat(rest)
 }else results.sort((a,b)=>order==='Newest'?b.posted-a.posted:a.company.localeCompare(b.company))
 $('#heading').textContent=savedOnly?'Saved jobs':s.query||s.place||s.checks.length?'Results':'All jobs'
 $('#count').textContent=results.length
 $('#more').hidden=results.length<=limit
 $('#cards').innerHTML=results.slice(0,limit).map(j=>'<article>'+identity(j,true)+'</article>').join('')||'<p>'+(savedOnly&&!saved.length?'Bookmark a job to see it here.':'No matching jobs. Try another keyword or clear your filters.')+'</p>'
 all('article').forEach((el,i)=>el.onclick=e=>{
  let j=results[i]
  if(!e.target.closest('.book'))return show(j)
  saved=saved.includes(j.url)?saved.filter(u=>u!==j.url):[...saved,j.url]
  localStorage.relaySaved=JSON.stringify(saved);render(false)
 })
 $('#searches').innerHTML=savedOnly&&searches.length?'<strong>Saved searches</strong>'+searchRows():''
 bindSearches($('#searches'))
}
function nameOf(s){return [s.tab,s.query,s.place,...s.checks.map(c=>c[1])].filter(Boolean).join(' · ')||'All jobs'}
function searchRows(){return searches.map((s,i)=>'<div class="row"><button class="link" data-run="'+i+'">'+esc(nameOf(s))+'</button><button aria-label="Delete search" data-delete="'+i+'">'+icon('trash')+'</button></div>').join('')}
function bindSearches(box){
 box.querySelectorAll('[data-run]').forEach(b=>b.onclick=()=>{dialog.close();page(false,searches[b.dataset.run])})
 box.querySelectorAll('[data-delete]').forEach(b=>b.onclick=()=>{searches.splice(+b.dataset.delete,1);localStorage.relayQueries=JSON.stringify(searches);dialog.close();render()})
}
$('#saveQuery').onclick=()=>{
 let s=state()
 if(!searches.some(a=>JSON.stringify(a)===JSON.stringify(s)))searches.unshift(s)
 localStorage.relayQueries=JSON.stringify(searches)
 modal('<h2>Search saved</h2><p>Run your searches again from Saved jobs on this browser.</p>'+searchRows())
 bindSearches(dialog);render(false)
}
$('#sources').onclick=()=>{
 modal('<h2>Job sources</h2><p>Feeds refresh hourly while the server runs. Select a source to browse its jobs.</p>'+Object.entries(data.sources).map(([name,s])=>'<button class="row source" style="width:100%" data-source="'+esc(name)+'">'+esc(name)+'<small>'+(s.ok?'':s.last?'Cached · '+age(s.last)+' · ':'Unavailable · ')+s.count+' jobs</small>'+icon('arrow-up-right')+'</button>').join(''))
 all('[data-source]').forEach(b=>b.onclick=()=>{dialog.close();page(false,{checks:[['source',b.dataset.source]]});$('details:nth-child(3)').open=true})
}
watchFeed(next=>{
 const initial=!data
 const chosen=state()
 const expanded=all('aside details').map(d=>d.open)
 data=next
 jobs=data.jobs
 for(let j of jobs){
  j.index=[j.title,j.category,j.category==='Workflow Automation'?'business process automation':'',j.company,j.source,j.mode,j.description].join(' ').toLowerCase()
  j.salary=j.pay?'Salary listed':''
 }
 filters(chosen.checks)
 if(!initial){
  all('aside details').forEach((d,i)=>d.open=expanded[i])
  all('aside input').forEach(c=>c.checked=chosen.checks.some(([k,v])=>k===c.name&&v===c.value))
  render(false)
  const link=$('#detail a.primary')
  if(dialog.open&&link&&!jobs.some(j=>j.url===link.getAttribute('href')))modal('<h2>Listing unavailable</h2><p>This job has left the current feed.</p>')
  else if(dialog.open&&$('#detail .source'))$('#sources').click()
 }else{
 const u=new URLSearchParams(location.search)
 page(u.has('saved'),{tab:u.has('africa')?'africa':u.has('sponsorship')?'sponsorship':'',query:u.get('q'),place:u.get('place'),checks:[...u].filter(([k])=>Object.hasOwn(groups,k))})
 if(u.has('sources'))$('#sources').click()
 if(u.has('job')){
  const j=jobs.find(j=>j.url===u.get('job'))
  if(j)show(j)
  else modal('<h2>Listing unavailable</h2><p>This job has left the current feed.</p>')
 }
 }
},
 err=>{$('#cards').textContent='Job feed unavailable. Retrying automatically.';console.error(err)})
