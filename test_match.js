'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {rank,geoEvidence,current,compareSkills,safeURL,validateAISelection,chooseFocus}=require('./public/match.js');
const DAY=86400,NOW=2_000_000_000;
const base={title:'Automation Engineer',company:'Acme',description:'Build workflow automation with Python and APIs.',location:'Worldwide',mode:'Remote',kind:'Full-time',pay:'',posted:NOW-DAY,expires:NOW+DAY,category:'Workflow Automation',source:'Acme',region:'Worldwide',reachEvidence:'work from anywhere in the world',directEmployer:true,url:'https://example.org/jobs/automation'};
const feed=jobs=>({jobs,sources:{Acme:{ok:true,last:NOW-60}},updated:NOW-20});
const job=overrides=>({...base,...overrides});
test('explicit worldwide and listed country are stated; a remote label is not',()=>{
 assert.equal(geoEvidence(base,'NG').grade,'stated');
 assert.equal(geoEvidence(job({countries:['Nigeria','United States'],location:'2 eligible countries'}),'NG').grade,'stated');
 assert.equal(geoEvidence(job({countries:['NG','US'],location:'2 eligible countries'}),'NG').grade,'stated');
 assert.equal(geoEvidence(job({countries:['United States'],location:'United States'}),'NG').grade,'excluded');
 const unknown=job({location:'Remote',region:'',reachEvidence:''});
 assert.equal(geoEvidence(unknown,'NG').grade,'uncertain');
});
test('worldwide without reach evidence or contradicted by restrictions is uncertain',()=>{
 assert.equal(geoEvidence(job({reachEvidence:''}),'NG').grade,'uncertain');
 assert.equal(geoEvidence(job({description:'This position is US only. Build with Python.'}),'NG').grade,'uncertain');
 assert.equal(geoEvidence(job({description:'Work globally, except Nigeria.'}),'NG').grade,'excluded');
});
test('Africa-wide is based on explicit reach and geography, regional labels are unconfirmed',()=>{
 const af=job({location:'Anywhere in Africa',region:'Africa-wide',reachEvidence:'anywhere in Africa'});
 assert.equal(geoEvidence(af,'NG').grade,'stated');
 assert.equal(geoEvidence(af,'US').grade,'excluded');
 const regional=job({location:'Remote EMEA',region:'Regional',reachEvidence:'',markets:['Africa','Europe','Asia']});
 assert.equal(geoEvidence(regional,'NG').grade,'uncertain');
});
test('country-specific advertised location is discovery evidence, not guaranteed eligibility',()=>{
 assert.equal(geoEvidence(job({location:'US - Remote',region:'',reachEvidence:''}),'US').grade,'advertised');
 assert.equal(geoEvidence(job({location:'US - Remote',region:'',reachEvidence:''}),'NG').grade,'excluded');
 assert.equal(geoEvidence(job({location:'London (remote)',region:'',reachEvidence:''}),'GB').grade,'uncertain');
 assert.notEqual(geoEvidence(job({location:'Atlanta, Georgia, United States',region:'',reachEvidence:''}),'GE').grade,'advertised');
});
test('freshness rejects future rows, expired jobs, old postings and failed or stale source refresh',()=>{
 assert.equal(current(base,{ok:true,last:NOW-60},NOW),true);
 assert.equal(current(job({posted:NOW+1}),{ok:true,last:NOW-60},NOW),false);
 assert.equal(current(job({expires:NOW}),{ok:true,last:NOW-60},NOW),false);
 assert.equal(current(job({posted:NOW-30*DAY}),{ok:true,last:NOW-60},NOW),false);
 assert.equal(current(base,{ok:true,last:NOW-DAY},NOW),false);
 assert.equal(current(base,{ok:false,last:NOW-60},NOW),false);
 assert.equal(current(base,{ok:true,last:NOW+1},NOW),false);
 assert.equal(rank({...feed([base]),updated:NOW-DAY},{mode:''},NOW).length,0);
});
test('rank respects role, modes, location, uncertainty and avoids unrelated jobs',()=>{
 const rows=[
  base,
  job({title:'Python and APIs engineer',description:'Python and APIs',url:'https://example.org/jobs/exact'}),
  job({title:'High score uncertain',description:'Python',location:'Remote',region:'',reachEvidence:'',url:'https://example.org/jobs/unknown'}),
  job({title:'Wrong location',location:'United States only',region:'',reachEvidence:'',description:'Python',url:'https://example.org/jobs/us'}),
  job({title:'Wrong category',category:'Machine Learning',url:'https://example.org/jobs/other'}),
  job({title:'Onsite',mode:'On_site',url:'https://example.org/jobs/local'}),
  job({title:'No overlap',description:'JavaScript React',url:'https://example.org/jobs/nonmatch'})
 ];
 const prefs={skills:['Python','APIs'],country:'NG',mode:'Remote',category:'Workflow Automation'};
 let result=rank(feed(rows),prefs,NOW);
 assert.deepEqual(result.map(x=>x.job.title),['Python and APIs engineer','Automation Engineer']);
 result=rank(feed(rows),{...prefs,includeUncertain:true},NOW);
 assert.equal(result.at(-1).geo.grade,'uncertain');assert.equal(result.length,3);
 assert.equal(rank(feed(rows),{category:'Workflow Automation',mode:'On-site'},NOW)[0].job.title,'Onsite');
});
test('skill matching uses word boundaries, mentions and evidence rather than assumed requirements',()=>{
 const x=compareSkills(job({title:'Python Engineer',description:'APIs, Docker and JavaScript. Ragtime and gits are unrelated.'}),new Set(['Python','APIs','gender','race']));
 assert.deepEqual(x.matched.map(m=>m.label),['Python','APIs']);
 assert.deepEqual(x.gaps.map(m=>m.label),['JavaScript','Docker']);
 assert.equal(x.score,50);
 assert.ok(x.matched.every(m=>m.excerpt));
 assert.equal(compareSkills(base,new Set()).score,null);
});
test('job URLs only permit non-credentialed HTTPS; injection is not linkable',()=>{
 assert.equal(safeURL('javascript:alert(1)'),null);
 assert.equal(safeURL('data:text/html,<script>bad</script>'),null);
 assert.equal(safeURL('http://example.org'),null);
 assert.equal(safeURL('https://user:pass@example.org/'),null);
 assert.equal(safeURL('//example.org'),null);
 assert.equal(safeURL('https://example.org/jobs/'), 'https://example.org/jobs/');
 assert.equal(rank(feed([job({url:'javascript:evil()'})]),{},NOW).length,0);
});
test('risk-flagged listings do not enter the match recommendations',()=>{
 const flagged=job({riskFlags:['Possible applicant fee']});
 assert.equal(rank(feed([flagged]),{},NOW).length,0);
});
test('model output validates exact distinct IDs, no inventions',()=>{
 assert.deepEqual(validateAISelection('["Python","SQL"]',['Python','SQL','Docker']),['Python','SQL']);
 assert.equal(validateAISelection('["Python","Invented"]',['Python']),null);
 assert.equal(validateAISelection('["Python","Python"]',['Python']),null);
 assert.equal(validateAISelection('Great: ["Python"]',['Python']),null);
 assert.equal(validateAISelection('["<script>bad</script>"]',['Python']),null);
});
test('AI skips unsupported/downloadable model and validates output before displaying',async()=>{
 const matched=[{label:'Python'}],gaps=[{label:'Docker'},{label:'SQL'}];
 let created=0,destroyed=0,prompted='';
 const model={availability:async()=> 'downloadable',create:async()=>{created++;return {}}};
 assert.equal(await chooseFocus(model,matched,gaps,'Workflow Automation'),null);assert.equal(created,0);
 model.availability=async()=> 'available';model.create=async()=>{created++;return {prompt:async raw=>{prompted=raw;return '["Docker"]'},destroy:()=>destroyed++}};
 assert.deepEqual(await chooseFocus(model,matched,gaps,'Workflow Automation'),['Docker']);
 assert.equal(created,1);assert.equal(destroyed,1);
 assert.deepEqual(JSON.parse(prompted),{role:'Workflow Automation',matched:['Python'],gaps:['Docker','SQL']});
 model.create=async()=>({prompt:async()=> '["Invented skill"]',destroy:()=>destroyed++});
 assert.equal(await chooseFocus(model,matched,gaps,'Workflow Automation'),null);assert.equal(destroyed,2)
});
// Run the actual browser script with a tiny DOM double. A dangerous HTML write throws,
// so this exercises the real renderer and checks that job titles and excerpts are only text.
test('unsafe source text is inserted as text and never as HTML',async()=>{
 const vm=require('node:vm'),fs=require('node:fs');
 class Elem{
  constructor(tag='div'){this.tag=tag;this.children=[];this.attributes={};this.className='';this.value='';this.checked=false;this.listeners={};this.textContent='';this.classList={toggle:()=>false}}
  set innerHTML(_){throw Error('Unsafe HTML write')}
  set outerHTML(_){throw Error('Unsafe HTML write')}
  append(...children){this.children.push(...children)}
  replaceChildren(...children){this.children=children}
  setAttribute(k,v){this.attributes[k]=v}
  addEventListener(name,fn){this.listeners[name]=fn}
  querySelectorAll(tag){return this.children.filter(x=>x.tag===tag)}
  reset(){}
 }
 const ids=new Map();
 const doc={body:new Elem('body'),hidden:false,createElement:tag=>new Elem(tag),getElementById:id=>{if(!ids.has(id))ids.set(id,new Elem());return ids.get(id)},addEventListener(){}};
 const malicious='<img src=x onerror=alert(1)> Python';
 const record=job({title:malicious,description:'Python and APIs <script>alert(1)</script>',posted:Math.floor(Date.now()/1000)-100,expires:Math.floor(Date.now()/1000)+100});
 const data={jobs:[record],sources:{Acme:{ok:true,last:Math.floor(Date.now()/1000)-30}},updated:Math.floor(Date.now()/1000)-20};
 const context={document:doc,URL,AbortSignal,fetch:async()=>({ok:true,json:async()=>data}),setInterval(){},Intl,Date,console};
 vm.runInNewContext(fs.readFileSync(require.resolve('./public/match.js'),'utf8'),context);
 await new Promise(resolve=>setImmediate(resolve));
 const all=(el)=>[el,...el.children.flatMap(all)];
 const children=all(ids.get('match-results'));
 assert.ok(children.some(el=>el.tag==='h3'&&el.textContent===malicious));
 assert.equal(children.some(el=>el.tag==='img'||el.tag==='script'),false);
 assert.equal(children.filter(el=>el.tag==='a').length,1);
 assert.equal(children.find(el=>el.tag==='a').href,base.url);
});
