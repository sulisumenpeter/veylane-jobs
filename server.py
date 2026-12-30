import tempfile,traceback
import json,time,re,html,urllib.request,datetime,threading,os
from concurrent.futures import ThreadPoolExecutor
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from trust import evidence

os.chdir(Path(__file__).parent)
feeds={}
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'VeylaneJobs/1.0'}),timeout=90 if 'jobgether' in url else 5 if 'myjobmag.' in url else 12 if 'himalayas.app' in url or 'jobs.workable.com' in url else 25) as response:
        body=response.read().decode()
        return json.loads(body) if body.lstrip().startswith(('{','[')) else body
def date(s):
    return int(datetime.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()) if s else 0

HOUR=3600
STALE_LIMIT=24*HOUR
MAX_AGE=30*24*HOUR

def current(j,now):
    posted=j.get("posted") or 0
    return posted>0 and now-MAX_AGE<posted<=now and (not j.get("expires") or j["expires"]>now)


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

companies={'supabase':'Supabase','openai':'OpenAI','n8n':'n8n','cohere':'Cohere','elevenlabs':'ElevenLabs','ramp':'Ramp','perplexity':'Perplexity','zapier':'Zapier'}
def ashby(key,name,only_cse=False):
    for j in get('https://api.ashbyhq.com/posting-api/job-board/'+key+'?includeCompensation=true')['jobs']:
        if j.get('isListed') is False or (only_cse and not customer_success(j['title'])): continue
        locations=[j['location']]
        if customer_success(j['title']):
            locations.extend(x.get('location') for x in j.get('secondaryLocations') or [] if isinstance(x,dict))
        location=' / '.join(dict.fromkeys(filter(None,locations)))
        pay=(j.get('compensation') or {}).get('compensationTierSummary') or ''
        yield job(j['title'],name,j['jobUrl'],location,date(j['publishedAt']),{'FullTime':'Full-time','PartTime':'Part-time','Intern':'Internship'}.get(j['employmentType'],j['employmentType']),{'OnSite':'On-site'}.get(j.get('workplaceType'),j.get('workplaceType')),pay.split('•')[0].strip(),j.get('descriptionPlain') or '',key if key in companies else '',expires=deadline(j))
for key,name in companies.items():feeds[name]=lambda k=key,n=name:ashby(k,n)
african=re.compile(r"\b(?:Africa|Algeria|Angola|Benin|Botswana|Burkina Faso|Burundi|Cabo Verde|Cape Verde|Cameroon|Central African Republic|Chad|Comoros|Congo|Côte d.Ivoire|Ivory Coast|Djibouti|Egypt|Equatorial Guinea|Eritrea|Eswatini|Ethiopia|Gabon|Gambia|Ghana|Guinea|Kenya|Lesotho|Liberia|Libya|Madagascar|Malawi|Mali|Mauritania|Mauritius|Morocco|Mozambique|Namibia|Niger|Nigeria|Rwanda|São Tomé|Senegal|Seychelles|Sierra Leone|Somalia|Sudan|Tanzania|Togo|Tunisia|Uganda|Zambia|Zimbabwe|Lagos|Nairobi|Cape Town|Johannesburg|Accra|Cairo|Kampala|Kigali|Casablanca)\b",re.I)
def greenhouse(key,name):
    query='?content=true' if key in ('anthropic','canonical') else ''
    for j in get('https://boards-api.greenhouse.io/v1/boards/'+key+'/jobs'+query)['jobs']:
        body=html.unescape(re.sub('<[^>]*>',' ',html.unescape(j.get('content') or '')))
        yield job(j['title'],name,j['absolute_url'],j['location']['name'],date(j['first_published']),description=re.sub(r'\s+',' ',body),logo=key.replace('scaleai','scale') if key not in employers else '',expires=deadline(j))
feeds['Canonical']=lambda:greenhouse('canonical','Canonical')
def workable(slug,name):
    for j in get('https://apply.workable.com/api/v1/widget/accounts/'+slug)['jobs']:
        if slug=='chemin':
            if not j.get('telecommuting') or not task_category(j['title'],''):continue
        elif not african.search(j.get('country') or '') and not support_role(j['title']):continue
        loc=', '.join(filter(None,[j.get('city'),j['country']]))
        yield job(j['title'],name,j['url'],loc,date(j['published_on']),j['employment_type'] or '','Remote' if j['telecommuting'] else '',expires=deadline(j))
