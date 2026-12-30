(function(root){
'use strict';
const DAY=86400;
const CATEGORIES=['AI Engineering','Workflow Automation','Customer Success Engineer','Virtual Assistant','Executive Assistant','Social Media Manager','Machine Learning','AI Research','AI Product & Operations','AI Annotation','AI Training & Evaluation','AI Voice Training','Data Entry'];
// Curated, job-related terms only. No protected attributes, CV parsing or demographic scoring.
const SKILLS=[
 ['Python','python'],['JavaScript','javascript|node\\.js|nodejs'],['TypeScript','typescript'],['React','react(?:\\.js|js)?'],['SQL','sql|postgres(?:ql)?|mysql'],['APIs','apis?|restful|rest api|webhooks?|graphql'],['Git','git|github|gitlab'],['Linux','linux|unix'],['Docker','docker|containerization'],['Kubernetes','kubernetes|k8s'],['Cloud infrastructure','aws|azure|google cloud|gcp|cloud infrastructure'],['CI/CD','ci[/-]cd|continuous integration|continuous delivery'],['Testing','unit tests?|software testing|automated testing|pytest|jest'],['Security','cybersecurity|information security|application security|security engineering'],
 ['AI agents','ai agents?|agentic ai|agentic workflows?|llm agents?'],['LLM applications','llms?|large language models?|generative ai|genai'],['RAG','rag|retrieval[- ]augmented generation|vector databases?'],['Prompt engineering','prompt engineering|prompt design|prompt optimization'],['Model evaluation','model evaluation|ai evaluation|llm evaluation|model benchmarking'],['Machine learning','machine learning|scikit[- ]learn'],['Deep learning','deep learning|pytorch|tensorflow'],['Data annotation','data annotation|data label(?:ing|ling)|annotation tasks?'],['Audio transcription','transcription|transcribe|speech[- ]to[- ]text'],['Voice recording','voice recording|audio recording|voice data'],['Data entry','data entry|data input'],['Spreadsheets','excel|google sheets|spreadsheets?'],['Data analysis','data analysis|data analytics|business intelligence'],['Power BI','power bi|powerbi'],['Statistics','statistics|statistical analysis'],['Research','user research|market research|research methods|literature review'],
 ['Workflow automation','workflow automation|business process automation|automated workflows?'],['n8n','n8n'],['Make','make\\.com|integromat'],['Zapier','zapier'],['CRM','crm|customer relationship management|hubspot|salesforce'],['Integrations','systems integration|api integration|technical integration|integrations?'],['Project management','project management|agile|scrum|jira|asana'],['Product management','product management|product strategy|product roadmaps?'],['Technical documentation','technical documentation|technical writing|knowledge base'],['Customer success','customer success|customer onboarding|customer retention'],['Technical support','technical support|troubleshooting|issue resolution'],['Customer communication','customer communication|client communication|stakeholder management'],['Sales operations','sales operations|revenue operations|revops|sales enablement'],['Calendar management','calendar management|scheduling meetings|appointment scheduling'],['Administrative support','administrative support|administration|executive assistance'],['Email management','email management|inbox management|email correspondence'],['Social media','social media management|social media marketing|social media campaigns?'],['Content creation','content creation|content strategy|copywriting'],['SEO','seo|search engine optimization|search engine optimisation'],['Video editing','video editing|video production|premiere pro|davinci resolve'],['Digital marketing','digital marketing|performance marketing|paid advertising|campaign management']
].map(([label,pattern])=>({label,pattern:new RegExp('(?:^|[^a-z0-9])(?:'+pattern+')(?![a-z0-9])','i')}));
const SKILL_LABELS=new Set(SKILLS.map(s=>s.label));
const CODES='AD AE AF AG AI AL AM AO AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO JP KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TG TH TJ TK TL TM TN TO TR TT TV TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW XK'.split(' ');
const AFRICA=new Set('AO BF BI BJ BW CD CF CG CI CM CV DJ DZ EG EH ER ET GA GH GM GN GQ GW KE KM LR LS LY MA MG ML MR MU MW MZ NA NE NG RW SC SD SN SO SS ST SZ TD TG TN TZ UG ZA ZM ZW'.split(' '));
const norm=v=>String(v||'').normalize('NFD').toLowerCase().replace(/[^a-z0-9]/g,'');
const nameDisplay=typeof Intl.DisplayNames==='function'?new Intl.DisplayNames(['en'],{type:'region'}):null;
const FALLBACK={NG:'Nigeria',US:'United States',GB:'United Kingdom',CA:'Canada',KE:'Kenya',ZA:'South Africa',GH:'Ghana',RW:'Rwanda',AE:'United Arab Emirates',SA:'Saudi Arabia',IN:'India',AU:'Australia',DE:'Germany',FR:'France',BR:'Brazil',MX:'Mexico',PH:'Philippines'};
const countryNames=Object.fromEntries(CODES.map(code=>[code,nameDisplay?nameDisplay.of(code):FALLBACK[code]]).filter(([,name])=>name));
const aliases={US:['United States of America','USA','U.S.','U.S.A.','US'],GB:['United Kingdom','UK','U.K.','Great Britain','Britain','England','Scotland','Wales','Northern Ireland'],AE:['UAE'],SA:['KSA'],CI:['Ivory Coast','Cote d Ivoire'],CV:['Cape Verde'],SZ:['Swaziland'],TZ:['Tanzania, United Republic of','United Republic of Tanzania'],KR:['South Korea','Republic of Korea'],KP:['North Korea','Democratic People’s Republic of Korea'],VN:['Viet Nam'],TR:['Türkiye','Turkey'],CZ:['Czech Republic'],LA:['Lao People\'s Democratic Republic'],CD:['DR Congo','DRC','Democratic Republic of the Congo'],CG:['Republic of the Congo'],BO:['Bolivia'],TW:['Taiwan'],RU:['Russian Federation'],MD:['Moldova']};
const countryByName=new Map();
for(const [code,name] of Object.entries(countryNames))for(const variant of [name,...(aliases[code]||[])])countryByName.set(norm(variant),code);
function exactCountry(value){return countryByName.get(norm(value))||null}
function countriesInLocation(location){
 // Only explicit country strings in advertised location fields, never employer HQ, city-to-country guesses or market labels.
 let parts=String(location||'').split(/(?:\s*[,;|/]\s*|\s+or\s+|\s+[-–—]\s+)/i);
 const found=new Set();
 for(const p of parts){
  const cleaned=p.trim().replace(/^(?:remote|home based|hybrid|on.site|location)\s*[:,-]?\s*/i,'').replace(/\s*\(?\b(?:remote|hybrid|on.site|only)\b\)?\s*$/i,'').trim();
  const code=exactCountry(cleaned);
  if(code)found.add(code)
 }
 // Georgia is ambiguous with a US state when the posting also names the US.
 if(found.has('US'))found.delete('GE');
 return found
}
function hasCountryConflict(job,code){
 const input=String(job.title||'')+' '+String(job.description||'');
 const names=[countryNames[code],...(aliases[code]||[])].filter(Boolean);
 // Country-specific exclusion close to the selected country's name.
 const escape=v=>v.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
 return names.some(name=>{
  const p=new RegExp('(?:\\b(?:excluding|except|not (?:open|available|eligible) (?:in|to)|cannot (?:hire|employ) (?:in|from)|unable to (?:hire|employ) (?:in|from))\\s+|\\bno (?:applicants|candidates) from\\s+)'+escape(name)+'(?:\\b|$)','i');
  return p.test(input)
 })
}
function geoEvidence(job,code){
 if(!code)return {grade:'unchecked',label:'Location not compared',reason:'Select a work country to compare advertised eligibility.'};
 const name=countryNames[code]||code;
 if(hasCountryConflict(job,code))return {grade:'excluded',label:'Location excluded',reason:'The posting contains an exclusion of '+name+'.'};
 const explicitlyListed=Array.isArray(job.countries)?job.countries.filter(v=>typeof v==='string'):[];
 if(explicitlyListed.length){
  const listed=explicitlyListed.map(v=>countryNames[v.toUpperCase()]?v.toUpperCase():exactCountry(v));
  if(listed.includes(code))return {grade:'stated',label:'Country listed',reason:name+' appears in the source’s eligible countries. Check any other employer requirements.'};
  return {grade:'excluded',label:'Country not listed',reason:name+' is absent from the source’s country list.'}
 }
 const remote=job.mode==='Remote';
 const restricted=/\b(?:excluding|except|ineligible|not (?:available|open|eligible) (?:in|to)|only (?:available|open|hiring|hire|accepting|applicants|candidates|residents|people)|restricted to|(?:must|need to|required to|should) (?:be )?(?:based|located|reside|live|work|authorized)|(?:based|reside|located|authorized to work|eligible to work|right to work) in|(?:cannot|can.t|do not|unable to) (?:hire|employ|accept)|(?:USA?|UK|EU|Canada|India|Europe|Americas|EMEA|APAC|Africa) only|time ?zone restrictions?)\b/i.test(String(job.title||'')+' '+String(job.description||''));
 const evidence=typeof job.reachEvidence==='string'?job.reachEvidence.trim():'';
 const loc=String(job.location||'');
 // The board already checks the job text for contradicted broad reach. Require explicit advertised reach evidence too.
 if(remote&&!restricted&&job.region==='Worldwide'&&evidence&&/^(?:Home based - |Remote, )?(?:Worldwide|Global|Anywhere in the World)$/i.test(loc)){
  return {grade:'stated',label:'Worldwide advertised',reason:'Source evidence: '+evidence.slice(0,240)+'. Confirm work authorization and local restrictions with the employer.'}
 }
 if(remote&&!restricted&&job.region==='Africa-wide'&&evidence&&AFRICA.has(code)&&/^(?:Home based - |Remote, )?(?:Africa-wide|Anywhere in Africa)$/i.test(loc)){
  return {grade:'stated',label:'Africa-wide advertised',reason:'Source evidence: '+evidence.slice(0,240)+'. Confirm hiring availability in '+name+'.'}
 }
 if(remote&&job.region==='Africa-wide'&&evidence&&!AFRICA.has(code))return {grade:'excluded',label:'Africa-wide role',reason:'The advertised reach is Africa-wide.'};
 const explicit=countriesInLocation(loc);
 if(explicit.has(code))return {grade:'advertised',label:'Advertised country match',reason:'Advertised location: '+loc.slice(0,180)+'. This is not a guarantee of eligibility.'};
 if(explicit.size&&(/\bonly\b|\bremote\b/i.test(loc)||remote)) {
  // Broad region mixed into the location is not an exhaustive country list.
  if(!/\b(?:worldwide|global|emea|apac|latam|africa|asia|europe|americas|oceania|north america|south america)\b/i.test(loc.replace(/South Africa/gi,'')))return {grade:'excluded',label:'Different advertised country',reason:'The advertised location is '+loc.slice(0,180)+', not '+name+'.'}
 }
 return {grade:'uncertain',label:'Confirm location',reason:'The posting does not establish hiring eligibility for '+name+'. Advertised location: '+loc.slice(0,180)+'.'}
}
function safeURL(value){
 try{const parsed=new URL(String(value));return parsed.protocol==='https:'&&!parsed.username&&!parsed.password&&parsed.hostname&&parsed.hostname.includes('.')?parsed.href:null}catch{return null}
}
function current(job,source,now){
 return !!source&&source.ok===true&&Number.isFinite(source.last)&&source.last>0&&source.last<=now&&now-source.last<DAY&&Number.isFinite(job.posted)&&job.posted>0&&job.posted<=now&&now-job.posted<30*DAY&&(!job.expires||(Number.isFinite(job.expires)&&job.expires>now));
}
function evidenceFor(job,skill){
 const title=String(job.title||''),desc=String(job.description||'');
 if(skill.pattern.test(title))return {label:skill.label,excerpt:title.slice(0,210),title:true};
 const match=skill.pattern.exec(desc);
 if(!match)return null;
 const index=match.index,start=Math.max(0,index-85),end=Math.min(desc.length,index+match[0].length+95);
 return {label:skill.label,excerpt:(start?'…':'')+desc.slice(start,end).replace(/\s+/g,' ').trim()+(end<desc.length?'…':''),title:false}
}
function compareSkills(job,selected){
 const mentions=SKILLS.map(skill=>evidenceFor(job,skill)).filter(Boolean);
 const own=new Set([...selected].filter(x=>SKILL_LABELS.has(x)));
 const matched=mentions.filter(m=>own.has(m.label));
 const gaps=mentions.filter(m=>!own.has(m.label));
 const score=mentions.length&&own.size?Math.round(matched.length/mentions.length*100):null;
 return {mentions,matched,gaps,score}
}
const gradeRank={stated:0,advertised:1,unchecked:1,uncertain:2,excluded:3};
function rank(feed,preferences,now=Math.floor(Date.now()/1000)){
 const prefs={category:'',country:'',mode:'Remote',includeUncertain:false,skills:[],...preferences};
 const selected=new Set(prefs.skills.filter(s=>SKILL_LABELS.has(s)));
 if(!feed||!Array.isArray(feed.jobs)||!feed.sources||!Number.isFinite(feed.updated)||now-feed.updated>=DAY||feed.updated>now)return [];
 const result=[];
 for(const job of feed.jobs){
  if(!job||typeof job!=='object'||!CATEGORIES.includes(job.category)||!safeURL(job.url)||!current(job,feed.sources[job.source],now))continue;
  if(Array.isArray(job.riskFlags)&&job.riskFlags.length)continue;
  const mode=job.mode==='On_site'?'On-site':job.mode;
  if(prefs.category&&job.category!==prefs.category||prefs.mode&&mode!==prefs.mode)continue;
  const geo=geoEvidence(job,prefs.country);
  if(geo.grade==='excluded'||(geo.grade==='uncertain'&&!prefs.includeUncertain))continue;
  const skills=compareSkills(job,selected);
  if(selected.size&&!skills.matched.length)continue;
  result.push({job,geo,...skills,source:feed.sources[job.source]});
 }
 result.sort((a,b)=>gradeRank[a.geo.grade]-gradeRank[b.geo.grade]||b.matched.length-a.matched.length||(b.score??0)-(a.score??0)||Number(b.job.trustTier==='Employer source'||!!b.job.directEmployer)-Number(a.job.trustTier==='Employer source'||!!a.job.directEmployer)||b.job.posted-a.job.posted||String(a.job.title).localeCompare(String(b.job.title)));
 return result
}
// On-device AI can choose a short list of existing skill mentions only. No free-form
// generated claim is displayed; the result must be a valid subset and evidence is rendered deterministically.
function validateAISelection(raw,gaps){
 if(typeof raw!=='string'||raw.length>700)return null;
 let parsed;try{parsed=JSON.parse(raw)}catch{return null}
 if(!Array.isArray(parsed)||!parsed.length||parsed.length>3||new Set(parsed).size!==parsed.length||parsed.some(x=>typeof x!=='string'||!gaps.includes(x)))return null;
 return parsed;
}
async function chooseFocus(model,matched,gaps,category){
 if(!model||typeof model.availability!=='function'||typeof model.create!=='function'||!gaps.length||!CATEGORIES.includes(category))return null;
 const allowed=gaps.map(x=>x.label).filter(x=>SKILL_LABELS.has(x)).slice(0,24);
 if(!allowed.length)return null;
 const options={expectedInputs:[{type:'text',languages:['en']}],expectedOutputs:[{type:'text',languages:['en']}]};
 let session;
 try{
  if(await model.availability(options)!=='available')return null; // Never auto-download or wait for a download.
  session=await model.create({...options,initialPrompts:[{role:'system',content:'Prioritize job-related skills to explore from the supplied list. Output ONLY a valid JSON array of 1 to 3 distinct exact skill strings from the provided gaps. Do not infer requirements, identities, eligibility or suitability. No additional text.'}]});
  const signal=typeof AbortSignal!=='undefined'&&AbortSignal.timeout?AbortSignal.timeout(13000):undefined;
  const raw=await session.prompt(JSON.stringify({role:category,matched:matched.map(x=>x.label).filter(x=>SKILL_LABELS.has(x)),gaps:allowed}),{responseConstraint:{type:'array',items:{type:'string',enum:allowed},minItems:1,maxItems:3},...(signal?{signal}:{})});
  return validateAISelection(raw,allowed);
 }catch{return null}finally{try{session?.destroy()}catch{}}
}
const api={SKILLS,CATEGORIES,countryNames,geoEvidence,safeURL,current,compareSkills,rank,validateAISelection,chooseFocus};
if(typeof module==='object'&&module.exports)module.exports=api;
if(!root.document)return;
const doc=root.document,$=id=>doc.getElementById(id);
if(!$('match-form'))return;
const state={feed:null,selected:new Set(),rows:[],limit:12,busy:false,tick:null};
const make=(tag,cls,text)=>{const el=doc.createElement(tag);if(cls)el.className=cls;if(text!==undefined)el.textContent=String(text);return el};
const add=(parent,...children)=>{parent.append(...children);return parent};
const controlOption=(el,val,label)=>{const opt=make('option','',label);opt.value=val;el.append(opt)};
for(const category of CATEGORIES)controlOption($('match-category'),category,category);
for(const [code,name] of Object.entries(countryNames).sort((a,b)=>a[1].localeCompare(b[1])))controlOption($('match-country'),code,name);
const skillsRoot=$('match-skills');
for(const skill of SKILLS){
 const chip=make('button','match-chip',skill.label);chip.type='button';chip.setAttribute('aria-pressed','false');
 chip.addEventListener('click',()=>{if(state.selected.has(skill.label))state.selected.delete(skill.label);else state.selected.add(skill.label);chip.setAttribute('aria-pressed',String(state.selected.has(skill.label)))});
 skillsRoot.append(chip)
}
$('match-skill-search').addEventListener('input',()=>{
 const term=$('match-skill-search').value.trim().toLowerCase();
 for(const chip of skillsRoot.querySelectorAll('button'))chip.hidden=!state.selected.has(chip.textContent)&&!chip.textContent.toLowerCase().includes(term);
});
function prefs(){return {category:$('match-category').value,country:$('match-country').value,mode:$('match-mode').value,includeUncertain:$('match-uncertain').checked,skills:[...state.selected]}}
const localTheme=()=>{try{return root.localStorage.dark==='true'}catch{return false}};
doc.body.classList.toggle('dark',localTheme());$('match-theme').addEventListener('click',()=>{const dark=doc.body.classList.toggle('dark');try{root.localStorage.dark=dark}catch{}});
const formatTime=ts=>{try{return new Date(ts*1000).toLocaleString(undefined,{dateStyle:'medium',timeStyle:'short'})}catch{return 'Unknown'}};
const badge=(text,kind='')=>make('span','match-badge '+kind,text);
const listSkills=(items,cls,empty)=>{
 const el=make('div','match-skill-row '+cls);
 if(!items.length)return add(el,make('span','',empty));
 for(const skill of items)el.append(make('span','',skill.label));
 return el
};
function skillFocus(row){
 const wrap=make('div','match-focus');
 const button=make('button','match-link','Prioritize skill gaps with on-device AI');button.type='button';
 const feedback=make('p','match-focus-feedback','Optional. Uses a ready browser model only; your skills stay on this device.');feedback.setAttribute('aria-live','polite');
 button.addEventListener('click',async()=>{
  button.disabled=true;feedback.textContent='Checking whether an on-device model is ready…';
  const picked=await chooseFocus(root.LanguageModel,row.matched,row.gaps,row.job.category);
  if(picked){
   feedback.textContent='AI-selected focus areas (from this posting’s existing skill mentions): '+picked.join(', ')+'. Check the employer’s wording to determine whether they are required.';
  }else{
   feedback.textContent='On-device AI unavailable or not ready. Evidence-based suggestions: '+row.gaps.slice(0,3).map(x=>x.label).join(', ')+'. No model download or network request was made.';
  }
  button.disabled=false
 });
 return add(wrap,button,feedback)
}
function card(row){
 const j=row.job,article=make('article','match-card');
 const title=add(make('div'),make('h3','',j.title),make('p','',j.company+' · '+(j.location||'See posting')));
 const score=make('div','match-score'+(row.score===null?' neutral':''));
 if(row.score!==null)add(score,make('strong','',row.score+'%'),make('span','',row.matched.length+'/'+row.mentions.length+' overlap'));
 else score.textContent='No score yet';
 article.append(add(make('div','match-card-top'),title,score));
 const badges=make('div','match-badges');
 for(const val of [j.category,j.mode,j.kind,j.pay])if(val)badges.append(badge(val));
 badges.append(badge(row.geo.label,row.geo.grade==='stated'?'good':row.geo.grade==='uncertain'?'warn':''));
 if(j.trustTier==='Employer source'||j.directEmployer===true)badges.append(badge('Employer source','good'));
 else if(['Job board','Community post'].includes(j.trustTier))badges.append(badge(j.trustTier));
 article.append(badges);
 const content=make('div','match-evidence');
 add(content,make('b','','Location evidence'),make('p','',row.geo.reason));
 if(row.mentions.length){
  add(content,make('b','match-skill-label','Skills you selected that are mentioned'),listSkills(row.matched,'','None selected'));
  add(content,make('b','','Other skills mentioned (explore)'),listSkills(row.gaps,'match-gap-row','No other catalogue skills found'));
  const examples=[...row.matched.slice(0,2),...row.gaps.slice(0,1)];
  if(examples.length){
   const details=make('details','match-details');
   add(details,make('summary','','See posting evidence'));
   for(const evidence of examples){const quote=make('div','match-excerpt');add(quote,make('b','',evidence.label+': '),make('span','',evidence.excerpt));details.append(quote)}
   content.append(details)
  }
  if(row.gaps.length)content.append(skillFocus(row))
 }else add(content,make('p','','No catalogue skill mentions found in the available posting text. Read the full listing.'));
 add(content,make('p','match-source','Source: '+j.source+' · Source feed refreshed '+formatTime(row.source.last)+' · Posted '+formatTime(j.posted)+'. Source freshness is not a guarantee that the employer is still hiring.'));
 const url=safeURL(j.url);
 if(url){const link=make('a','match-apply','Read original listing ↗');link.href=url;link.target='_blank';link.rel='noopener noreferrer';content.append(link)}
 article.append(content);
 return article
}
function render(){
 const results=$('match-results');results.replaceChildren();results.setAttribute('aria-busy','false');
 const now=Math.floor(Date.now()/1000);
 if(!state.feed||now-state.feed.updated>=DAY){
  $('match-status').textContent='Fresh feed unavailable.';
  const empty=make('div','match-empty');add(empty,make('h3','','Job feed temporarily unavailable'),make('p','','We do not show old results as fresh. Try refreshing the feed or return to the board.'));
  const link=make('a','','Browse the job board');link.href='/jobs.html';empty.append(link);results.append(empty);$('match-more').hidden=true;return
 }
 state.rows=rank(state.feed,prefs(),now);
 const unknown=state.rows.filter(row=>row.geo.grade==='uncertain').length;
 $('match-status').textContent=state.rows.length+' matching fresh listings'+(unknown?' · '+unknown+' require location confirmation':'')+'.';
 if(!state.rows.length){
  const empty=make('div','match-empty');add(empty,make('h3','','No matches with these preferences'),make('p','','Try fewer skills, another role family, or include locations that need confirmation. We never invent country eligibility.'));
  results.append(empty)
 }else for(const row of state.rows.slice(0,state.limit))results.append(card(row));
 $('match-more').hidden=state.limit>=state.rows.length;
}
async function fetchFeed(){
 if(state.busy)return;
 state.busy=true;$('match-refresh').disabled=true;$('match-status').textContent='Checking fresh source evidence…';$('match-results').setAttribute('aria-busy','true');
 try{
  const response=await root.fetch('/api/jobs?view=board',{cache:'no-store',signal:AbortSignal.timeout(180000)});
  if(!response.ok)throw Error('Feed unavailable');
  const next=await response.json(),now=Math.floor(Date.now()/1000);
  if(!next||!Array.isArray(next.jobs)||!next.sources||!Number.isFinite(next.updated)||next.updated<=0||next.updated>now||now-next.updated>=DAY)throw Error('Feed stale');
  if(!state.feed||next.updated>=state.feed.updated)state.feed=next;
 }catch{/* Use only still-fresh evidence from this tab, if available. */}
 finally{state.busy=false;$('match-refresh').disabled=false;render()}
}
$('match-form').addEventListener('submit',event=>{event.preventDefault();state.limit=12;if(state.feed)render();else fetchFeed()});
$('match-reset').addEventListener('click',()=>{state.selected.clear();$('match-form').reset();skillsRoot.querySelectorAll('button').forEach(chip=>{chip.setAttribute('aria-pressed','false');chip.hidden=false});state.limit=12;render()});
$('match-more').addEventListener('click',()=>{state.limit+=12;render()});
$('match-refresh').addEventListener('click',fetchFeed);
function checkFreshness(){
 if(doc.hidden||state.busy)return;
 const now=Math.floor(Date.now()/1000);
 if(!state.feed||now-state.feed.updated>=3600){fetchFeed();return}
 if(state.rows.some(row=>!current(row.job,row.source,now)))render();
}
doc.addEventListener('visibilitychange',checkFreshness);
setInterval(checkFreshness,60000);
fetchFeed();
})(typeof globalThis!=='undefined'?globalThis:this);
