/* Shared homepage and detailed-page invitation. Email is never persisted in the browser. */
(function(root){
  'use strict';
  function mount({form, email, category, market, consent, submit, status, challenge}, deps = {}) {
    const fetcher=deps.fetcher || root.fetch.bind(root);
    const doc=deps.document || root.document;
    let available=false,pending=false,token='',widget=null,config=null,challengeLoading=false;
    function state(message){status.textContent=message}
    function update(){submit.disabled=!available||!token||!consent.checked||pending}
    function unavailable(message){available=false;email.disabled=consent.disabled=true;token='';state(message);update()}
    function beginChallenge(){
      if(!config||challengeLoading||widget!==null)return;
      challengeLoading=true;
      const script=doc.createElement('script');
      script.src='https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
      script.async=true;script.defer=true;
      script.onload=()=>{
        try{
          widget=root.turnstile.render(challenge,{
            sitekey:config.sitekey,action:config.action,theme:'auto',size:'flexible',
            callback:value=>{token=value;update()},
            'expired-callback':()=>{token='';update()},
            'error-callback':()=>{token='';update();state('Anti-spam check unavailable. Reload the page and try again.')}
          });
          state('Complete the check and request your confirmation email.');update();
        }catch(_){unavailable('Email signup is temporarily unavailable. You can still browse jobs.')}
      };
      script.onerror=()=>unavailable('Email signup is temporarily unavailable. You can still browse jobs.');
      doc.head.append(script);
    }
    // No third-party anti-spam script until the visitor wants to subscribe.
    consent.addEventListener('change',()=>{if(consent.checked)beginChallenge();update()});
    form.addEventListener('submit',async event=>{
      event.preventDefault();
      if(!available||pending||!token||!consent.checked||!form.reportValidity())return;
      pending=true;update();state('Requesting a confirmation link…');
      try{
        const response=await fetcher('/api/newsletter',{
          method:'POST',credentials:'omit',headers:{'Content-Type':'application/json'},
          body:JSON.stringify({email:email.value,category:category.value,market:market.value,
            consent:consent.checked,website:form.elements.website.value,challenge:token}),cache:'no-store'
        });
        const result=await response.json();
        state(result.message||'Email signup is temporarily unavailable.');
        if(response.status===202&&result.status==='confirmation_requested'){
          email.value='';consent.checked=false;
        }
      }catch(_){state('We could not confirm the request. Check your inbox before trying again.')}
      finally{
        token='';pending=false;
        if(widget!==null)try{root.turnstile.reset(widget)}catch(_){}
        update();
      }
    });
    async function load(){
      try{
        const response=await fetcher('/api/newsletter',{cache:'no-store',credentials:'omit'});
        if(!response.ok)throw Error('Status unavailable');
        const result=await response.json();
        if(result.available===true&&typeof result.sitekey==='string'&&result.sitekey){
          config=result;available=true;email.disabled=consent.disabled=false;
          state(result.message||'Confirm your email before receiving alerts.');
          if(consent.checked)beginChallenge();
          update();
        }else unavailable(result.message||'Email alerts are not connected yet. Browse today’s jobs.');
      }catch(_){unavailable('Email alerts are not connected yet. You can still browse today’s jobs.')}
    }
    email.disabled=consent.disabled=true;update();
    return load();
  }
  const api={mount};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  else root.VeylaneNewsletter=api;
})(typeof globalThis!=='undefined'?globalThis:this);
