const dialog=document.querySelector("dialog")
const $=s=>document.querySelector(s), all=s=>[...document.querySelectorAll(s)]
const esc=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const icon=n=>'<svg class="icon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linejoin="round" stroke-linecap="round">'+icons[n]+'</svg>'
all('[data-i]').forEach(i=>i.outerHTML=icon(i.dataset.i))
function theme(dark){document.body.classList.toggle('dark',dark);$('#theme').innerHTML=icon(dark?'sun':'moon');localStorage.dark=dark}
theme(localStorage.dark==='true')
$('#theme').onclick=()=>theme(!document.body.classList.contains('dark'))
function modal(content){$('#detail').innerHTML=content;dialog.showModal();dialog.scrollTop=0}
$('#close').onclick=()=>dialog.close()
dialog.onclick=e=>{if(e.target===dialog)dialog.close()}
function age(ts){
 if(!ts)return ''
 let m=Math.floor((Date.now()/1000-ts)/60)
 return m<1?'Just now':m<60?m+'m ago':m<1440?Math.floor(m/60)+'h ago':Math.floor(m/1440)+'d ago'
}
const guides=[
 ['assistant','Build a virtual assistant work sample','Use a fictional client and a sample inbox. Sort requests into urgent replies, follow-ups, and tasks that need approval.\n\nDraft two replies in the client’s voice. Include a short handoff showing deadlines, owners and open questions. Keep real client data out of your sample.'],
 ['planning','Show how you manage an executive’s calendar','Build a sample week across two time zones. Include focus time, travel buffers and a meeting that needs to move.\n\nWrite a short note explaining the trade-off and draft the rescheduling email. Show how you would protect confidential details on a shared calendar.'],
 ['content','Present a social media campaign','Choose one audience and one goal, such as newsletter signups. Draft three posts, a publishing schedule and a response to a common customer question.\n\nShow which metric you would use to evaluate each post. If you include a past campaign, name the reporting period and separate paid results from organic reach.'],

 ['desk','How to show the value of a workflow','Start with a task your team repeated every week. Describe what triggered it, which systems were involved, and who needed the result.\n\nShow one working example with synthetic data. Include the error path. What happens when a record is missing or a retry would create a duplicate?\n\nFinish with a before-and-after measure, such as minutes per invoice. Say how you measured it and how many invoices you sampled.'],
 ['code','Build an AI portfolio reviewers can test','Pick a narrow task like routing support requests. Publish a small, anonymized test set and a simple baseline.\n\nMake it easy to rerun your evaluation. Pin the model version and dependencies, list the commands, and report the cost per request alongside accuracy.\n\nInclude two failed cases. Explain which errors need human review and how the product handles uncertainty.'],
 ['offer','What to ask about visa sponsorship','Start with the employer’s wording. A general sponsorship policy can still depend on the country, role, salary and visa type.\n\nAsk the recruiter whether the specific opening supports applicants currently living in your country. Confirm which office will employ you and whether you need work authorization before the start date.\n\nBefore making relocation plans, request the timeline and covered costs in writing. Check the destination country’s official immigration guidance.']
]
if(!$('#guides').children.length)$('#guides').innerHTML=guides.map(([photo,title])=>'<button><img loading="lazy" alt="" src="'+photo+'.jpg"><strong>'+title+icon('arrow-up-right')+'</strong></button>').join('')
all('#guides button').forEach((b,i)=>b.onclick=()=>modal('<h2>'+guides[i][1]+'</h2><p>'+guides[i][2]+'</p>'))
function display(jobs){
 $('#total').textContent=jobs.length.toLocaleString()
 $('.brands div').innerHTML=['OpenAI','Pavago','n8n','Jobgether','Perplexity'].filter(name=>jobs.some(j=>j.source===name)).map(name=>{
  const key=name.toLowerCase()
  return '<a class="'+key+'" href="jobs.html?source='+name+'">'+(['openai','n8n','perplexity'].includes(key)?'<img src="logos/'+key+'.svg" alt="">':'')+(name==='Perplexity'?'perplexity':name)+'</a>'
 }).join('')
 $('.tiles').innerHTML=Object.entries(fields).map(([k,i])=>'<a href="jobs.html?category='+encodeURIComponent(k)+'"><i>'+icon(i)+'</i><b>'+k+'</b><span>'+jobs.filter(j=>j.category===k).length+' open jobs</span></a>').join('')
 const selections=[],seen=new Set()
 const newest=[...jobs].sort((a,b)=>b.posted-a.posted)
 for(const role of Object.keys(fields)){
  const matches=newest.filter(x=>x.category===role)
  const pick=matches.find(x=>!seen.has(x.company))||matches[0]
  if(pick){selections.push(pick);seen.add(pick.company)}
  if(selections.length===6)break
 }
 const saved=JSON.parse(localStorage.relaySaved||'[]')
 $('#featured').innerHTML=selections.map(j=>'<article><div class="logo">'+(j.logo?'<img src="logos/'+esc(j.logo)+'.png" alt="">':esc(j.company.slice(0,2)))+'</div><b>'+esc(j.company)+'</b><h3><a href="jobs.html?job='+encodeURIComponent(j.url)+'">'+esc(j.title)+'</a></h3><div class="meta">'+icon('map-pin')+esc(j.location)+'</div><div class="tags"><span class="cat">'+esc(j.category)+'</span>'+(j.sponsor?'<span class="pay">Visa sponsorship</span>':'')+'<time>'+age(j.posted)+'</time></div><button aria-label="Save job" aria-pressed="'+saved.includes(j.url)+'" class="book '+(saved.includes(j.url)?'on':'')+'">'+icon('bookmark')+'</button></article>').join('')
 all('article').forEach((a,i)=>a.onclick=e=>{
  const b=e.target.closest('button')
  if(!b){if(!e.target.closest('a'))a.querySelector('a').click();return}
  const url=selections[i].url,stored=new Set(JSON.parse(localStorage.relaySaved||'[]'))
  if(stored.has(url))stored.delete(url);else stored.add(url)
  localStorage.relaySaved=JSON.stringify([...stored])
  b.classList.toggle('on',stored.has(url));b.setAttribute('aria-pressed',stored.has(url))
 })
}
watchFeed(data=>{
 $('.brands').hidden=$('.total').hidden=false
 display(data.jobs)
 if(!data.jobs.length)$('#featured').innerHTML='<p>No current jobs. Checking automatically for new openings.</p>'
},err=>{
 console.error(err)
 $('.tiles').innerHTML='<a href="jobs.html">Browse all jobs</a>'
 $('.brands').hidden=$('.total').hidden=true
 $('#featured').innerHTML='<p>Job feed unavailable. Retrying automatically.</p>'
})
