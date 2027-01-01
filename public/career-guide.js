// Career guide pages: theme, icons and dialog behaviour (reconstructed from live site).
const icon=n=>'<svg class="icon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linejoin="round" stroke-linecap="round">'+(typeof icons!=='undefined'&&icons[n]?icons[n]:'')+'</svg>';
const guideDialog=document.querySelector("dialog");
function modal(content){document.querySelector('#detail').innerHTML=content;guideDialog.showModal();guideDialog.scrollTop=0}
if(guideDialog){
 const close=document.querySelector('#close'); if(close)close.onclick=()=>guideDialog.close();
 guideDialog.addEventListener('click',e=>{if(e.target===guideDialog)guideDialog.close()});
}
document.querySelectorAll('[data-i]').forEach(i=>i.outerHTML=icon(i.dataset.i));
const applyTheme=dark=>{document.body.classList.toggle('dark',dark);const t=document.querySelector('#theme');if(t)t.innerHTML=icon(dark?'sun':'moon');try{localStorage.dark=String(dark)}catch{}};
try{applyTheme(localStorage.dark==='true')}catch{applyTheme(false)}
const themeBtn=document.querySelector('#theme');
if(themeBtn)themeBtn.onclick=()=>applyTheme(!document.body.classList.contains('dark'));
document.querySelectorAll("#nav a[aria-current]").forEach(a=>a.removeAttribute("aria-current"));
