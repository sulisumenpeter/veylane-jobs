import tempfile,traceback
import json,time,re,html,urllib.request,datetime,threading,os
from concurrent.futures import ThreadPoolExecutor
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path

os.chdir(Path(__file__).parent)
feeds={}
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'VeylaneJobs/1.0'}),timeout=90 if 'jobgether' in url else 25) as response:
        body=response.read().decode()
        return json.loads(body) if body.lstrip().startswith(('{','[')) else body
def date(s):
    return int(datetime.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()) if s else 0

HOUR=3600
STALE_LIMIT=24*HOUR

def deadline(raw):
    """Use source timestamps. Date-only deadlines include the entire UTC day."""
    if raw.get('isListed') is False or raw.get('closed') is True or raw.get('expired') is True or str(raw.get('status','')).lower() in ('closed','expired','filled','archived','unpublished'):
        return 1
    for k in ('application_deadline','applicationDeadline','expiresAt','expires_at','validThrough','closingDate','closing_date','expirationDate','expires_on'):
        value=raw.get(k)
        if not value:continue
        try:
            if isinstance(value,(int,float)) or str(value).isdigit():
                n=int(value)
                return n//1000 if n>10**11 else n
            moment=datetime.datetime.fromisoformat(value.replace('Z','+00:00'))
            if not moment.tzinfo:moment=moment.replace(tzinfo=datetime.timezone.utc)
            return int(moment.timestamp())+(86400 if len(value)==10 else 0)
        except (ValueError,TypeError,AttributeError,OverflowError):
            continue
    return 0

def job(title,company,url,location,posted,kind='',mode='',pay='',description='',logo='',expires=0):
    return dict(expires=expires,title=html.unescape(title.strip()),company=company,url=url,location=location or 'Location unspecified',posted=posted,kind=kind,mode=mode or ('Remote' if 'remote' in location.lower() else 'Hybrid' if 'hybrid' in location.lower() else ''),pay=pay or '',description=description.strip(),logo=logo)

companies={'openai':'OpenAI','n8n':'n8n','cohere':'Cohere','elevenlabs':'ElevenLabs','ramp':'Ramp','perplexity':'Perplexity','zapier':'Zapier'}
def ashby(key,name):
    for j in get('https://api.ashbyhq.com/posting-api/job-board/'+key+'?includeCompensation=true')['jobs']:
        if j.get('isListed') is False: continue
        pay=(j.get('compensation') or {}).get('compensationTierSummary') or ''
        yield job(j['title'],name,j['jobUrl'],j['location'],date(j['publishedAt']),{'FullTime':'Full-time','PartTime':'Part-time','Intern':'Internship'}.get(j['employmentType'],j['employmentType']),{'OnSite':'On-site'}.get(j.get('workplaceType'),j.get('workplaceType')),pay.split('•')[0].strip(),j.get('descriptionPlain') or '',key,expires=deadline(j))
for key,name in companies.items():feeds[name]=lambda k=key,n=name:ashby(k,n)
african=re.compile(r"\b(?:Africa|Algeria|Angola|Benin|Botswana|Burkina Faso|Burundi|Cabo Verde|Cape Verde|Cameroon|Central African Republic|Chad|Comoros|Congo|Côte d.Ivoire|Ivory Coast|Djibouti|Egypt|Equatorial Guinea|Eritrea|Eswatini|Ethiopia|Gabon|Gambia|Ghana|Guinea|Kenya|Lesotho|Liberia|Libya|Madagascar|Malawi|Mali|Mauritania|Mauritius|Morocco|Mozambique|Namibia|Niger|Nigeria|Rwanda|São Tomé|Senegal|Seychelles|Sierra Leone|Somalia|Sudan|Tanzania|Togo|Tunisia|Uganda|Zambia|Zimbabwe|Lagos|Nairobi|Cape Town|Johannesburg|Accra|Cairo|Kampala|Kigali|Casablanca)\b",re.I)
def greenhouse(key,name):
    query='?content=true' if key in ('anthropic','canonical') else ''
    for j in get('https://boards-api.greenhouse.io/v1/boards/'+key+'/jobs'+query)['jobs']:
        body=html.unescape(re.sub('<[^>]*>',' ',html.unescape(j.get('content') or '')))
        yield job(j['title'],name,j['absolute_url'],j['location']['name'],date(j['first_published']),description=re.sub(r'\s+',' ',body),logo=key.replace('scaleai','scale'),expires=deadline(j))
