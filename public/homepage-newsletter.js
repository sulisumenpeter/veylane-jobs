(function(){
 'use strict';
 const byId=id=>document.getElementById(id);
 const form=byId('home-newsletter-form'),category=byId('home-nl-category');
 if(!form)return;
 for(const name of Object.keys(fields)){
  const option=document.createElement('option');option.textContent=name;category.append(option);
 }
 VeylaneNewsletter.mount({form,category,market:byId('home-nl-market'),email:byId('home-nl-email'),
  consent:form.elements.consent,submit:byId('home-nl-submit'),status:byId('home-nl-status'),challenge:byId('home-nl-challenge')});
})();