feeds['Pavago']=lambda:workable('pavago','Pavago')
feeds['JobRack']=lambda:workable('jobrack','JobRack')
def jobgether():
    for j in get('https://api.lever.co/v0/postings/jobgether?mode=json'):
        loc=j['categories'].get('location') or ''
        if not loc and not support_role(j['text']):continue
        yield job(j['text'],'Jobgether',j['hostedUrl'],loc,j['createdAt']//1000,j['categories'].get('commitment',''),j.get('workplaceType','').capitalize(),description=j.get('descriptionPlain') or '',expires=deadline(j))
feeds['Jobgether']=jobgether

from urllib.parse import quote

def clean_body(raw):
    return ' '.join(html.unescape(re.sub('<[^>]*>', ' ', raw or '')).split())

global_statement=re.compile(r'\b(?:global \(remote\)(?=\s|$)|remote, from anywhere|open worldwide|location\s*:\s*(?:remote\s*[-–—|,]\s*)?(?:worldwide|global)|work from anywhere(?: in the world)?|anywhere in the world|anywhere in Africa)(?!\w)',re.I)
restricted=re.compile(
    r'\b(?:excluding|except|excludes?|ineligible|not available in|not open to|not eligible|only in|travel and work from anywhere|work from anywhere for|work from anywhere up to|restricted to|only (?:available|open|hiring|hire|accepting|applicants|candidates|residents|people)|'
    r'(?:must|need to|required to|should) (?:be )?(?:based|located|reside|live|work|authorized)|'
    r'(?:based|reside|located|authorized to work|eligible to work|right to work) in|'
    r'(?:cannot|can.t|do not|unable to) (?:hire|employ|accept)|'
    r'(?:US[A]?|UK|EU|Canada|India|Europe|Americas|EMEA|APAC|Africa) only|'
    r'(?:remote|location)\s*[:|–—-]\s*(?:Americas|Europe|USA?|United States|United Kingdom|EU|Canada|India|UK|LATAM|EMEA|APAC)|'
    r'(?:limited|subject) to (?:local|country|geographic)|time ?zone restrictions?)\b',re.I)

def listing_expiry(expiry,body):
    """Prefer an earlier employer deadline over the board's automatic expiry."""
    if re.search(r'\b(?:this (?:job|role|vacancy|position) (?:is |has )?(?:expired|closed|filled)|we are no longer accepting applications|applications (?:are )?closed)\b',body,re.I):
        return 1
    dates=re.findall(
        r'\b(?:deadline(?: to apply)?|closing date)\s*:\s*'
        r'(\d{4}-\d{2}-\d{2}|(?:\d{1,2}(?:st|nd|rd|th)? [a-z]+|[a-z]+ \d{1,2}(?:st|nd|rd|th)?)[, ]+\d{4})\b',
        body,re.I)
    for value in dates:
        value=re.sub(r'(?<=\d)(?:st|nd|rd|th)\b','',value,flags=re.I)
        value=' '.join(value.replace(',',' ').split())
        for fmt in ('%Y-%m-%d','%d %B %Y','%B %d %Y','%d %b %Y','%b %d %Y'):
            try:
                day=datetime.datetime.strptime(value,fmt).date()
            except ValueError:continue
            end=deadline({'closingDate':day.isoformat()})
            expiry=min(expiry or end,end)
            break
    return expiry

def search_pages(urls):
    def search(url):
        try:return get(url)['jobs']
        except (OSError,ValueError,KeyError) as error:
            print('Search unavailable',url,error,flush=True)
    with ThreadPoolExecutor(3) as pool:
        pages=list(pool.map(search,urls))
    if not any(page is not None for page in pages):raise ValueError('No search responses')
    for page in pages:
        yield from page or []

def workable_search():
    # Keep the request budget within the search service's observed limit.
    terms=['virtual assistant','executive assistant','social media manager','workflow automation',
           'data entry','AI trainer','AI engineer','machine learning','automation specialist',
           'AI specialist','AI researcher','n8n','customer success engineer']
    for row in search_pages(['https://jobs.workable.com/api/v1/jobs?query='+quote(term) for term in terms]):
        if row.get('state')!='published':continue
        places=[loc for loc in row.get('locations') or [] if loc!='TELECOMMUTE']
        body=clean_body(' '.join(row.get(k) or '' for k in ('description','requirementsSection','benefitsSection')))
        yield job(row['title'],row['company']['title'],row['url'],' / '.join(places),date(row['created']),
                  row.get('employmentType') or '',(row.get('workplace') or '').capitalize(),
                  description=body,expires=deadline(row))
feeds['Workable']=workable_search

# Task-based categories require an explicit remote role, even if the title also
# matches a wider AI category. Keep country restrictions separate from work mode.
task_rules=[
 ('AI Voice Training',r'\b(?:voice (?:ai evaluator|actor|acting|training|record(?:er|ing)|data|evaluation|contributor)|audio (?:annotat\w*|transcri\w*|evaluat\w*|segment\w*|data collection)|speech (?:data collection|recording|annotation)|conversation recording|transcriptionist|transcriber)s?\b'),
 ('AI Annotation',r'\b(?:annotators?|annotation|(?:data|image|video|text) (?:labell?ing|labell?ers?|tagging))\b'),
 ('Data Entry',r'\b(?:data[ -]entry|data capture (?:clerk|operator)|data input (?:clerk|operator))\b'),
 ('AI Training & Evaluation',r'\b(?:(?:ai|llm|model) (?:training|trainers?|generalists?|tutors?|raters?|(?:language |safety |performance |chat |response |conversation )?evaluators?|evaluation (?:expert|specialist)|language specialists?|feedback)|(?:search|ads?) quality raters?|clinical ai evaluation|rlhf (?:raters?|trainers?))\b')]
task_categories={name for name,_ in task_rules}
task_flags=re.compile(
    r'\b(?:hybrid|on[ -]?site|in.person (?:training|attendance|recording|sessions?)|in.office|not (?:a |fully )?remote|'
    r'office.based|commut(?:e|ing) to|report to (?:the|our) office|(?:at|in) (?:a |an |our |the )?(?:client.approved |professional )?studio|'
    r'paper documents|registration fee|application fee|upfront (?:cost|fee|payment)|training fee|security deposit|'
    r'wire transfer|telegram|whatsapp|gift cards?|crypto payments?|unpaid|commission.only|guaranteed income|talent pool|future opportunities)\b',re.I)

def task_category(title,body):
    for name,pattern in task_rules:
        if re.search(pattern,title,re.I):return name
    if re.fullmatch(r'generalist(?: expert)?',title,re.I) and re.search(r'\b(?:ai|llm)\b',body,re.I):
        return 'AI Training & Evaluation'

def remote_task(j,source):
    description=j['description']
    title=j['title']
    if j['mode']!='Remote' or task_flags.search(' '.join((title,j['location'],description))):return False
    if source in ('RWS TrainAI','Volga Partners','Chemin','Workable'):
        return bool(j['location']!='Location unspecified' and j['url'].startswith(
            ('https://jobs.lever.co/rws/','https://apply.workable.com/','https://jobs.workable.com/')))
    if source in ('Himalayas','MoAIJobs','AIJobs.com'):
        return bool(j['url'].startswith(('https://himalayas.app/companies/','https://www.moaijobs.com/job/','https://www.aijobs.com/jobs/'))
                    and re.search(r'\b(?:remote|work from home|work from anywhere|anywhere in the world)\b',description,re.I))
    return False

def trainai():
    for row in get('https://api.lever.co/v0/postings/rws?mode=json'):
        if row.get('workplaceType')!='remote' or row['categories'].get('team')!='TrainAI':continue
        body=clean_body(' '.join([row.get('descriptionPlain') or '',row.get('additionalPlain') or '']+
                                 [part.get('content','') for part in row.get('lists',[])]))
        if not task_category(row['text'],body):continue
        location=', '.join(filter(None,[row['categories'].get('location'),row.get('country')]))
        yield job(row['text'],'RWS',row['hostedUrl'],location,row['createdAt']//1000,
                  row['categories'].get('commitment',''),'Remote',description=body,expires=deadline(row))
feeds['Chemin']=lambda:workable('chemin','Chemin')
feeds['RWS TrainAI']=trainai
feeds['Volga Partners']=lambda:workable('volga-partners','Volga Partners')

def task_listings():
    terms=['AI training generalist','AI voice training','AI annotation','voice recording','AI evaluator','audio transcription','search quality rater']
    base='https://himalayas.app/jobs/api/search?q='
    urls=[base+quote(term) for term in terms]
    urls.extend(base+quote(term)+'&country='+country for term in ('data entry','data annotation','generalist') for country in ('NG','KE','ZA'))
    for row in search_pages(urls):
        if row.get('companySlug') not in {'inv','micro1','mercor','outcess','basecodetech','welo-global','welocalize','telus-digital','apna','innodata','your-personal-ai'}:continue
        body=clean_body(row['description'])
        if not task_category(row['title'],body):continue
        places=row.get('locationRestrictions') or []
        loc=', '.join(places) if len(places)<=4 else f'{len(places)} eligible countries'
        j=job(row['title'],row['companyName'],row['applicationLink'],loc or 'Check hiring location',int(row['pubDate']),
              row.get('employmentType','').replace(' Time','-time'),'Remote',description=body,expires=int(row.get('expiryDate') or 0))
        if len(places)>4:j['countries']=places
        yield j

def himalayas():
    queries=['AI','machine learning','automation','social media manager','executive assistant','virtual assistant',
             'AI trainer','AI evaluator','AI engineer','AI developer','AI automation','n8n','workflow','LLM','AI rater','customer success engineer']
    urls=['https://himalayas.app/jobs/api/search?q='+quote(term)+'&worldwide=true' for term in queries]
    urls.extend(urls[0]+'&page='+str(page) for page in range(2,6))
    for row in search_pages(urls):
        zones=row.get('timezoneRestrictions')
        if row.get('locationRestrictions')!=[] or (zones and not set(range(-1,5)).issubset(zones)):continue
        body=clean_body(row['description'])
        match=global_statement.search(body)
        if not match:continue
        loc='Africa-wide' if 'africa' in match[0].lower() else 'Worldwide'
        j=job(row['title'],row['companyName'],row['applicationLink'],loc,int(row['pubDate']),row.get('employmentType','').replace(' Time','-time'),'Remote',description=body,expires=int(row.get("expiryDate") or 0))
        j['reachEvidence']=match[0]
        yield j
    yield from task_listings()
feeds['Himalayas']=himalayas

def regional_customer_success():
    # Separate regional lane: preserve the existing worldwide-only Himalayas
    # feed and all of its existing eligibility checks.
    base='https://himalayas.app/jobs/api/search?q='+quote('customer success engineer')
    for row in search_pages([base,base+'&country=NG',base+'&country=ZA',base+'&page=2']):
        if not customer_success(row['title']):continue
        places=row.get('locationRestrictions')
        if not isinstance(places,list) or not places:continue
        if any(not isinstance(p,str) for p in places):continue
        body=clean_body(row.get('description') or '')
        region=re.search(r'\b(?:EMEA|APAC|LATAM|Americas)\b',row['title'],re.I)
        loc=(region[0].upper()+' (check eligible countries)' if region and len(places)>4
             else ' / '.join(places) if len(places)<=4 else f'{len(places)} listed countries')
        j=job(row['title'],row['companyName'],row['applicationLink'],loc,int(row['pubDate']),
              row.get('employmentType','').replace(' Time','-time'),'Remote',description=body,
              expires=int(row.get('expiryDate') or 0))
        j['countries']=places
        # Explicit regional market labels remain the source's advertised
        # region, even if its long country list contains stray territories.
        if region and len(places)>4:j['market_location']=region[0].upper()
        yield j
feeds['Himalayas Regional CSE']=regional_customer_success

def weworkremotely():
    for row in ET.fromstring(get('https://weworkremotely.com/remote-jobs.rss')).findall('.//item'):
        if row.findtext('region')!='Anywhere in the World' or row.findtext('country') or row.findtext('state'):continue
        company,_,title=row.findtext('title').partition(':')
        if not title:continue
        end=row.findtext('expires_at')
        yield job(title,company,row.findtext('link'),'Anywhere in the World',int(parsedate_to_datetime(row.findtext('pubDate')).timestamp()),(row.findtext('type') or '').replace('-Time','-time'),'Remote',description=clean_body(row.findtext('description')),expires=int(parsedate_to_datetime(end).timestamp()) if end else 0)
feeds['We Work Remotely']=weworkremotely

# Geographic browsing uses advertised location fields, never employer headquarters,
# applicant nationality or mentions in a description. The market labels are
# discovery filters, not a claim that every resident is eligible.
market_order=('Africa','Europe','Asia','Latin America','North America','Oceania')
market_patterns={
 'Africa':re.compile(african.pattern+r'|\b(?:South Sudan|Guinea-Bissau|Western Sahara|Algiers|Dakar|Abuja|Enugu|Port Harcourt|Dar es Salaam|Addis Ababa)\b',re.I),
 'Europe':re.compile(r'\b(?:Europe|European Union|EU|United Kingdom|UK|England|Scotland|Wales|Northern Ireland|Ireland|Albania|Andorra|Austria|Belarus|Belgium|Bosnia|Bulgaria|Croatia|Cyprus|Czechia|Czech Republic|Denmark|Estonia|Finland|France|Germany|Greece|Hungary|Iceland|Italy|Kosovo|Latvia|Liechtenstein|Lithuania|Luxembourg|Malta|Moldova|Monaco|Montenegro|Netherlands|North Macedonia|Norway|Poland|Portugal|Romania|San Marino|Serbia|Slovakia|Slovenia|Spain|Sweden|Switzerland|Ukraine|Berlin|Naples|London|Paris|Amsterdam|Dublin|Madrid|Lisbon|Barcelona|Warsaw|Milan|Prague|Stockholm|Copenhagen|Helsinki|Munich|Vienna|Brussels|Zurich|Tallinn|Bucharest)\b',re.I),
 'Asia':re.compile(r'\b(?:Asia|APAC|APJ|Asia-Pacific|Middle East|MENA|MEA|Afghanistan|Armenia|Azerbaijan|Bahrain|Bangladesh|Bhutan|Brunei|Cambodia|China|Hong Kong|India|Indonesia|Iran|Iraq|Israel|Japan|Jordan|Kazakhstan|Kuwait|Kyrgyzstan|Laos|Lebanon|Malaysia|Maldives|Mongolia|Myanmar|Nepal|North Korea|Oman|Pakistan|Palestine|Philippines|Qatar|Saudi Arabia|KSA|Singapore|South Korea|Sri Lanka|Syria|Taiwan|Tajikistan|Thailand|Timor-Leste|Turkey|Türkiye|Turkmenistan|United Arab Emirates|UAE|Uzbekistan|Vietnam|Yemen|Davao|Manila|Tokyo|Seoul|Bengaluru|Bangalore|Mumbai|Dubai|Abu Dhabi|Riyadh|Doha|Jakarta|Kuala Lumpur|Bangkok|Taipei|Tel Aviv)\b',re.I),
 'Latin America':re.compile(r'\b(?:Latin America|LATAM|South America|Central America|Caribbean|Argentina|Belize|Bolivia|Brazil|Chile|Colombia|Costa Rica|Cuba|Dominican Republic|Ecuador|El Salvador|Guatemala|Guyana|Haiti|Honduras|Jamaica|Mexico|Nicaragua|Panama|Paraguay|Peru|Puerto Rico|Suriname|Trinidad and Tobago|Uruguay|Venezuela|Bras[ií]lia|S[aã]o Paulo|Rio de Janeiro|Buenos Aires|Bogot[aá]|Medell[ií]n|Mexico City|Lima|Santiago|Montevideo|San Jos[eé])\b',re.I),
 'North America':re.compile(r'\b(?:North America|United States(?: of America)?|USA|U\.S\.A?\.?|US|Canada|New York|San Francisco|Los Angeles|Seattle|Boston|Chicago|Washington DC|Toronto|Vancouver|Montreal|Austin|Denver)\b',re.I),
 'Oceania':re.compile(r'\b(?:Oceania|Australia|New Zealand|Fiji|Papua New Guinea|Samoa|Tonga|Vanuatu|Solomon Islands|Sydney|Melbourne|Brisbane|Perth|Auckland|Wellington|APAC|Asia-Pacific)\b',re.I)
}
def hiring_markets(j):
    if j.get('region')=='Worldwide' and j.get('reachEvidence'):
        return list(market_order)
    loc=j.get('market_location') or ' / '.join([j.get('location',''),*(j.get('countries') or [])])
    matches={name for name,pattern in market_patterns.items() if pattern.search(re.sub(r'\bPapua New Guinea\b','',loc,flags=re.I) if name=='Africa' else loc)}
    if re.search(r'\bEMEA\b',loc,re.I):matches.update(('Europe','Africa','Asia'))
    if re.search(r'\b(?:MEA|MENA)\b',loc,re.I):matches.update(('Africa','Asia'))
    if re.search(r'\bAmericas\b',loc,re.I):matches.update(('North America','Latin America'))
    return [name for name in market_order if name in matches]

def eligibility(j):
    text=' '.join(j['description'].split())
    offer=re.search(r"\b(?:we (?:do |can |will )?sponsor (?:work )?visas|we (?:offer|provide) (?:work )?visa sponsorship|visa sponsorship (?:is )?available)\b[^.]{0,150}\.",text,re.I)
    negative=re.search(r"(?:cannot|can.t|do not|unable to|will not|not eligible for|without|no) (?:provide |offer |require |requiring )?(?:visa |immigration )?sponsor|visa sponsorship (?:is )?not",text,re.I)
    j['sponsor']=offer[0] if offer and not negative else ''
    loc=j['location']
    evidence=j.pop('reachEvidence',loc)
    if j['source'].endswith(' Community') and loc=='Worldwide':evidence=j['title']
    broad=re.fullmatch(r'(?:Home based - |Remote, )?(?:Worldwide|Global|Anywhere in the World|Africa-wide|Anywhere in Africa)',loc,re.I)
    if broad and j['source'] not in ('Instagram','X') and (j['mode']=='Remote' or j['source'] in ('Canonical','n8n Community')) and not restricted.search(j['title']+' '+text):
        j['region']='Africa-wide' if 'africa' in loc.lower() else 'Worldwide'
        j['reachEvidence']=evidence
        j['mode']='Remote'
    elif not broad and (african.search(loc) or any(african.search(c) for c in j.get('countries',[]))):j['region']='Africa'
    elif j['source']=='Canonical' and 'EMEA' in loc:j['region']='Regional'
    else:j['region']=''
    j['markets']=hiring_markets(j)
    j['description']=j['description'][:2500 if j['source'] in ('Jobgether','Workable') else 4500]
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
        yield job(j['position'],j['company'],j['url'],j['location'] or 'Location unspecified',int(j['epoch']),mode='Remote',description=html.unescape(re.sub('<[^>]*>',' ',j['description'])),expires=deadline(j))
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
        if time.time()-stamp>=MAX_AGE:continue
        kind=next((k for k in ['Part-time','Full-time','Freelance','Contract','Fixed price'] if k.lower() in title.lower()),'')
        yield job(re.sub(r'^\[?hiring\]?[: \-]*','',title,flags=re.I),name,item.findtext('link'),'Worldwide' if 'anywhere in the world' in title.lower() else 'See posting',stamp,kind,'Remote' if 'remote' in title.lower() else '',description='Community posting. Verify the client and terms before sharing personal details.\n\n'+text.strip(),logo=logo,expires=stamp+MAX_AGE)
feeds['n8n Community']=lambda:community('n8n Community','n8n.io/c/jobs/13','n8n')
feeds['Make Community']=lambda:community('Make Community','make.com/c/hire-a-pro/50','make')
customer_success_pattern=r'\bcustomer[ -]success[ -]+(?:technical[ -]+|solutions?[ -]+)?engineer(?:s|ing)?\b'
def customer_success(title):
    return bool(re.search(customer_success_pattern,title,re.I))

support_rules=[
 ('Customer Success Engineer',customer_success_pattern),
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
# Employer boards expose the first publication date independently of later edits.
employers={
    'gitlab':'GitLab','stripe':'Stripe','grafanalabs':'Grafana Labs','databricks':'Databricks',
    'twilio':'Twilio','reddit':'Reddit','instacart':'Instacart','elastic':'Elastic',
    'coreweave':'CoreWeave','dropbox':'Dropbox','cloudflare':'Cloudflare','lyft':'Lyft',
    'pinterest':'Pinterest','duolingo':'Duolingo','affirm':'Affirm','figma':'Figma',
    'mongodb':'MongoDB','nebius':'Nebius','geotab':'Geotab','samsara':'Samsara',
    'waymo':'Waymo','tripadvisor':'Tripadvisor','roblox':'Roblox','togetherai':'Together AI',
    'robinhood':'Robinhood','asana':'Asana','spacex':'SpaceX','dataiku':'Dataiku'
}
for slug,label in employers.items():
    feeds[label]=lambda k=slug,n=label:greenhouse(k,n)
feeds['Pearl Talent']=lambda:workable('pearltalent','Pearl Talent')

# Dedicated employer-first CSE discovery. Each is an identified public
# company ATS board (not scraped applicant data or a third-party repost).
for slug,label in {'refoldai':'Refold AI','hightouch-inc':'Hightouch','retell-ai':'Retell AI',
                   'vClusterLabs':'vCluster Labs','incident':'incident.io','redis':'Redis',
                   'neara':'Neara','resend':'Resend'}.items():
    feeds[label]=lambda k=slug,n=label:ashby(k,n,only_cse=True)

def lever_cse(slug,name):
    for row in get('https://api.lever.co/v0/postings/'+slug+'?mode=json'):
        if not customer_success(row['text']):continue
        cat=row.get('categories') or {}
        locations=[cat.get('location'),*(cat.get('allLocations') or []),row.get('country')]
        location=' / '.join(dict.fromkeys(filter(None,locations)))
        yield job(row['text'],name,row['hostedUrl'],location,row['createdAt']//1000,
                  cat.get('commitment',''),(row.get('workplaceType') or '').capitalize(),
                  description=clean_body(row.get('descriptionPlain') or ''),expires=deadline(row))
feeds['Wing Assistant']=lambda:lever_cse('getwingapp','Wing Assistant')
feeds['Ethena']=lambda:lever_cse('ethena','Ethena')


def nomads():
    for row in get('https://www.workingnomads.com/api/exposed_jobs/'):
        yield job(row['title'],row['company_name'],row['url'],row['location'],date(row['pub_date']),
                  mode='Remote',description=clean_body(row['description']))
feeds['Working Nomads']=nomads

def anywhere():
    # The feed's image URLs contain unescaped ampersands. Omit those unused tags.
    rss=get('https://www.realworkfromanywhere.com/rss.xml')
    for row in ET.fromstring(re.sub(r'<enclosure [^>]+>','',rss)).findall('.//item'):
        company=row.findtext('author')
        title=row.findtext('title').removesuffix(' at '+company)
        body=clean_body(row.findtext('description'))
        evidence=global_statement.search(body)
        if not evidence:continue
        stamp=int(parsedate_to_datetime(row.findtext('pubDate')).timestamp())
        j=job(title,company,row.findtext('link'),'Worldwide',stamp,mode='Remote',description=body)
        j['reachEvidence']=evidence[0]
        yield j
feeds['Real Work From Anywhere']=anywhere

def myjobmag(domain,country):
    base='https://www.myjobmag.'+domain
    links={}
    # Check the individual JobPosting data. Search results omit years and deadlines.
    for term in ('virtual-assistant','executive-assistant','social-media-manager','machine-learning','artificial-intelligence'):
        try:page=get(base+'/jobs-by-title/'+term)
        except OSError:continue
        for path in re.findall(r'href="(/job/[\w-]+)"',page)[:3]:
            links[base+path]=None
    if not links:raise ValueError('No job links available')
    for url in links:
        try:
            page=get(url)
            if re.search(r'(?:this job has expired|applications? (?:are|is) closed|this vacancy is closed)',page,re.I):continue
            for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>',page,re.S):
                if 'JobPosting' not in block:continue
                row=json.loads(block)
                if row.get('@type')!='JobPosting':continue
                locations=row.get('jobLocation') or []
                if isinstance(locations,dict):locations=[locations]
                cities=[l['address'].get('addressLocality') for l in locations]
                loc=', '.join(dict.fromkeys(filter(None,cities+[country])))
                yield job(row['title'],row['hiringOrganization']['name'],url,loc,date(row['datePosted']),
                          mode='Remote' if row.get('jobLocationType')=='TELECOMMUTE' else '',
                          description=clean_body(row['description']),expires=deadline(row))
                break
        except (OSError,KeyError,ValueError,TypeError,AttributeError):continue
for domain,country in [('com','Nigeria'),('co.ke','Kenya'),('co.za','South Africa')]:
    feeds['MyJobMag '+country]=lambda d=domain,c=country:myjobmag(d,c)

# Smaller product teams publish directly through Ashby.
product_teams={
    'openart':'OpenArt','langchain':'LangChain','vapi':'Vapi',
    'lovable':'Lovable','deepgram':'Deepgram','modal':'Modal','baseten':'Baseten',
    'harvey':'Harvey','render':'Render','sentry':'Sentry','firecrawl':'Firecrawl',
    'clickhouse':'ClickHouse','attio':'Attio','fal-ai':'fal','dust':'Dust',
    'apify':'Apify','gorgias':'Gorgias','1password':'1Password','notion':'Notion'
}
for slug,label in product_teams.items():
    feeds[label]=lambda k=slug,n=label:ashby(k,n)

boards={
    'MoAIJobs':'https://www.moaijobs.com/ai-jobs.rss',
    'AIJobs.com':'https://www.aijobs.com/rss/jobs',
    'NoDesk':'https://nodesk.co/remote-jobs/index.xml',
    'Startup Jobs':'https://startup.jobs/feeds/jobs',
    'HotNigerianJobs':'https://www.hotnigerianjobs.com/feed/',
}

def nigeria_details(url):
    if not url.startswith('https://www.hotnigerianjobs.com/hotjobs/'):return
    page=get(url)
    if re.search('this job (?:has expired|is closed)',page,re.I):return
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>',page,re.S):
        if 'JobPosting' not in block:continue
        data=json.loads(block,strict=False)  # Job descriptions include literal line breaks.
        if isinstance(data,dict) and data.get('@type')=='JobPosting':return data

def board_jobs(name):
    rows=ET.fromstring(get(boards[name])).findall('.//item')
    for row in rows:
        title=html.unescape(row.findtext('title') or '').strip()
        company=html.unescape(row.findtext('{*}company') or '').strip()
        loc=clean_body(row.findtext('{*}location'))
        mode=''
        url=(row.findtext('link') or '').strip()
        raw=row.findtext('{*}encoded') or row.findtext('description') or ''
        stamp=row.findtext('pubDate')
        if not stamp or not url:continue
        try:
            if name=='AIJobs.com':
                posted=int(datetime.datetime.fromisoformat(stamp).replace(tzinfo=datetime.timezone.utc).timestamp())
            else:posted=int(parsedate_to_datetime(stamp).timestamp())
        except (ValueError,TypeError,OverflowError):continue
        if company:title=title.removesuffix(' at '+company)
        else:title,_,company=title.rpartition(' at ')
        if not title or not company:continue
        if re.search(r'\brobot\b|autonomous (?:vehicles?|systems)|vehicle (?:software|pose)|electronic design automation',title,re.I):continue
        if name=='Startup Jobs' and '\n\n' in raw:
            loc=raw.rsplit('\n\n',1)[1].split('·')[0].strip()
            if len(loc)>90:loc=''
        if name=='NoDesk':mode='Remote'
        expires=0
        if name=='HotNigerianJobs':
            if not any(re.search(pattern,title,re.I) for _,pattern in rules):continue
            try:
                details=nigeria_details(url)
                if not details:continue
                posted=date(details['datePosted'])
                expires=deadline(details)
                state=details['jobLocation']['address'].get('addressRegion')
                loc=', '.join(filter(None,[state,'Nigeria']))
            except (OSError,ValueError,KeyError,TypeError,AttributeError):continue
        body=clean_body(raw)
        j=job(title,company.strip(),url,loc.strip(),posted,mode=mode,description=body,expires=expires)
        # A bare remote label is insufficient. Look for explicit worldwide wording.
        if loc.strip().lower()=='remote':
            evidence=global_statement.search(body)
            if evidence and not restricted.search(title+' '+body):
                j.update(location='Africa-wide' if 'africa' in evidence[0].lower() else 'Worldwide',
                         mode='Remote',reachEvidence=evidence[0])
        yield j
for board in boards:feeds[board]=lambda name=board:board_jobs(name)

def hn_jobs():
    # These are standalone announcements, separate from the monthly hiring thread.
    for item in get('https://hn.algolia.com/api/v1/search_by_date?tags=job&hitsPerPage=100')['hits']:
        headline=html.unescape(item.get('title') or '')
        match=re.fullmatch(r'(.{2,65}?) is hiring (?:an? |for |[–—-] )?(.+)',headline,re.I)
        if not match:continue
        company,title=match.groups()
        if not re.search(r'engineer|developer|architect|scientist|researcher|specialist|manager|assistant|head of',title,re.I):continue
        url=item.get('url') or 'https://news.ycombinator.com/item?id='+str(int(item['objectID']))
        location=re.search(r' in ([A-Z][A-Za-z ,.-]{1,45})$',title)
        yield job(title,company,url,location[1] if location else 'See posting',item['created_at_i'],
                  description=headline+'\n\nRead the original announcement for requirements and how to apply.')
feeds['Hacker News Jobs']=hn_jobs

def founder_posts():
    base='https://hn.algolia.com/api/v1/'
    stories=get(base+'search_by_date?tags=story,author_whoishiring')['hits']
    for story in stories:
        if story.get('author')!='whoishiring' or not (story.get('title') or '').startswith('Ask HN: Who is hiring?'):continue
        if time.time()-story['created_at_i']>MAX_AGE+7*86400:continue
        # Only top-level employer announcements. Replies often come from applicants.
        for post in get(base+'items/'+story['objectID'])['children']:
            raw=post.get('text') or ''
            if not raw or post.get('deleted') or post.get('dead') or not post.get('author') or re.search(r'\b(?:seeking work|for hire|commission only|position filled|no longer hiring|applications? closed|hiring (?:is )?closed)\b',raw,re.I):continue
            header=clean_body(raw.split('<p>',1)[0]).strip('* ')
            parts=[v.strip() for v in header.split('|')]
            if len(parts)<3 or not 1<len(parts[0])<65 or len(header)>500:continue
            company=re.sub(r'\s*\(?https?://.*','',parts[0]).strip().rstrip(' (')
            if not company:continue
            roles=[p for p in parts[1:] if len(p)<=110 and re.search(r'\b(?:engineers?|engineering|leads?|developers?|architects?|scientists?|researchers?|specialists?|managers?|assistants?|head of)\b',p,re.I)
                   and any(re.search(pattern,p,re.I) for _,pattern in rules)]
            if not roles:continue
            places=[p for p in parts[1:] if p not in roles and len(p)<=80 and not re.search(
                r'https?://|\$|@|full[ -]time|part[ -]time|contract|equity|salary|apply|visa',p,re.I)]
            location=next((p for p in places if re.search(r'\b(?:remote|hybrid|onsite|on-site)\b',p,re.I)),'See posting')
            if len(places)==1 and location=='See posting':location=places[0]
            kind=next((k for k in ('Full-time','Part-time','Contract') if k.lower() in header.lower()),'')
            url='https://news.ycombinator.com/item?id='+str(int(post['id']))
            yield job(' / '.join(roles),company,url,location,post['created_at_i'],kind,
                      description=header+'\n\nOpen the original hiring post for requirements and application instructions.')
feeds['Hacker News · Who is hiring?']=founder_posts

def linkedin_jobs():
    terms='"AI Engineer" OR "Machine Learning" OR "Workflow Automation" OR "Virtual Assistant" OR "Executive Assistant" OR "Social Media Manager" OR "Customer Success Engineer"'
    page=get('https://www.linkedin.com/jobs/search/?keywords='+quote(terms)+'&location=Africa&f_TPR=r2592000&sortBy=DD')
    if 'base-search-card__title' not in page and 'jobs-search-no-results' not in page:
        raise ValueError('LinkedIn listings unavailable')
    for card in re.findall(r'<li\b[^>]*>(.*?)</li>',page,re.S):
        link=re.search(r'href="(https://(?:[a-z]+\.)?linkedin\.com/jobs/view/[^"?]+)',card)
        title=re.search(r'<h3 class="base-search-card__title"[^>]*>(.*?)</h3>',card,re.S)
        company=re.search(r'<h4 class="base-search-card__subtitle"[^>]*>(.*?)</h4>',card,re.S)
        location=re.search(r'<span class="job-search-card__location"[^>]*>(.*?)</span>',card,re.S)
        stamp=re.search(r'<time [^>]*datetime="(\d{4}-\d{2}-\d{2})"',card)
        if not all((link,title,company,location,stamp)):continue
        place=clean_body(location[1])
        employer=clean_body(company[1])
        if not employer or not african.search(place):continue
        yield job(clean_body(title[1]),employer,html.unescape(link[1]),place,date(stamp[1]),
                  description='Review the original LinkedIn listing for hiring locations, requirements and application instructions.')
feeds['LinkedIn']=linkedin_jobs

# Opt-in social API access. Never send API credentials to the browser.
def social_api(url,token):
    req=urllib.request.Request(url,headers={'Authorization':'Bearer '+token})
    with urllib.request.urlopen(req,timeout=12) as response:
        return json.load(response)

def hiring_post(text,permalink,posted,author):
    if not text or not posted or not permalink:return
    if re.search(r'\b(?:for hire|seeking work|no longer hiring|closed|filled|dm for details|application fee|unpaid)\b',text,re.I):return
    match=re.search(r'\b(?:hiring|vacancy|job opening|looking to hire|position|job title)\b[\s:–—!-]*(?:an?\s+)?([^\n|#!]{4,100})',text,re.I)
    if not match:return
    title=re.split(r'https?://|[.!?] ',match[1])[0].strip(' :.-')
    place=re.search(r'\blocation\s*:\s*([^\n|#]{2,75})',text,re.I)
    return job(title,author,permalink,place[1].strip() if place else 'See posting',date(posted),
               description='Community hiring post. Verify the employer and terms before applying.\n\n'+text)

def x_posts():
    query='(hiring OR "job opening") ("AI engineer" OR "machine learning" OR "workflow automation" OR "virtual assistant" OR "executive assistant" OR "social media manager" OR "customer success engineer") -is:retweet -is:reply'
    data=social_api('https://api.x.com/2/tweets/search/recent?tweet.fields=created_at&expansions=author_id&user.fields=username&max_results=50&query='+quote(query),os.environ['X_BEARER_TOKEN'])
    authors={user['id']:user['username'] for user in data.get('includes',{}).get('users',[])}
    for post in data.get('data',[]):
        user=authors.get(post.get('author_id'))
        if not user:continue
        j=hiring_post(post.get('text'),f"https://x.com/{user}/status/{post['id']}",post.get('created_at'),'@'+user)
        if j:yield j

def instagram_posts():
    token=os.environ['IG_ACCESS_TOKEN']
    user=str(int(os.environ['IG_USER_ID']))
    for tag in os.environ['IG_JOB_HASHTAG_IDS'].split(',')[:6]:
        url=f'https://graph.facebook.com/{int(tag)}/recent_media?user_id={user}&fields=caption,permalink,timestamp'
        for post in social_api(url,token).get('data',[]):
            link=post.get('permalink') or ''
            if not link.startswith('https://www.instagram.com/'):continue
            j=hiring_post(post.get('caption'),link,post.get('timestamp'),'Instagram hiring post')
            if j:yield j

if os.getenv('X_BEARER_TOKEN'):feeds['X']=x_posts
if all(os.getenv(k) for k in ('IG_ACCESS_TOKEN','IG_USER_ID','IG_JOB_HASHTAG_IDS')):
    feeds['Instagram']=instagram_posts

def collect(name):
    jobs=[]
    try:
        for j in feeds[name]():
            t=j['title'].lower()
            if re.search(r"robotics?|industrial|factory automation|manufacturing|plc\b|mechatronic|autonomous driving|self.driving|test automation|automation test|selenium|warehouse automation|hardware automation|controls engineer",t.replace("robotic process automation","")):continue
            if re.search(r"sales development representative|account director|recruiter|sales manager|senior counsel|supply chain|cost management",t):continue
            if re.search(r'\b(?:role|position|job|vacancy) (?:is |has been )?(?:closed|filled|expired)\b|\bno longer accepting applications\b|^\[(?:closed|filled|expired)\]',t):continue
            j['expires']=listing_expiry(j['expires'],j['description'])
            if not j['url'].startswith('https://') or not current(j,time.time()):continue
            task=task_category(t,j['description'])
            if task:
                if not remote_task(j,name):continue
                j.update(category=task,source=name)
                j['descriptionComplete']=bool(j['description']) and len(clean_body(j['description']))<=1800
                eligibility(j)
                j['description']=clean_body(j['description'])
                if len(j['description'])>1800:j['description']=j['description'][:1800].rstrip()+'…'
                jobs.append(j)
                continue
            for cat,pattern in rules:
                if cat=='AI Research' and name not in ['OpenAI','Cohere','Anthropic','Scale AI','Perplexity','ElevenLabs','Cursor'] and 'ai' not in t:continue
                if re.search(pattern,t) or (cat=='Workflow Automation' and name.endswith(' Community') and re.search(r'auto(mation|mated)|n8n|workflow|make \+',t)):
                    if cat=='AI Engineering' and not re.search('engineer|develop|scientist|architect|programmer|technician',t):cat='AI Product & Operations'
                    j.update(category=cat,source=name)
                    j['descriptionComplete']=bool(j['description']) and len(j['description'])<=4500 and (name not in ('Jobgether','Workable') or len(j['description'])<=2500) and (name not in boards or len(j['description'])<=1700)
                    if cat=='Customer Success Engineer':
                        j['directEmployer']=name!='Jobgether' and name==j['company'] and j['url'].startswith(('https://jobs.ashbyhq.com/','https://job-boards.greenhouse.io/','https://boards.greenhouse.io/','https://jobs.lever.co/'))
                    eligibility(j)
                    if name in ('Himalayas','We Work Remotely','Real Work From Anywhere') and not j.get('reachEvidence'):break
                    # Keep the combined serverless feed small after checking the full text.
                    if name in boards:j['description']=j['description'][:1700].rstrip()+('…' if len(j['description'])>1700 else '')
                    jobs.append(j)
                    break
        print(name,len(jobs),flush=True)
        return jobs
    except Exception as e:
        print(name,e,flush=True)
cache=Path('public/jobs.json')
def snapshot():
    data=json.loads(cache.read_text()) if cache.exists() else {'updated':0,'jobs':[],'sources':{}}
    for j in data['jobs']:
        j.setdefault('markets',hiring_markets(j))
        j.update(evidence(j,data['sources'],time.time()))
    return data

def feed_bytes(data, view):
    if view=='view=cards':
        rows=[{k:v for k,v in job.items() if k!='description'} for job in data['jobs']]
        data=dict(data,jobs=rows)
    return json.dumps(data,ensure_ascii=False,separators=(',',':')).encode()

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
        if not current(j,now):continue
        if now-source['last']>=STALE_LIMIT:continue
        j.setdefault('markets',hiring_markets(j))
        j.update(evidence(j,data['sources'],now))
        source['count']+=1
        active.append(j)
    changed=len(active)!=len(data['jobs'])
    data['jobs']=active
    return changed

def job_key(j):
    def normal(value):return re.sub(r'\W','',value.lower())
    loc=j['location']
    if j.get('category')=='Customer Success Engineer':
        loc=re.sub(r'\b(?:remote|hybrid|on[ -]site)\b',' ',loc,flags=re.I)
        for alias,full in ((r'\bKSA\b','Saudi Arabia'),(r'\bUAE\b','United Arab Emirates'),(r'\bUK\b','United Kingdom'),(r'\bUSA?\b','United States')):
            loc=re.sub(alias,full,loc,flags=re.I)
    return (normal(j['title']),normal(j['company']),normal(loc))

def add_unique(j,jobs,seen):
    key=job_key(j)
    hits={seen[k] for k in (key,j['url']) if k in seen}
    if hits:
        if len(hits)==1:
            i=next(iter(hits));old=jobs[i]
            if j.get('category')=='Customer Success Engineer' and j.get('directEmployer') and not old.get('directEmployer') and old.get('category')==j['category']:
                jobs[i]=j
                seen[key]=seen[j['url']]=i
        return
    seen[key]=seen[j['url']]=len(jobs)
    jobs.append(j)

def build_feed(old):
    data=dict(jobs=[],sources={})
    seen={}
    with ThreadPoolExecutor(9) as pool:
        for name,batch in zip(feeds,pool.map(collect,feeds)):
            ok=batch is not None
            now=int(time.time())
            last=now if ok else old['sources'].get(name,{}).get('last',0)
            data['sources'][name]=dict(ok=ok,last=last,count=0)
            if not ok:
                if now-last>=STALE_LIMIT:continue
                batch=[j for j in old['jobs'] if j['source']==name]
            for j in batch:
                if not current(j,now):continue
                add_unique(j,data['jobs'],seen)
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
        from urllib.parse import urlsplit,parse_qs
        path=urlsplit(self.path)
        params=parse_qs(path.query)
        if path.path=="/api/newsletter":
            from newsletter_service import handle_get
            return handle_get(self)
        if path.path.startswith('/job/') or path.path=='/jobs-sitemap.xml' or (path.path=='/api/jobs' and params.get('view',[''])[0] in ('job','sitemap')):
            from job_detail import result
            if path.path.startswith('/job/'):params={'view':['job'],'id':[path.path.removeprefix('/job/')]}
            elif path.path=='/jobs-sitemap.xml':params={'view':['sitemap']}
            data=snapshot();prune(data,time.time())
            status,typ,body,noindex=result(data,params,time.time(),False)
            self.send_response(status);self.send_header('Content-Type',typ)
            self.send_header('Content-Length',str(len(body)));self.send_header('X-Robots-Tag','noindex, follow')
            self.end_headers();self.wfile.write(body);return
        if self.path.partition('?')[0]=='/api/jobs':

            data=snapshot();prune(data,time.time())
            body=feed_bytes(data,self.path.partition('?')[2])
            self.send_response(200)
            self.send_header('Content-Type','application/json; charset=utf-8')
            self.send_header('Content-Length',str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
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
    def do_POST(self):
        if self.path.partition('?')[0]=='/api/newsletter':
            from newsletter_service import handle_post
            return handle_post(self)
        self.send_error(405)
    def end_headers(self):
        self.send_header('Cache-Control','no-cache')
        super().end_headers()
if __name__=='__main__':
    import sys
    if '--sync' in sys.argv or not cache.exists():sync()
    if '--sync' not in sys.argv:
        threading.Thread(target=loop,daemon=True).start()
        ThreadingHTTPServer(('0.0.0.0',int(os.getenv('PORT','3000'))),Handler).serve_forever()
