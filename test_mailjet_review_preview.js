// Execute the real, generated review script with a minimal DOM and the checked-in
// actual board snapshot. No browser/network or provider APIs are used.
const assert = require('node:assert/strict');
const { test } = require('node:test');
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const vm = require('node:vm');
const { execFileSync } = require('node:child_process');

function element(tag, value='') {
  return {
    tag, value, textContent:'', children:[], events:{},
    append(node){ this.children.push(node); },
    replaceChildren(){ this.children=[]; },
    addEventListener(event, handler){ this.events[event]=handler; },
  };
}
function runPreview(feed, now, script) {
  const category = element('select','All categories'), market = element('select','All regions');
  const status = element('p'), cards = element('div');
  const nodes = {'nl-category':category, 'nl-market':market,'nl-preview-status':status,'nl-jobs':cards};
  const fields = Object.fromEntries([
    'AI Engineering','Workflow Automation','Customer Success Engineer','Virtual Assistant',
    'Executive Assistant','Social Media Manager','Machine Learning','AI Research',
    'AI Product & Operations','AI Annotation','AI Training & Evaluation','AI Voice Training','Data Entry',
  ].map(x=>[x,'icon']));
  let accept,unavailable;
  const ctx = {
    document:{getElementById:id=>nodes[id],createElement:element,body:{classList:{toggle(){}}}},
    URL, localStorage:{}, fields,
    Date:{now:()=>now*1000},
    watchFeed:(yes,no)=>{ accept=yes; unavailable=no; },
  };
  vm.runInNewContext(script, ctx, {filename:'generated-review/newsletter.js'});
  accept(feed);
  return {category,market,status,cards,unavailable,accept};
}

test('generated private review preserves true daily preview and filters without a subscription form',()=>{
  const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'rolesahead-mailjet-test-'));
  try {
    const artifact=path.join(tmp,'firebase-dist-mailjet-review');
    execFileSync('python',['prepare_firebase.py','--out',artifact,'--mailjet-review']);
    const script=fs.readFileSync(path.join(artifact,'newsletter.js'),'utf8');
    const feed=JSON.parse(fs.readFileSync(path.join(artifact,'jobs.json'),'utf8'));
    const now=feed.updated+1;
    const preview=runPreview(feed, now, script);
    assert.equal(preview.category.children.length,13);
    assert.equal(preview.cards.children.length,12);
    assert.match(preview.status.textContent,/Showing up to 12 recent roles/);
    const card = preview.cards.children[0];
    const selected=feed.jobs.find(j=>j.url===card.children[3].href);
    assert(selected && selected.markets.length);
    preview.category.value=selected.category;
    preview.market.value=selected.markets[0];
    preview.category.events.change();
    preview.market.events.change();
    assert(preview.cards.children.length>0);
    assert(preview.cards.children.every(c=>feed.jobs.some(j=>j.url===c.children[3].href&&
      j.category===selected.category&&j.markets.includes(selected.markets[0]))));
    preview.category.value='No such category';
    preview.category.events.change();
    assert.equal(preview.cards.children.length,0);
    assert.match(preview.status.textContent,/No listings posted/);
    const stale=runPreview(feed, feed.updated+86400, script);
    assert.equal(stale.cards.children.length,0);
    assert.match(stale.status.textContent,/No recent feed available/);
    stale.unavailable();
    assert.match(stale.status.textContent,/temporarily unavailable/);
    assert(!script.includes('VeylaneNewsletter.mount'));
    assert(!script.includes('form.elements'));
  } finally {fs.rmSync(tmp,{recursive:true,force:true});}
});
