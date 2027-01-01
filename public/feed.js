// Keep the last snapshot through brief outages, but never extend a known deadline.
function watchFeed(update,unavailable){
 const url='/api/jobs?view=cards'
 const fallbacks=['https://veylane-jobs.vercel.app/api/jobs?view=cards','jobs.json']
 let snapshot,busy=false,offset=0,lastVersion
 const nowSeconds=()=>Math.floor((Date.now()+offset)/1000)
 function accept(feed){
  if(!Array.isArray(feed.jobs)||!feed.sources||!Number.isFinite(feed.updated))throw Error('Invalid feed')
  if(snapshot&&feed.updated<snapshot.updated)return
  snapshot=feed
  refresh()
 }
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
  if(document.hidden)return
  refresh()
  if(busy||(snapshot&&nowSeconds()-snapshot.updated<3600))return
  busy=true
  try{
   let res,raw,lastErr
   for(const candidate of [url,...fallbacks]){
    try{
     res=await fetch(candidate,{signal:AbortSignal.timeout(180000)})
     if(!res.ok)throw Error('Feed HTTP '+res.status)
     raw=await res.text(); break
    }catch(e){lastErr=e; res=null}
   }
   if(!res)throw lastErr||Error('Feed unavailable')
   const next=JSON.parse(raw)
   // CDN Date can refer to the original response, not the time of this visit.
   const clock=Date.parse(res.headers.get('Date'))+Number(res.headers.get('Age')||0)*1000
   if(Number.isFinite(clock)&&clock>Date.now())offset=clock-Date.now()
   if(nowSeconds()-next.updated>=86400)throw Error('Job feed is too old')
   accept(next)
   if(typeof caches!=='undefined'){
    // Save only public feed data, with no searches or bookmarks.
    caches.open('veylane-v2').then(c=>c.put(url,new Response(raw))).catch(()=>{})
   }
  }catch(err){
   if(!snapshot)unavailable(err)
   else console.warn('Retrying the job feed in one minute',err)
  }finally{busy=false}
 }
 // Do not compete with a fast preload. Restore a recent copy if the network stalls.
 setTimeout(async()=>{
  if(snapshot||typeof caches==='undefined')return
  try{
   const cached=await (await caches.open('veylane-v2')).match(url)
   if(!cached||snapshot)return
   const feed=await cached.json()
   if(!snapshot&&nowSeconds()-feed.updated<86400)accept(feed)
  }catch{/* Private browsing may disable Cache Storage. */}
 },150)
 setInterval(check,60000)
 document.addEventListener('visibilitychange',check)
 window.addEventListener('pageshow',e=>{if(e.persisted)check()})
 check()
}
