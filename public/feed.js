// Keep the last snapshot through brief outages, but never extend a known deadline.
function watchFeed(update,unavailable){
 let snapshot,busy=false,offset=0,lastVersion
 function refresh(){
  if(!snapshot)return
  const now=(Date.now()+offset)/1000
  const counts=new Map()
  const jobs=snapshot.jobs.filter(job=>{
   const source=snapshot.sources[job.source]
   if(!job.posted||job.posted>now||now-job.posted>=30*86400)return false
   if((job.expires&&job.expires<=now)||now-source.last>=86400)return false
   counts.set(job.source,(counts.get(job.source)||0)+1)
   return true
  })
  const version=snapshot.updated+'-'+jobs.length
  if(version===lastVersion)return
  const sources={}
  for(const [name,info] of Object.entries(snapshot.sources)){
   sources[name]={...info,ok:info.ok&&now-info.last<86400,count:counts.get(name)||0}
  }
  update({...snapshot,jobs,sources})
  lastVersion=version
 }
 async function check(){
  if(busy||document.hidden)return
  busy=true
  try{
   refresh()
   const res=await fetch('/api/jobs',{signal:AbortSignal.timeout(180000)})
   if(!res.ok)throw Error('Feed HTTP '+res.status)
   const next=await res.json()
   if(!Array.isArray(next.jobs)||!next.sources)throw Error('Invalid feed')
   const clock=Date.parse(res.headers.get('Date'))
   if(Number.isFinite(clock))offset=clock-Date.now()
   snapshot=next
   refresh()
  }catch(err){
   if(!snapshot)unavailable(err)
   else console.warn('Retrying the job feed in one minute',err)
  }finally{busy=false}
 }
 // A recent bundled snapshot keeps first visits fast during a cold refresh.
 setTimeout(async()=>{
  if(snapshot)return
  try{
   const res=await fetch('/jobs.json')
   const seed=await res.json()
   if(!snapshot&&seed.updated>Date.now()/1000-86400){
    snapshot=seed
    refresh()
   }
  }catch(err){console.warn('Bundled feed unavailable',err)}
 },1200)
 setInterval(check,60000)
 document.addEventListener('visibilitychange',check)
 window.addEventListener('pageshow',e=>{if(e.persisted)check()})
 check()
}
