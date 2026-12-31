const test = require('node:test')
const assert = require('node:assert/strict')
const vm = require('node:vm')
const fs = require('node:fs')

test('real header and booking-dialog code preserve email, no floating or external chat contact', () => {
  const captures = {}
  const clickTarget = {}
  const context = {
    URLSearchParams,
    location:{pathname:'/',search:'',hash:''},
    icon:name => '<svg aria-label="'+name+'"></svg>',
    modal:html=>{captures.modal=html},
    window:{addEventListener(){}},
    document:{
      currentScript:{insertAdjacentHTML:(position,html)=>{captures.header=html}},
      getElementById:()=>({classList:{remove(){},contains(){return false}},setAttribute(){},focus(){}}),
      addEventListener:(name,callback)=>{if(name==='DOMContentLoaded')captures.onLoad=callback},
      querySelectorAll:()=>[],
      querySelector:selector=>selector==='.siteFooter'?
        {insertAdjacentHTML:(position,html)=>{captures.footer=html}}:clickTarget
    }
  }
  vm.runInNewContext(fs.readFileSync('public/header.js','utf8'),context)
  captures.onLoad()
  clickTarget.onclick()
  assert.match(captures.header,/Book a 1:1/)
  assert.match(captures.footer,/Email Peter/)
  assert.match(captures.modal,/mailto:sulisumenpeter\.tech@gmail\.com/)
  assert.match(captures.modal,/Preferred/)
  for (const html of [captures.header,captures.footer,captures.modal]) {
    assert.doesNotMatch(html,/whats[\s_-]*app|wa\.me|2347032779814/i)
  }
})

test('career enquiry creates only the email action with subject and details', () => {
  const source=fs.readFileSync('public/career-services.js','utf8')
  const contacts=source.slice(source.indexOf('function contacts('),source.indexOf('function addActions('))
  const ctx = {career:{email:'sulisumenpeter.tech@gmail.com'}, element:()=>({children:[],append(...children){this.children.push(...children)}}),
    link:(label,href,title)=>({label,href,title})}
  const group=vm.runInNewContext(contacts+'\ncontacts("CV review")',ctx)
  assert.equal(group.children.length,1)
  assert.equal(group.children[0].label,'Email')
  assert.match(group.children[0].href,/^mailto:sulisumenpeter\.tech@gmail\.com/)
  assert.match(decodeURIComponent(group.children[0].href),/RolesAhead — CV review/)
})
