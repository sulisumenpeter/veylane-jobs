const sessionEmail='sulisumenpeter.tech@gmail.com'
const sessionNumber='2347032779814'
const sessionBody=encodeURIComponent(`Hello Peter,

I’d like to book a one-on-one session through RolesAhead.

Name:
What I’d like to discuss:
Preferred dates and times:
Time zone:

Please confirm a time that works for you.`)
const sessionEmailUrl='mailto:'+sessionEmail+'?subject='+encodeURIComponent('RolesAhead — One-on-one session request')+'&body='+sessionBody
const sessionWhatsAppUrl=sessionNumber?'https://wa.me/'+sessionNumber+'?text='+sessionBody:null
document.currentScript.insertAdjacentHTML('beforebegin',`<header><div class="wrap">
<a href="/" id="home"><svg width="36" height="34" viewBox="0 0 36 34" fill="currentColor"><path d="M4 4h13c7 0 11 3.6 11 9 0 4.4-2.6 7.7-6.8 9l9.5 8h-9.8l-8.4-7.5H11V30H4V4zm7 6v6.5h5.5c3 0 4.4-1 4.4-3.2S19.5 10 16.5 10H11z"/></svg>RolesAhead</a>
<nav id="nav" aria-label="Main"><a href="/">Home</a><a href="jobs.html">Find jobs</a><a href="jobs.html?africa">Africa</a><a href="jobs.html?sponsorship">Sponsorship</a><a href="/#categories">Categories</a><a href="/#daily-alerts">Job alerts</a><button class="sessionLink" aria-haspopup="dialog" aria-label="Book a one-on-one session"><i data-i="calendar-check"></i>Book a 1:1</button></nav>
<div class="actions"><button id="theme" aria-label="Change color theme"></button><a class="saved" aria-label="Saved jobs" id="saved" href="jobs.html?saved"><i data-i="bookmark"></i>Saved jobs</a><button id="menu" aria-label="Menu" aria-expanded="false" aria-controls="nav"><i data-i="menu"></i></button></div>
</div></header>
<a class="floatingWhatsApp" href="https://wa.me/${sessionNumber}" target="_blank" rel="noopener noreferrer"
   aria-label="Chat with RolesAhead on WhatsApp (opens in a new tab)" title="Chat on WhatsApp">
  <svg aria-hidden="true" width="30" height="30" viewBox="0 0 24 24" fill="currentColor"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413Z"/></svg>
</a>`)
const mainNav=document.getElementById('nav')
const menuToggle=document.getElementById('menu')
function closeMenu(){
 mainNav.classList.remove('open')
 menuToggle.setAttribute('aria-expanded','false')
}
menuToggle.onclick=()=>menuToggle.setAttribute('aria-expanded',mainNav.classList.toggle('open'))
mainNav.onclick=closeMenu
document.addEventListener('click',e=>{if(!e.target.closest('header'))closeMenu()})
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'&&mainNav.classList.contains('open')){closeMenu();menuToggle.focus()}
})
function highlightNav(){
 const params=new URLSearchParams(location.search)
 const target=location.pathname.endsWith('/jobs.html')?
  params.has('saved')?'jobs.html?saved':params.has('africa')?'jobs.html?africa':params.has('sponsorship')?'jobs.html?sponsorship':'jobs.html':
  location.hash==='#categories'?'/#categories':location.hash==='#daily-alerts'?'/#daily-alerts':'/'
 for(const link of document.querySelectorAll('#nav a,#saved')){
  if(link.getAttribute('href')===target)link.setAttribute('aria-current','page')
  else link.removeAttribute('aria-current')
 }
}
highlightNav()
window.addEventListener('hashchange',highlightNav)

document.addEventListener('DOMContentLoaded',()=>{
 const links=`<div class="sessionOptions">
  ${sessionWhatsAppUrl?`<a class="whatsapp" href="${sessionWhatsAppUrl}" target="_blank" rel="noopener noreferrer">${icon('arrow-up-right')}WhatsApp</a>`:''}
  <a class="sessionEmail" href="${sessionEmailUrl}">${icon('mail')}Email Peter</a>
 </div>`
 const footer=document.querySelector('.siteFooter')
 footer.insertAdjacentHTML('afterbegin',`
  <section class="wrap sessionCta">
   <div><h2>Book a one-on-one session</h2>
   <p>Share your preferred times and time zone. Peter will reply to confirm.</p></div>
   ${links}
  </section>`)
 document.querySelector('.sessionLink').onclick=()=>{
  modal(`<div class="sessionDialog"><h2>Book a one-on-one session</h2>
   <p>Tell Peter what you’d like to discuss and suggest a couple of times. Include your time zone so he can confirm a slot.</p>
   ${links}
   <p>Prefer to write your own message? Email <a href="mailto:${sessionEmail}">${sessionEmail}</a>.</p>
  </div>`)
 }
})
