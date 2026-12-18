const sessionEmail='sulisumenpeter.tech@gmail.com'
const sessionNumber='2347032779814'
const sessionBody=encodeURIComponent(`Hello Peter,

I’d like to book a one-on-one session through Veylane Jobs.

Name:
What I’d like to discuss:
Preferred dates and times:
Time zone:

Please confirm a time that works for you.`)
const sessionEmailUrl='mailto:'+sessionEmail+'?subject='+encodeURIComponent('Veylane Jobs — One-on-one session request')+'&body='+sessionBody
const sessionWhatsAppUrl=sessionNumber?'https://wa.me/'+sessionNumber+'?text='+sessionBody:null
document.currentScript.insertAdjacentHTML('beforebegin',`<header><div class="wrap">
<a href="/" id="home"><svg width="36" height="34" viewBox="0 0 36 34" fill="currentColor"><path d="M0 30 10 4h8L8 30zm11 0 10-26h8L19 30zm11 0 7-18 5 12-2 6z"/></svg>Veylane Jobs</a>
<nav id="nav" aria-label="Main"><a href="/">Home</a><a href="jobs.html">Find jobs</a><a href="jobs.html?africa">Africa</a><a href="jobs.html?sponsorship">Sponsorship</a><a href="/#categories">Categories</a><button class="sessionLink" aria-haspopup="dialog" aria-label="Book a one-on-one session"><i data-i="calendar-check"></i>Book a 1:1</button></nav>
<div class="actions"><button id="theme" aria-label="Change color theme"></button><a class="saved" aria-label="Saved jobs" id="saved" href="jobs.html?saved"><i data-i="bookmark"></i>Saved jobs</a><button id="menu" aria-label="Menu" aria-expanded="false" aria-controls="nav"><i data-i="menu"></i></button></div>
</div></header>`)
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
  location.hash==='#categories'?'/#categories':'/'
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
