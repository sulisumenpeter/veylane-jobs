const{test}=require('node:test'),assert=require('node:assert/strict');
const{mount}=require('./public/newsletter-signup.js');
function fixture(config,postResponse){
 const callbacks={},calls=[],scripts=[];
 const control=(props={})=>({...props,addEventListener(name,cb){this[name]=cb}});
 const email=control({value:'sample@example.invalid'}),consent=control({checked:false}),submit=control({}),status=control({textContent:''});
 const category=control({value:'All categories'}),market=control({value:'Africa'});
 const form=control({elements:{website:{value:''}},reportValidity:()=>true});
 global.turnstile={render:(el,c)=>{Object.assign(callbacks,c);return 1},reset:()=>{}};
 const deps={document:{createElement:()=>({}),head:{append:s=>scripts.push(s)}},fetcher:async(url,args)=>{
   calls.push({url,args});return args.method==='POST'?{status:postResponse?.status||202,json:async()=>postResponse?.body||{status:'confirmation_requested',message:'Check your inbox for a confirmation link.'}}:{ok:true,json:async()=>config};
 }};
 return{form,email,consent,submit,status,category,market,challenge:{},deps,calls,scripts,callbacks,ev:{preventDefault(){}}}
}
const configured={available:true,sitekey:'test-public',action:'newsletter_signup',message:'Confirm your email.'};
test('unconfigured homepage fails closed without anti-spam load or POST',async()=>{
 const f=fixture({available:false,message:'Email alerts are not connected yet.'});
 await mount(f,f.deps);assert.equal(f.email.disabled,true);assert.equal(f.submit.disabled,true);
 f.consent.checked=true;f.consent.change();await f.form.submit(f.ev);
 assert.equal(f.calls.length,1);assert.equal(f.scripts.length,0);assert.match(f.status.textContent,/not connected/);
});
test('configured form loads challenge only after explicit consent, requires token, sends chosen options',async()=>{
 const f=fixture(configured);await mount(f,f.deps);
 assert.equal(f.email.disabled,false);assert.equal(f.submit.disabled,true);assert.equal(f.scripts.length,0);
 await f.form.submit(f.ev);assert.equal(f.calls.length,1);
 f.consent.checked=true;f.consent.change();assert.equal(f.scripts.length,1);f.scripts[0].onload();
 assert.equal(f.submit.disabled,true);f.callbacks.callback('token');assert.equal(f.submit.disabled,false);
 await f.form.submit(f.ev);
 assert.equal(f.calls.length,2);assert.deepEqual(JSON.parse(f.calls[1].args.body),{email:'sample@example.invalid',category:'All categories',market:'Africa',consent:true,website:'',challenge:'token'});
 assert.equal(f.email.value,'');assert.equal(f.consent.checked,false);assert.equal(f.submit.disabled,true);assert.match(f.status.textContent,/confirmation link/);
});
test('failure preserves typed address and never claims confirmed subscription',async()=>{
 const f=fixture(configured,{status:503,body:{message:'Could not request confirmation.'}});
 await mount(f,f.deps);f.consent.checked=true;f.consent.change();f.scripts[0].onload();f.callbacks.callback('token');
 await f.form.submit(f.ev);assert.equal(f.email.value,'sample@example.invalid');assert.equal(f.submit.disabled,true);assert.match(f.status.textContent,/Could not/);
});
test('expired verification cannot submit',async()=>{
 const f=fixture(configured);await mount(f,f.deps);
 f.consent.checked=true;f.consent.change();f.scripts[0].onload();f.callbacks.callback('token');f.callbacks['expired-callback']();
 await f.form.submit(f.ev);assert.equal(f.calls.length,1);assert.equal(f.submit.disabled,true);
});