feeds['Canonical']=lambda:greenhouse('canonical','Canonical')
def workable(slug,name):
    for j in get('https://apply.workable.com/api/v1/widget/accounts/'+slug)['jobs']:
        if not african.search(j.get('country') or '') and not support_role(j['title']):continue
        loc=', '.join(filter(None,[j.get('city'),j['country']]))
        yield job(j['title'],name,j['url'],loc,date(j['published_on']),j['employment_type'] or '','Remote' if j['telecommuting'] else '',expires=deadline(j))
feeds['Pavago']=lambda:workable('pavago','Pavago')
feeds['JobRack']=lambda:workable('jobrack','JobRack')
def jobgether():
    for j in get('https://api.lever.co/v0/postings/jobgether?mode=json'):
        loc=j['categories'].get('location') or ''
        if not african.search(loc) and not support_role(j['text']):continue
        yield job(j['text'],'Jobgether',j['hostedUrl'],loc,j['createdAt']//1000,j['categories'].get('commitment',''),j.get('workplaceType','').capitalize(),description=j.get('descriptionPlain') or '',expires=deadline(j))
feeds['Jobgether']=jobgether

def eligibility(j):
    text=' '.join(j['description'].split())
    offer=re.search(r"\b(?:we (?:do |can |will )?sponsor (?:work )?visas|we (?:offer|provide) (?:work )?visa sponsorship|visa sponsorship (?:is )?available)\b[^.]{0,150}\.",text,re.I)
    negative=re.search(r"(?:cannot|can.t|do not|unable to|will not|not eligible for|without|no) (?:provide |offer |require |requiring )?(?:visa |immigration )?sponsor|visa sponsorship (?:is )?not",text,re.I)
    j['sponsor']=offer[0] if offer and not negative else ''
    loc=j['location']
    if african.search(loc):j['region']='Africa'
    elif j['source']=='Canonical' and re.search('EMEA|Worldwide',loc):j['region']='Regional'
    elif j['source']=='n8n Community' and 'anywhere in the world' in j['title'].lower():j['region']='Worldwide'
    else:j['region']=''
    j['description']=j['description'][:4500]
feeds['Anthropic']=lambda:greenhouse('anthropic','Anthropic')
feeds['Scale AI']=lambda:greenhouse('scaleai','Scale AI')

feeds['Workato']=lambda:greenhouse('workato','Workato')
def yc():
    page=get('https://www.ycombinator.com/jobs/role/machine-learning-engineer')
    for j in json.loads(html.unescape(re.search('data-page="([^"]+)',page)[1]))['props']['jobPostings']:
        age=re.search(r'(\d+) (hour|day|week|month|year|minute)',j['createdAt'])
        ts=int(time.time())-int(age[1])*dict(hour=3600,day=86400,week=604800,month=2592000,year=31536000,minute=60)[age[2]] if age else 0
        yield job(j['title'],j['companyName'],'https://www.ycombinator.com'+j['url'],j['location'],ts,j['type'],pay=j['salaryRange'],description=j['companyOneLiner']+'\n\n'+', '.join(j['skills']),expires=deadline(j))
feeds['Y Combinator']=yc
def arbeit():
    for j in get('https://www.arbeitnow.com/api/job-board-api')['data']:
        yield job(j['title'],j['company_name'],j['url'],j['location'],j['created_at'],mode='Remote' if j['remote'] else '',description=html.unescape(re.sub('<[^>]*>',' ',j['description'])),expires=deadline(j))
feeds['Arbeitnow']=arbeit
def remote():
    for j in get('https://remoteok.com/api')[1:]:
        yield job(j['position'],j['company'],j['url'],j['location'] or 'Worldwide',int(j['epoch']),mode='Remote',description=html.unescape(re.sub('<[^>]*>',' ',j['description'])),expires=deadline(j))
feeds['Remote OK']=remote
from email.utils import parsedate_to_datetime
import xml.etree.ElementTree as ET
def community(name,slug,logo):
    root=ET.fromstring(get('https://community.'+slug+'.rss'))
    for item in root.findall('.//item'):
        title=html.unescape(item.findtext('title'))
        text=html.unescape(re.sub(r'<[^>]*>',' ',item.findtext('description') or ''))
        if not re.search(r'\bhiring\b|looking to hire|specialist needed|looking for an? (?:n8n|automation|make.com) (?:expert|developer|engineer)',title,re.I): continue
        if re.search(r'for hire|unpaid|commission|closed|playwright|\bfilled\b|no longer hiring',title+' '+text[:300],re.I):continue
        stamp=int(parsedate_to_datetime(item.findtext('pubDate')).timestamp())
        if time.time()-stamp>45*86400:continue
        kind=next((k for k in ['Part-time','Full-time','Freelance','Contract','Fixed price'] if k.lower() in title.lower()),'')
        yield job(re.sub(r'^\[?hiring\]?[: \-]*','',title,flags=re.I),name,item.findtext('link'),'Worldwide' if 'anywhere in the world' in title.lower() else 'See posting',stamp,kind,'Remote' if 'remote' in title.lower() else '',description='Community posting. Verify the client and terms before sharing personal details.\n\n'+text.strip(),logo=logo,expires=stamp+45*86400)
feeds['n8n Community']=lambda:community('n8n Community','n8n.io/c/jobs/13','n8n')
feeds['Make Community']=lambda:community('Make Community','make.com/c/hire-a-pro/50','make')
support_rules=[
 ('Virtual Assistant',r'\bvirtual (?:administrative |personal |executive |office |admin )?assistants?\b'),
 ('Executive Assistant',r'\bexecutive (?:administrative |personal |admin )?assistants?\b|\bexecutive business partner\b'),
 ('Social Media Manager',r'\bsocial media(?: [\w&/,-]+){0,4} (?:managers?|lead)\b|\b(?:manager|head|director)[, ]+(?:of )?social media\b')]
def support_role(title):
    return any(re.search(pattern,title,re.I) for _,pattern in support_rules)
rules=support_rules+[
('Workflow Automation',r'\brpa\b|robotic process automation|\bn8n\b|\bzapier\b|make\.com|workato|power automate|uipath|agentic workflows?|(?:business|process|operations|marketing|sales|gtm|crm|finance|revops|support|hr|workflow|ai|talent|revenue).*automat|automat.*(?:crm|workflow|business process|operations|google review)|integrations? (?:architect|engineer).*(?:enterprise systems|gtm systems)|workday integrations? engineer'),
('Machine Learning',r'machine learning|\bml\b|mlops|deep learning|computer vision|\bnlp\b|reinforcement learning'),
('AI Research',r'research (engineer|scientist|lead)|ai research|alignment research'),
('AI Engineering',r'\b(ai|genai|llms?|agentic|artificial intelligence|generative ai|prompt engineer|model training|model inference)\b')]
def collect(name):
    jobs=[]
    try:
        for j in feeds[name]():
            t=j['title'].lower()
            if re.search(r"robotics?|industrial|factory automation|manufacturing|plc\b|mechatronic|autonomous driving|self.driving|test automation|automation test|selenium|warehouse automation|hardware automation|controls engineer",t.replace("robotic process automation","")):continue
            if re.search(r"sales development representative|account director|recruiter|sales manager|senior counsel|supply chain|cost management",t):continue
            if re.search(r'\b(?:role|position|job|vacancy) (?:is |has been )?(?:closed|filled|expired)\b|\bno longer accepting applications\b|^\[(?:closed|filled|expired)\]',t):continue
            if not j['url'].startswith('https://') or j['posted']>time.time()+86400:continue
            for cat,pattern in rules:
                if cat=='AI Research' and name not in ['OpenAI','Cohere','Anthropic','Scale AI','Perplexity','ElevenLabs','Cursor'] and 'ai' not in t:continue
                if re.search(pattern,t) or (cat=='Workflow Automation' and name.endswith(' Community') and re.search(r'auto(mation|mated)|n8n|workflow|make \+',t)):
                    if cat=='AI Engineering' and not re.search('engineer|develop|scientist|architect|programmer|technician',t):cat='AI Product & Operations'
                    j.update(category=cat,source=name)
                    eligibility(j)
                    jobs.append(j)
                    break
        print(name,len(jobs),flush=True)
        return jobs
    except Exception as e:
        print(name,e,flush=True)
cache=Path('public/jobs.json')
def snapshot():
    return json.loads(cache.read_text()) if cache.exists() else {'updated':0,'jobs':[],'sources':{}}

def publish(data):
    # Readers see either complete version, even during a manual refresh.
    with tempfile.NamedTemporaryFile('w',dir=cache.parent.parent,delete=False) as f:
        json.dump(data,f,ensure_ascii=False)
    os.replace(f.name,cache)

def prune(data,now):
    active=[]
    for source in data['sources'].values():source['count']=0
    for j in data['jobs']:
        source=data['sources'][j['source']]
        if j.get('expires') and j['expires']<=now:continue
        if now-source['last']>=STALE_LIMIT:continue
        source['count']+=1
        active.append(j)
    changed=len(active)!=len(data['jobs'])
    data['jobs']=active
    return changed

def build_feed(old):
    data=dict(jobs=[],sources={})
    seen=set()
    with ThreadPoolExecutor(6) as pool:
        for name,batch in zip(feeds,pool.map(collect,feeds)):
            ok=batch is not None
            now=int(time.time())
            last=now if ok else old['sources'].get(name,{}).get('last',0)
            data['sources'][name]=dict(ok=ok,last=last,count=0)
            if not ok:
                if now-last>=STALE_LIMIT:continue
                batch=[j for j in old['jobs'] if j['source']==name]
            for j in batch:
                if j.get('expires') and j['expires']<=now:continue
                key=tuple(re.sub(r'\W','',j[k].lower()) for k in ('title','company','location'))
                if key in seen or j['url'] in seen:continue
                seen.update((key,j['url']))
                data['jobs'].append(j)
    data['updated']=int(time.time())
    prune(data,data['updated'])
    return data

def sync():
    publish(build_feed(snapshot()))

def loop():
    while True:
        try:
            data=snapshot()
            now=time.time()
            if now-data['updated']>=HOUR:
                sync()
            elif prune(data,now):
                publish(data)
        except Exception:
            traceback.print_exc()
        time.sleep(60)
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw):super().__init__(*a,directory='public',**kw)
    def do_GET(self):
        if self.path=='/api/jobs':self.path='/jobs.json'
        if self.path=='/download.zip':
            import zipfile,io
            buf=io.BytesIO()
            with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
                for f in [Path('server.py'),Path('README.md'),*Path('public').rglob('*')]:
                    if f.is_file():z.write(f,'veylane-jobs/'+str(f))
            self.send_response(200)
            self.send_header('Content-Type','application/zip')
            self.send_header('Content-Disposition','attachment; filename="Veylane-Jobs.zip"')
            self.end_headers()
            self.wfile.write(buf.getvalue())
            return
        super().do_GET()
    def end_headers(self):
        self.send_header('Cache-Control','no-cache')
        super().end_headers()
if __name__=='__main__':
    import sys
    if '--sync' in sys.argv or not cache.exists():sync()
    if '--sync' not in sys.argv:
        threading.Thread(target=loop,daemon=True).start()
        ThreadingHTTPServer(('0.0.0.0',int(os.getenv('PORT','3000'))),Handler).serve_forever()
