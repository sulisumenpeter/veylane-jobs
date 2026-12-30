// Category labels also appear in bookmarkable search URLs.
const fields={
 'AI Engineering':'code-xml',
 'Workflow Automation':'workflow',
 'Customer Success Engineer':'headset',
 'Virtual Assistant':'headset',
 'Executive Assistant':'calendar-check',
 'Social Media Manager':'megaphone',
 'Machine Learning':'brain-circuit',
 'AI Research':'microscope',
 'AI Product & Operations':'panels-top-left',
 'AI Annotation':'tag',
 'AI Training & Evaluation':'clipboard-check',
 'AI Voice Training':'audio-lines',
 'Data Entry':'keyboard'
}
const roleAliases=[
 [/\b(?:customer[ -]success[ -]+(?:technical[ -]+|solutions?[ -]+)?engineer(?:s|ing)?|cse)\b/i,'Customer Success Engineer'],
 [/\b(?:ai |data )?(?:annotations?|annotators?|labell?ing|labell?ers?)\b/i,'AI Annotation'],
 [/\b(?:ai )?voice (?:training|trainers?)\b/i,'AI Voice Training'],
 [/\b(?:ai training(?: & evaluation)?|ai trainers?|ai evaluators?)\b/i,'AI Training & Evaluation'],
 [/\bdata[ -]entry\b/i,'Data Entry'],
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
 const terms=text.replace(/\bgeneralists?\b/g,'generalist').trim().split(/\s+/)
 const legacy=['Virtual Assistant','Executive Assistant','Social Media Manager']
 return job=>{
  const title=job.title.toLowerCase()
  if(!requirements.every(role=>job.category===role||(legacy.includes(role)&&title.includes(role.toLowerCase()))))return false
  return terms.every(t=>{
   if(t==='generalist')return /\bgeneralist\b/.test(title)
   if(t==='ai')return job.category.startsWith('AI ')||job.category==='Machine Learning'||/\b(?:ai|genai)\b/.test(title)
   return job.index.includes(t)
  })
 }
}
