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
const dialog=$('dialog'),q=$('#query'),p=$('#place'),market=$('#market')
function modal(content){$('#detail').innerHTML=content;if(!dialog.open)dialog.showModal();dialog.scrollTop=0}
$('#close').onclick=()=>dialog.close()
dialog.onclick=e=>{if(e.target===dialog)dialog.close()}
function age(ts){
 if(!ts)return ''
 let m=Math.floor((Date.now()/1000-ts)/60)
 return m<1?'Just now':m<60?m+'m ago':m<1440?Math.floor(m/60)+'h ago':Math.floor(m/1440)+'d ago'
}
const groups={mode:'Work model',category:'Job category',source:'Source',kind:'Job type',salary:'Salary',trustTier:'Source evidence',risk:'Caution flags'}
function filters(selected=[]){
 $('#options').innerHTML=Object.entries(groups).map(([key,name])=>{
 const counts=new Map()
 if(key==='category')for(const category of Object.keys(fields))counts.set(category,0)
 for(const j of jobs)if(j[key])counts.set(j[key],(counts.get(j[key])||0)+1)
 for(const [k,v] of selected)if(k===key&&!counts.has(v))counts.set(v,0)
 const values=[...counts.keys()].sort((a,b)=>counts.get(b)-counts.get(a))
 if(key==='category')values.sort((a,b)=>Object.keys(fields).indexOf(a)-Object.keys(fields).indexOf(b))
 if(key==='mode')values.sort((a,b)=>a==='Remote'?-1:b==='Remote'?1:0)
 return '<details '+(['category','mode'].includes(key)?'open':'')+'><summary>'+name+icon('chevron-down')+'</summary>'+values.map(v=>'<label><input type="checkbox" name="'+key+'" value="'+esc(v)+'">'+esc(v)+'<small></small></label>').join('')+'</details>'
 }).join('')
 $('#locations').innerHTML=[...new Set(countries.concat(jobs.map(j=>j.location.split(/[,;/]/)[0].trim())))].sort().map(l=>'<option value="'+esc(l)+'"></option>').join('')
}
const countries="Algeria|Angola|Benin|Botswana|Burkina Faso|Burundi|Cabo Verde|Cameroon|Central African Republic|Chad|Comoros|Republic of the Congo|Democratic Republic of the Congo|Côte d’Ivoire|Djibouti|Egypt|Equatorial Guinea|Eritrea|Eswatini|Ethiopia|Gabon|Gambia|Ghana|Guinea|Guinea-Bissau|Kenya|Lesotho|Liberia|Libya|Madagascar|Malawi|Mali|Mauritania|Mauritius|Morocco|Mozambique|Namibia|Niger|Nigeria|Rwanda|São Tomé and Príncipe|Senegal|Seychelles|Sierra Leone|Somalia|South Africa|South Sudan|Sudan|Tanzania|Togo|Tunisia|Uganda|Western Sahara|Zambia|Zimbabwe".split('|')
const normalizePlace=value=>value.normalize('NFD').toLowerCase().replace(/[^a-z]/g,'')
const africaNames=new Set([...countries,'Africa','Cape Verde','Ivory Coast','Swaziland','The Gambia','Congo','DRC','DR Congo','Congo Kinshasa','Congo Brazzaville','Republic of Congo','Democratic Republic of Congo','Sao Tome & Principe'].map(normalizePlace))
function matchesPlace(j,place){
 if(!place)return true
 if(j.countries?.some(c=>normalizePlace(c)===normalizePlace(place)))return true
 if(j.reachEvidence&&africaNames.has(normalizePlace(place)))return true
 const location=(j.location+' '+j.mode).toLowerCase()
 if(place.toLowerCase()==='niger')return /\bniger\b/.test(location)
 return location.includes(place.toLowerCase())
}
let tab=''
function state(){return {tab,market:market.value,regional:tab==='africa'&&$('#regional').checked,query:q.value.trim(),place:p.value.trim(),checks:all('aside input:checked').map(c=>[c.name,c.value])}}
function restore(s={}){
 $('#regional').checked=!!s.regional
 market.value=[...market.options].some(o=>o.value===s.market)?s.market:''
 q.value=s.query||'';p.value=s.place||''
 all('aside input').forEach(c=>c.checked=s.checks?.some(([k,v])=>k===c.name&&v===c.value)||false)
 render()
}
function page(s,params={}){
 savedOnly=s
 tab=params.tab||''
 restore(params)
}
const scopes={africa:'Remote jobs advertised as worldwide or open across Africa. Check the original posting for hiring and work authorisation requirements in your country.',sponsorship:'These employers explicitly mention visa sponsorship. Eligibility depends on the role, location and candidate. Open a job to read the employer’s wording.'}
all('[data-tab]').forEach(b=>b.onclick=()=>page(false,{...state(),tab:b.dataset.tab}))
$('#reset').onclick=()=>restore()
$('#options').onchange=()=>render()
$('#regional').onchange=()=>render()
market.onchange=()=>render()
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
 return '<div class="identity"><div class="logo">'+(j.logo?'<img alt="" src="logos/'+j.logo+'.png">':esc(j.company.slice(0,2).toUpperCase()))+'</div><div><h3>'+(book?'<button>'+esc(j.title)+'</button>':esc(j.title))+'</h3><div class="meta"><b>'+esc(j.company)+'</b><em></em>'+icon('map-pin')+esc(j.location)+'</div></div>'+(book?'<button class="book '+(saved.includes(j.url)?'on':'')+'" aria-label="'+label+'" title="'+label+'">'+icon('bookmark')+'</button>':'')+'</div><div class="tags">'+[['cat',j.category],['',j.kind],['mode',j.mode],['trust',j.trustTier|| (j.directEmployer?'Employer source':'')],['caution',j.riskFlags?.length?'Review caution flags':''],['',j.category==='Customer Success Engineer'&&j.markets?.length?j.markets.join(' / '):''],['pay',j.pay],['pay',j.sponsor?'Visa sponsorship':'']].map(([c,v])=>v?'<span class="'+c+'">'+esc(v)+'</span>':'').join('')+'<time>'+age(j.posted)+'</time></div>'
}
// Load searchable descriptions once per snapshot, off the card-rendering path.
let detailRequest
function loadDescriptions(){
 if(!data||data.detailsReady||detailRequest)return
 const batch=data
 detailRequest=fetch('/api/jobs?view=board',{signal:AbortSignal.timeout(180000)})
  .then(response=>{
   if(!response.ok)throw Error('Details HTTP '+response.status)
   return response.json()
  }).then(full=>{
   if(batch!==data)return
   const descriptions=new Map(full.jobs.map(j=>[j.url,j.description]))
   for(const j of jobs){
    j.description=descriptions.get(j.url)||''
    j.index+=' '+j.description.toLowerCase()
   }
   data.detailsReady=true
   if(q.value.trim())render(false)
  }).catch(()=>{if(batch===data)detailRequest=null})
  .finally(()=>{
   if(batch!==data)return
   $('#cards').removeAttribute('aria-busy')
   const active=$('#detail a.primary')?.getAttribute('href')
   const description=$('#job-description')
   if(dialog.open&&description)description.textContent=jobText(jobs.find(j=>j.url===active))
   if(!data.detailsReady&&q.value.trim()&&$('#cards p'))$('#cards p').textContent='No title matches. Full descriptions are temporarily unavailable.'
  })
}
function jobText(j){
 return j?.description?j.description+(j.description.length>=4490?'…':''):'See the original listing for responsibilities, requirements and application details.'
}
q.addEventListener('focus',loadDescriptions)
function sourceEvidence(j){
 const check=j.sourceCheckedAt?new Date(j.sourceCheckedAt*1000).toLocaleString():'Not available'
 const flags=Array.isArray(j.riskFlags)?j.riskFlags:[]
 const link=j.jobId&&/^[a-f0-9]{24}$/.test(j.jobId)?'<a class="link" href="/job/'+j.jobId+'">Shareable job details</a>':''
 return '<blockquote class="sourceEvidence"><strong>'+esc(j.trustTier||'Source information')+'</strong><p>'+esc(j.sourceStatus||'Check original')+' · Last successful source check: '+esc(check)+'</p><p>Evidence is from the source feed, not a guarantee that an employer will hire or that a vacancy remains open.</p>'+(flags.length?'<p class="caution">Possible concerns: '+esc(flags.join('; '))+'. Verify independently before sharing information.</p>':'')+'<p>Never pay to apply or share passwords, OTPs or financial credentials.</p>'+link+'<a class="link" href="mailto:sulisumenpeter.tech@gmail.com?subject='+encodeURIComponent('RolesAhead job listing concern')+'&amp;body='+encodeURIComponent('Job: '+j.title+'\nSource: '+j.url+'\nConcern: ')+'">Report a listing concern</a></blockquote>'
}
function show(j){
 loadDescriptions()
 const countries=j.countries?'<details><summary>Eligible countries ('+j.countries.length+')</summary><p>'+esc(j.countries.join(', '))+'</p></details>':''
 const note=['AI Annotation','AI Training & Evaluation','AI Voice Training','Data Entry'].includes(j.category)?'<blockquote><strong>Remote role</strong>Confirm location and payment terms with the employer. Never pay to apply.</blockquote>':''
 modal(identity(j,false)+countries+(j.reachEvidence?'':note)+(j.reachEvidence?'<blockquote><strong>Location in the listing</strong>“'+esc(j.reachEvidence)+'” · Confirm that the employer can hire where you live.</blockquote>':'')+(j.sponsor?'<blockquote><strong>Visa sponsorship</strong>'+esc(j.sponsor)+'</blockquote>':'')+sourceEvidence(j)+'<p>Via '+esc(j.source)+' · '+(j.posted?new Date(j.posted*1000).toLocaleDateString():'Date unavailable')+'</p><a class="primary" target="_blank" rel="noopener" href="'+esc(j.url)+'">View job & apply '+icon('arrow-up-right')+'</a><p id="job-description" aria-live="polite">'+esc(data.detailsReady?jobText(j):'Loading description…')+'</p>')
}
function socialLinks(s){
 const role=s.query||s.checks.find(([key])=>key==='category')?.[1]||''
 const topic=roleAliases.find(([pattern])=>pattern.test(role))?.[1]||role
 const term=topic||'"AI engineer" OR "workflow automation" OR "virtual assistant" OR "executive assistant" OR "social media manager" OR "customer success engineer"'
 const place=s.place||s.market||(s.tab==='africa'?'Africa':'')
 const linkedin=new URLSearchParams({keywords:term,location:place||'Worldwide',f_TPR:'r2592000',sortBy:'DD'})
 const since=new Date(Date.now()-30*86400000).toISOString().slice(0,10)
 const x=new URLSearchParams({q:['hiring',topic||'('+term+')',place,'since:'+since,'-filter:retweets'].filter(Boolean).join(' '),f:'live'})
 const tag=/customer success engineer/i.test(topic)?'customersuccessengineer':/data entry/i.test(topic)?'dataentryjobs':/annotation/i.test(topic)?'dataannotation':/voice/i.test(topic)?'voiceoverjobs':/virtual assistant/i.test(topic)?'virtualassistantjobs':/executive assistant/i.test(topic)?'executiveassistantjobs':/social media/i.test(topic)?'socialmediajobs':/automation|n8n|zapier/i.test(topic)?'automationjobs':/machine learning/i.test(topic)?'machinelearningjobs':topic?'aijobs':s.tab==='africa'?'jobsinafrica':'remotejobs'
 const links=[['LinkedIn','https://www.linkedin.com/jobs/search/?'+linkedin],['Instagram','https://www.instagram.com/explore/tags/'+tag+'/'],['X','https://x.com/search?'+x]]
 return '<div class="socialSearch"><strong>Search hiring posts</strong>'+links.map(([name,url])=>'<a href="'+esc(url)+'" target="_blank" rel="noopener noreferrer" aria-label="Search '+name+' in a new tab">'+name+icon('arrow-up-right')+'</a>').join('')+'</div>'
}
function render(reset=true){
 if(!data)return
 if(reset)limit=15
 let s=state(),checks={}
 for(let [k,v] of s.checks)(checks[k]??=[]).push(v)
 const active=Object.entries(checks)
 $('#socialLinks').innerHTML=socialLinks(s)
 const scope=tab==='africa'?j=>j.reachEvidence||(s.regional&&j.region):tab==='sponsorship'?j=>j.sponsor:()=>true
 $('#marketNote').textContent=s.market?'Shows advertised locations in '+s.market+' and confirmed worldwide roles. Check country and work authorisation in each posting.':''
 all('[data-tab]').forEach(b=>b.classList.toggle('selected',!savedOnly&&tab===b.dataset.tab))
 $('#africaOptions').hidden=tab!=='africa'
 $('#scope').textContent=scopes[tab]||''
 const params=new URLSearchParams()
 if(tab)params.set(tab,'')
 if(savedOnly)params.set('saved','')
 if(s.regional)params.set('regional','1')
 if(s.market)params.set('market',s.market)
 if(s.query)params.set('q',s.query)
 if(s.place)params.set('place',s.place)
 for(const [k,v] of s.checks)params.append(k,v)
 history.replaceState(null,'',location.pathname+(params.size?'?'+params:''))
 highlightNav()
 const searching=s.query&&!data.detailsReady
 if(searching)loadDescriptions()
 $('#cards').setAttribute('aria-busy',String(!!searching))
 const searchMatch=matchesSearch(s.query)
 const base=jobs.filter(j=>scope(j)&&(!s.market||j.markets?.includes(s.market))&&(!savedOnly||saved.includes(j.url))&&matchesPlace(j,s.place)&&searchMatch(j))
 // A facet's count ignores its own selections but includes all other filters.
 const keys=Object.keys(groups)
 const counts=Object.fromEntries(keys.map(k=>[k,new Map()]))
 let results=[]
 for(const j of base){
  let miss=null
  for(const [k,values] of active){
   if(values.includes(j[k]))continue
   if(miss){miss=false;break}
   miss=k
  }
  if(miss===false)continue
  if(!miss)results.push(j)
  for(const key of miss?[miss]:keys){
   const map=counts[key]
   map.set(j[key],(map.get(j[key])||0)+1)
  }
 }
 all('aside input').forEach(c=>c.nextElementSibling.textContent=counts[c.name].get(c.value)||0)
 const score=j=>j.posted+86400*((j.pay?2:0)+(j.logo?1:0)+(j.mode?1:0)+(j.kind?1:0)+(j.directEmployer?2:0))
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
 $('#heading').textContent=savedOnly?'Saved jobs':s.query||s.place||s.market||s.checks.length?'Results':tab==='africa'&&!s.regional?'Across Africa':'All jobs'
 $('#count').textContent=results.length
 $('#more').hidden=results.length<=limit
 $('#cards').innerHTML=results.slice(0,limit).map(j=>'<article>'+identity(j,true)+'</article>').join('')||'<p>'+(savedOnly&&!saved.length?'Bookmark a job to see it here.':searching?'Searching job descriptions…':'No matching jobs. Try another keyword or clear your filters.')+'</p>'
 all('article').forEach((el,i)=>el.onclick=e=>{
  let j=results[i]
  if(!e.target.closest('.book'))return show(j)
  saved=saved.includes(j.url)?saved.filter(u=>u!==j.url):[...saved,j.url]
  localStorage.relaySaved=JSON.stringify(saved);render(false)
 })
 $('#searches').innerHTML=savedOnly&&searches.length?'<strong>Saved searches</strong>'+searchRows():''
 bindSearches($('#searches'))
}
function nameOf(s){return [s.tab,s.market,s.regional?'Including regional jobs':'',s.query,s.place,...s.checks.map(c=>c[1])].filter(Boolean).join(' · ')||'All jobs'}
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
 if(!data)return
 modal('<h2>Job sources</h2>'+socialLinks(state())+'<p>Feeds refresh hourly while the server runs. Select a source to browse its jobs.</p>'+Object.entries(data.sources).map(([name,s])=>'<button class="row source" style="width:100%" data-source="'+esc(name)+'">'+esc(name)+'<small>'+(s.ok?'':s.last?'Cached · '+age(s.last)+' · ':'Unavailable · ')+s.count+' jobs</small>'+icon('arrow-up-right')+'</button>').join(''))
 all('[data-source]').forEach(b=>b.onclick=()=>{dialog.close();page(false,{checks:[['source',b.dataset.source]]});$('details:nth-child(3)').open=true})
}
watchFeed(next=>{
 const initial=!data
 const chosen=state()
 const expanded=all('aside details').map(d=>d.open)
 next.detailsReady=next.jobs.every(j=>typeof j.description==='string')
 data=next
 detailRequest=null
 jobs=data.jobs
 for(let j of jobs){
  j.index=[j.title,j.category,j.category==='Workflow Automation'?'business process automation':'',j.company,j.source,j.mode,j.description].join(' ').toLowerCase()
  j.salary=j.pay?'Salary listed':''
  j.risk=j.riskFlags?.length?'Caution flagged':''
 }
 filters(chosen.checks)
 if(!initial){
  all('aside details').forEach((d,i)=>d.open=expanded[i])
  all('aside input').forEach(c=>c.checked=chosen.checks.some(([k,v])=>k===c.name&&v===c.value))
  render(false)
  const link=$('#detail a.primary')
  if(dialog.open&&link&&!jobs.some(j=>j.url===link.getAttribute('href')))modal('<h2>Listing unavailable</h2><p>This job has left the current feed.</p>')
  else if(dialog.open&&link&&$('#job-description'))loadDescriptions()
  else if(dialog.open&&$('#detail .source'))$('#sources').click()
 }else{
 const u=new URLSearchParams(location.search)
 page(u.has('saved'),{tab:u.has('africa')?'africa':u.has('sponsorship')?'sponsorship':'',regional:u.has('regional'),market:u.get('market'),query:u.get('q'),place:u.get('place'),checks:[...u].filter(([k])=>Object.hasOwn(groups,k))})
 if(u.has('sources'))$('#sources').click()
 if(u.has('job')){
  const j=jobs.find(j=>j.url===u.get('job'))
  if(j)show(j)
  else modal('<h2>Listing unavailable</h2><p>This job has left the current feed.</p>')
 }
 }
},
 err=>{$('#cards').textContent='Job feed unavailable. Retrying automatically.';console.error(err)})
