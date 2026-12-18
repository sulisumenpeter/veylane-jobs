// Category labels also appear in bookmarkable search URLs.
const fields={
 'AI Engineering':'code-xml',
 'Workflow Automation':'workflow',
 'Virtual Assistant':'headset',
 'Executive Assistant':'calendar-check',
 'Social Media Manager':'megaphone',
 'Machine Learning':'brain-circuit',
 'AI Research':'microscope',
 'AI Product & Operations':'panels-top-left'
}
const roleAliases=[
 [/\b(?:virtual assistants?|vas?)\b/i,'Virtual Assistant'],
 [/\b(?:executive assistants?|eas?)\b/i,'Executive Assistant'],
 [/\b(?:social media managers?|smm)\b/i,'Social Media Manager']
]
function matchesSearch(query){
 let text=query.toLowerCase()
 const requirements=[]
 for(const [pattern,category] of roleAliases){
  if(pattern.test(text)){
   requirements.push(category)
   text=text.replace(pattern,'')
  }
 }
 const terms=text.trim().split(/\s+/)
 return job=>requirements.every(role=>job.category===role||job.title.toLowerCase().includes(role.toLowerCase()))&&terms.every(t=>t==='ai'?(job.category.startsWith('AI ')||job.category==='Machine Learning'||/\b(?:ai|genai)\b/i.test(job.title)):job.index.includes(t))
}
