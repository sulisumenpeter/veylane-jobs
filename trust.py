"""Source provenance, freshness, and simple caution signals; no arbitrary URL requests."""
import hashlib
import re
from urllib.parse import urlsplit

# Each tuple identifies the published employer ATS board, not merely its host.
_ASHBY = {
    'Supabase':'supabase','OpenAI':'openai','n8n':'n8n','Cohere':'cohere','ElevenLabs':'elevenlabs',
    'Ramp':'ramp','Perplexity':'perplexity','Zapier':'zapier','Refold AI':'refoldai',
    'Hightouch':'hightouch-inc','Retell AI':'retell-ai','vCluster Labs':'vClusterLabs',
    'incident.io':'incident','Redis':'redis','Neara':'neara','Resend':'resend',
    'OpenArt':'openart','LangChain':'langchain','Vapi':'vapi','Lovable':'lovable',
    'Deepgram':'deepgram','Modal':'modal','Baseten':'baseten','Harvey':'harvey',
    'Render':'render','Sentry':'sentry','Firecrawl':'firecrawl','ClickHouse':'clickhouse',
    'Attio':'attio','fal':'fal-ai','Dust':'dust','Apify':'apify','Gorgias':'gorgias',
    '1Password':'1password','Notion':'notion',
}
_GREENHOUSE = {
    'Canonical':'canonical','Anthropic':'anthropic','Scale AI':'scaleai','Workato':'workato',
    'GitLab':'gitlab','Stripe':'stripe','Grafana Labs':'grafanalabs','Databricks':'databricks',
    'Twilio':'twilio','Reddit':'reddit','Instacart':'instacart','Elastic':'elastic',
    'CoreWeave':'coreweave','Dropbox':'dropbox','Cloudflare':'cloudflare','Lyft':'lyft',
    'Pinterest':'pinterest','Duolingo':'duolingo','Affirm':'affirm','Figma':'figma',
    'MongoDB':'mongodb','Nebius':'nebius','Geotab':'geotab','Samsara':'samsara',
    'Waymo':'waymo','Tripadvisor':'tripadvisor','Roblox':'roblox','Together AI':'togetherai',
    'Robinhood':'robinhood','Asana':'asana','SpaceX':'spacex','Dataiku':'dataiku',
}
_LEVER = {'Wing Assistant':'getwingapp','Ethena':'ethena','RWS TrainAI':'rws'}
_WORKABLE = {'Pavago':'pavago','JobRack':'jobrack','Chemin':'chemin',
             'Volga Partners':'volga-partners','Pearl Talent':'pearltalent'}

def employer_origin(job):
    source=job.get('source','')
    try:
        u=urlsplit(job.get('url',''))
        if u.scheme!='https' or u.username or u.password or u.port not in (None,443):
            return False
        slug=u.path.strip('/').split('/')[0].casefold()
        host=u.hostname
    except (TypeError,ValueError):
        return False
    for hosts, boards in ((('jobs.ashbyhq.com',),_ASHBY),
                          (('job-boards.greenhouse.io','boards.greenhouse.io'),_GREENHOUSE),
                          (('jobs.lever.co',),_LEVER),
                          (('apply.workable.com',),_WORKABLE)):
        if host in hosts and source in boards and slug == boards[source].casefold():
            return True
    return False

def source_tier(job):
    if employer_origin(job):
        return 'Employer source'
    source=job.get('source','')
    if source.endswith(' Community') or source in ('X','Instagram','Hacker News · Who is hiring?'):
        return 'Community post'
    return 'Job board'

def caution_signals(job):
    text=' '.join((job.get('title',''),job.get('description','')))
    flags=[]
    patterns=(
      ('Possible applicant fee',r'\b(?:pay|submit|send|deposit) (?:an? |the )?(?:upfront |non-refundable )?(?:application|registration|processing|placement|training) fee\b'),
      ('Possible sensitive-data request',r'\b(?:send|submit|provide|share) (?:your |an? )?(?:bank account password|one[- ]time password|otp|credit card number|seed phrase)\b'),
      ('Possible advance-payment request',r'\b(?:wire|transfer|send) (?:us |the recruiter )?(?:money|funds|cryptocurrency) (?:first|upfront|in advance)\b'),
    )
    for label,pattern in patterns:
        for match in re.finditer(pattern,text,re.I):
            prefix=text[max(0,match.start()-40):match.start()]
            if not re.search(r'\b(?:never|do not|don.t|not|no need to)\b[^.!?]{0,30}$',prefix,re.I):
                flags.append(label)
                break
    return flags

def job_id(job):
    return hashlib.sha256(job['url'].encode('utf-8')).hexdigest()[:24]

def evidence(job,sources,now):
    status=sources.get(job.get('source'),{})
    last=status.get('last',0)
    fresh=bool(status.get('ok') and isinstance(last,(int,float)) and 0 <= now-last < 86400)
    return {
        'jobId':job_id(job),
        'trustTier':source_tier(job),
        'sourceCheckedAt':last if isinstance(last,(int,float)) else 0,
        'sourceStatus':'Recently checked' if fresh else 'Cached / recheck original',
        'riskFlags':caution_signals(job),
    }
