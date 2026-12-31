/* Local, deterministic matching. No candidate data persistence, server API calls,
   automatic contact or recruitment decisions. Email drafts require explicit opt-in. */
(function(root){
'use strict'
const ROLES=Object.freeze(['AI Engineering','Workflow Automation','Customer Success Engineer','Virtual Assistant','Executive Assistant','Social Media Manager','Machine Learning','AI Research','AI Product & Operations','AI Annotation','AI Training & Evaluation','AI Voice Training','Data Entry'])
const REGIONS=Object.freeze(['Africa','Europe','Asia','Latin America','North America','Oceania'])
const MODES=Object.freeze(['Remote','Hybrid','On-site','Any'])
const REVIEW_ADDRESS='sulisumenpeter.tech@gmail.com'
const control=/[\u0000-\u001f\u007f]/
const human=(value,label,max,optional=false)=>{
 if(typeof value!=='string')throw Error(label+' is invalid.')
 const v=value.trim()
 if(!v&&!optional)throw Error(label+' is required.')
 if(v.length>max)throw Error(label+' is too long.')
 if(control.test(v))throw Error(label+' must be plain, single-line text.')
 return v
}
const choose=(value,allowed,label)=>{
 if(!allowed.includes(value))throw Error('Choose '+label+'.')
 return value
}
function normalizedSkills(value){
 if(typeof value!=='string'||value.length>400||control.test(value))throw Error('Enter valid skills.')
 const result=[]
 for(const part of value.split(',')){
  const v=part.normalize('NFKC').trim().replace(/\s+/g,' ')
  if(!v)continue
  if(v.length>45||!/[\p{L}\p{N}]/u.test(v)||/[<>]/.test(v))throw Error('Keep each skill short and use plain text.')
  const key=v.toLowerCase()
  if(!result.some(s=>s.toLowerCase()===key))result.push(v)
 }
 if(!result.length||result.length>12)throw Error('Enter one to twelve different skills, separated by commas.')
 return result
}
const unsafeHost=(hostname)=>!hostname.includes('.')||hostname==='localhost'||/^(?:[0-9.]+|\[.*\])$/.test(hostname)||/\.(?:localhost|local|internal|invalid|test)$/.test(hostname)
function webAddress(raw,label,max=300,optional=false){
 const v=human(raw,label,max,optional)
 if(!v)return ''
 let u
 try{u=new URL(v)}catch{throw Error(label+' must be a complete HTTPS URL.')}
 if(u.protocol!=='https:'||u.username||u.password||unsafeHost(u.hostname)||u.port||u.search||u.hash)throw Error(label+' must be a public HTTPS link without credentials, query parameters or fragments.')
 return u.href
}
function businessEmail(raw,site){
 const value=human(raw,'Business email',180)
 const pattern=/^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$/
 if(!pattern.test(value))throw Error('Enter a valid business email.')
 const domain=value.split('@').at(-1).toLowerCase()
 const siteDomain=new URL(site).hostname.toLowerCase().replace(/^www\./,'')
 if(domain!==siteDomain&&!domain.endsWith('.'+siteDomain))throw Error('Use an email address on your company website domain for a review request.')
 return value
}
function candidate(data){
 return Object.freeze({
  role:choose(data.role,ROLES,'your target role'),skills:Object.freeze(normalizedSkills(data.skills)),
  region:choose(data.region,REGIONS,'the region you work from'),mode:choose(data.mode,MODES,'a work arrangement'),
  proof:webAddress(data.proof||'','Public portfolio',300,true),
  summary:human((data.summary||'').replace(/\r?\n/g,' '),'Delivery summary',360,true)
 })
}
function recruiter(data){
 const website=webAddress(data.website,'Company website',200)
 return Object.freeze({
  company:human(data.company,'Company name',100),website,email:businessEmail(data.email,website),
  title:human(data.title,'Vacancy title',100),role:choose(data.role,ROLES,'a role category'),
  skills:Object.freeze(normalizedSkills(data.skills)),region:choose(data.region,['Worldwide',...REGIONS],'an advertised hiring region'),
  mode:choose(data.mode,MODES,'a work arrangement')
 })
}
function candidateCard(c){
 return ['Target role: '+c.role,'Skills: '+c.skills.join(', '),'Work-from region: '+c.region,'Work arrangement: '+c.mode,c.proof&&'Public work sample: '+c.proof,c.summary&&'Delivery summary: '+c.summary].filter(Boolean).join('\n')
}
function recruiterCard(r){
 return ['Company: '+r.company,'Official website: '+r.website,'Business contact: '+r.email,'Vacancy: '+r.title,'Role category: '+r.role,'Required skills: '+r.skills.join(', '),'Advertised hiring region: '+r.region,'Work arrangement: '+r.mode].join('\n')
}
function draft(type,value,consent){
 if(consent!==true)throw Error('Explicit permission is required before opening a review email.')
 const isCandidate=type==='candidate'
 if(!isCandidate&&type!=='recruiter')throw Error('Unknown review type.')
 const subject=isCandidate?'RolesAhead talent card review request':'RolesAhead hiring brief review request'
 const body=isCandidate?['Hello RolesAhead team,','I would like human review of my skills card and a relevant introduction if appropriate. Please contact me before sharing my information with another party.',candidateCard(value),'I consent to the review described here. I understand no introduction or job is guaranteed.']:['Hello RolesAhead team,','I would like a human review of this genuine vacancy and an introduction to a consenting candidate if appropriate.',recruiterCard(value),'Please verify our company and opening before proceeding. I understand this is a review request, not a published vacancy.']
 return 'mailto:'+REVIEW_ADDRESS+'?subject='+encodeURIComponent(subject)+'&body='+encodeURIComponent(body.join('\n\n'))
}
function compare(c,r){
 const candidateSkills=new Set(c.skills.map(s=>s.toLowerCase()))
 const overlap=r.skills.filter(s=>candidateSkills.has(s.toLowerCase()))
 const missing=r.skills.filter(s=>!candidateSkills.has(s.toLowerCase()))
 const roleMatches=c.role===r.role
 const regionMatches=r.region==='Worldwide'||r.region===c.region
 const modeMatches=c.mode==='Any'||r.mode==='Any'||c.mode===r.mode
 return Object.freeze({roleMatches,regionMatches,modeMatches,overlap:Object.freeze(overlap),missing:Object.freeze(missing),
  coverage:Math.round(overlap.length/r.skills.length*100),potential:roleMatches&&regionMatches&&modeMatches&&overlap.length>0})
}
const sampleCandidate=()=>candidate({role:'Workflow Automation',skills:'n8n, APIs, PostgreSQL',region:'Africa',mode:'Remote',proof:'',summary:'Fictional candidate who builds workflows.'})
const sampleRecruiter=()=>recruiter({company:'Fictional company',website:'https://example.com',email:'hiring@example.com',title:'Workflow Automation Specialist',role:'Workflow Automation',skills:'n8n, APIs, Python',region:'Worldwide',mode:'Remote'})
const api={ROLES,REGIONS,MODES,normalizedSkills,webAddress,businessEmail,candidate,recruiter,candidateCard,recruiterCard,draft,compare,sampleCandidate,sampleRecruiter}
if(typeof module!=='undefined'&&module.exports)module.exports=api
if(!root||!root.document)return
const d=root.document,$=(id)=>d.getElementById(id)
let c=null,r=null
const fillOptions=(id,values)=>{for(const value of values){const o=d.createElement('option');o.textContent=value;o.value=value;$(id).append(o)}}
fillOptions('c-role',ROLES);fillOptions('r-role',ROLES)
fillOptions('c-region',REGIONS);fillOptions('r-region',['Worldwide',...REGIONS])
function formData(form){return Object.fromEntries(new FormData(form))}
function resetComparison(){
 $('compare-card').disabled=!c||!r
 $('comparison').hidden=true
 $('comparison').replaceChildren()
}
function invalidate(type){
 if(type==='candidate')c=null;else r=null
 $(type+'-preview').hidden=true
 $(type+'-consent').checked=false
 $(type+'-email').disabled=true
 $(type+'-card').textContent=''
 resetComparison()
}
function build(type){
 const isCandidate=type==='candidate',err=$(type+'-error')
 invalidate(type)
 try{
  const value=(isCandidate?candidate:recruiter)(formData($(type+'-form')))
  if(isCandidate)c=value;else r=value
  $(type+'-card').textContent=(isCandidate?candidateCard:recruiterCard)(value)
  $(type+'-preview').hidden=false
  err.hidden=true
  resetComparison()
 }catch(e){err.textContent=e.message;err.hidden=false}
}
for(const type of ['candidate','recruiter']){
 $(type+'-form').addEventListener('submit',e=>{e.preventDefault();build(type)})
 $(type+'-form').addEventListener('input',()=>invalidate(type))
 $(type+'-build').addEventListener('click',()=>build(type))
 $(type+'-consent').addEventListener('change',()=>{$(type+'-email').disabled=!$(type+'-consent').checked||!(type==='candidate'?c:r)})
 $(type+'-email').addEventListener('click',()=>{
  const value=type==='candidate'?c:r
  if(value&&$(type+'-consent').checked)root.location.href=draft(type,value,true)
 })
}
$('copy-card').addEventListener('click',async()=>{
 if(!c)return
 try{await root.navigator.clipboard.writeText(candidateCard(c));$('copy-card').textContent='Copied';root.setTimeout(()=>{$('copy-card').textContent='Copy skills card'},1800)}
 catch{const range=d.createRange();range.selectNodeContents($('candidate-card'));const sel=root.getSelection();sel.removeAllRanges();sel.addRange(range);$('copy-card').textContent='Select and copy manually'}
})
$('clear-card').addEventListener('click',()=>{$('candidate-form').reset();invalidate('candidate')})
$('clear-brief').addEventListener('click',()=>{$('recruiter-form').reset();invalidate('recruiter')})
function showComparison(c1,r1,synthetic){
 const result=compare(c1,r1),out=$('comparison');out.replaceChildren()
 const add=(value,cls='')=>{const p=d.createElement('p');p.textContent=value;if(cls)p.className=cls;out.append(p)}
 add(synthetic?'Fictional example — not a real candidate or vacancy':'Private local comparison','result-label')
 add('Role category: '+(result.roleMatches?'Exact category match':'Different categories; review relevance manually'))
 add('Regional scope: '+(result.regionMatches?'Broad preference overlaps; verify country eligibility':'No explicit regional overlap'))
 add('Work arrangement: '+(result.modeMatches?'Compatible preference':'Different preference'))
 add('Listed required skills overlap: '+result.coverage+'% ('+result.overlap.length+' of '+r1.skills.length+')')
 add('Matching listed skills: '+(result.overlap.join(', ')||'None'))
 add('Skills not listed by the candidate: '+(result.missing.join(', ')||'None'))
 add(result.potential?'Potential review opportunity. This is not a verified qualification or hiring recommendation.':'Needs clarification before a possible introduction.')
 out.hidden=false
}
$('compare-card').addEventListener('click',()=>{if(c&&r)showComparison(c,r,false)})
$('compare-sample').addEventListener('click',()=>showComparison(sampleCandidate(),sampleRecruiter(),true))
const theme=$('talent-theme')
function applyTheme(dark){d.body.classList.toggle('dark',dark);theme.textContent=dark?'Light mode':'Dark mode'}
let dark=false
try{dark=root.localStorage.dark==='true'}catch{}
applyTheme(dark)
theme.onclick=()=>{dark=!dark;applyTheme(dark);try{root.localStorage.dark=dark}catch{}}
})(typeof window==='undefined'?null:window)
