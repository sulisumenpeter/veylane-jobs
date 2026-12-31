"""Server-rendered, canonical public job pages. Markup is deliberately conservative."""
import datetime as dt
import html
import json
import re
from xml.sax.saxutils import escape as xml_escape
from urllib.parse import urlsplit
from trust import job_id, employer_origin

BASE='https://veylane-jobs.vercel.app'
ID=re.compile(r'^[0-9a-f]{24}$')
E=lambda x:html.escape(str(x or ''),quote=True)

def iso(timestamp):
    return dt.datetime.fromtimestamp(timestamp,dt.timezone.utc).isoformat()

def active(job, sources, now):
    s=sources.get(job.get('source'),{})
    return bool(job.get('posted') and 0<=now-job['posted']<30*86400
        and (not job.get('expires') or job['expires']>now)
        and 0<=now-s.get('last',0)<86400)

def safe_apply(url):
    try:
        u=urlsplit(url)
        return u.scheme=='https' and bool(u.hostname) and not (u.username or u.password) and u.port in (None,443)
    except (ValueError,TypeError):return False

def indexable(job,sources,now):
    # Index first-party current ATS pages only. Do not impersonate the employer.
    return (active(job,sources,now) and employer_origin(job) and sources.get(job.get('source'),{}).get('ok')
        and safe_apply(job.get('url','')) and bool(job.get('description')) and not job.get('riskFlags'))

def job_schema(job):
    """Only emit JobPosting for complete employer copy and explicit allowed remote countries.
    A generic location or worldwide marketing phrase is insufficient for country eligibility.
    Do not invent salary, geography, deadlines or employer identity.
    """
    if not job.get('descriptionComplete') or not employer_origin(job) or job.get('mode')!='Remote':return None
    countries=job.get('countries') or []
    if not countries or not all(isinstance(c,str) and 2<=len(c)<=80 for c in countries):return None
    d={'@context':'https://schema.org','@type':'JobPosting','title':job['title'],
       'description':E(job['description']).replace('\n','<br>'),
       'datePosted':iso(job['posted']),'hiringOrganization':{'@type':'Organization','name':job['company']},
       'jobLocationType':'TELECOMMUTE','applicantLocationRequirements':[{'@type':'Country','name':c} for c in countries],
       'url':BASE+'/job/'+job_id(job)}
    if job.get('expires'):d['validThrough']=iso(job['expires'])
    return d

def page(job, sources, now, production=False):
    if not job or not active(job,sources,now) or not safe_apply(job.get('url','')):
        return 404, '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="robots" content="noindex"><title>Job unavailable | RolesAhead</title><link rel="stylesheet" href="/style.css"><body><div class="wrap" style="padding:48px 0"><h1>Listing unavailable</h1><p>This job is no longer in the current feed.</p><a class="primary" href="/jobs.html">Browse current jobs</a></div></body></html>', False
    canonical=BASE+'/job/'+job_id(job)
    allow=bool(production and indexable(job,sources,now))
    ld=job_schema(job) if allow else None
    markup=('<script type="application/ld+json">'+json.dumps(ld,ensure_ascii=False).replace('<','\\u003c')+'</script>') if ld else ''
    flags=job.get('riskFlags') or []
    check=job.get('sourceCheckedAt',0)
    description=E(job.get('description') or 'See the original employer listing for the complete requirements.')
    title=E(job['title'])+' at '+E(job['company'])
    head='<meta name="robots" content="'+('index,follow' if allow else 'noindex,follow')+'">'
    if allow:head+='<link rel="canonical" href="'+canonical+'">'
    details=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | RolesAhead</title>{head}<meta name="description" content="{E(job['title']+' at '+job['company']+' · '+job.get('location',''))}"><link rel="icon" href="/favicon.svg?v=rolesahead"><link rel="stylesheet" href="/style.css">{markup}
<style>.jobPage{{max-width:820px;width:90%;margin:42px auto}}.jobPage h1{{font-size:clamp(28px,5vw,44px);line-height:1.13;margin:20px 0}}.jobPage .paper{{border:1px solid var(--line);background:var(--paper);padding:28px;border-radius:20px;margin:20px 0}}.jobPage p{{line-height:1.7;overflow-wrap:anywhere}}.jobPage .actions2{{display:flex;flex-wrap:wrap;gap:12px;margin:20px 0}}.jobPage .desc{{white-space:pre-wrap}}.jobPage .links{{display:flex;flex-wrap:wrap;gap:14px}}.jobPage .links a{{color:var(--brand)}}</style></head><body>
<section class="jobPage"><a href="/jobs.html" class="link">← All jobs</a><h1>{title}</h1>
<p>{E(job.get('location'))} · {E(job.get('kind'))} · {E(job.get('mode'))}</p><p>Posted {E(iso(job['posted'])[:10])} · {E(job.get('pay') or 'Salary not published')}</p>
<div class="actions2"><a class="primary" href="{E(job['url'])}" target="_blank" rel="noopener noreferrer">View original & apply ↗</a><a class="link" href="/match.html">Compare your skills</a></div>
<div class="paper"><h2>Source evidence</h2><p><strong>{E(job.get('trustTier'))}</strong> · {E(job.get('source'))}</p><p>{E(job.get('sourceStatus'))}. Last successful feed check: {E(iso(check) if check else 'Unavailable')}.</p>
<p>Check the original posting for current availability, local hiring and work-authorization requirements. Source evidence is not a guarantee of eligibility or hiring.</p>'''
    if flags:details+='<p><strong>Review possible concerns: '+E('; '.join(flags))+'</strong></p>'
    details+='''<p>Never pay to apply or share passwords, one-time codes, or financial credentials.</p></div><div class="paper"><h2>About this role</h2><p class="desc">'''+description+'''</p><p>Read the original job posting for the complete and latest terms.</p></div><div class="links"><a href="/jobs.html">Browse all jobs</a><a href="/newsletter.html">Daily job alerts</a><a href="/talent.html">Talent and employers</a></div></section></body></html>'''
    return 200,details,allow

def sitemap(data,now):
    urls={job_id(j) for j in data['jobs'] if indexable(j,data['sources'],now)}
    return '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+xml_escape(BASE+'/job/'+ident)+'</loc></url>' for ident in sorted(urls))+'</urlset>'

def result(data,params,now,production=False):
    view=params.get('view',[''])[0]
    if view=='job':
        ident=params.get('id',[''])[0]
        j=next((j for j in data['jobs'] if job_id(j)==ident),None) if ID.fullmatch(ident) else None
        status,body,index=page(j,data['sources'],now,production)
        return status,'text/html; charset=utf-8',body.encode(),not index
    if view=='sitemap':
        return 200,'application/xml; charset=utf-8',sitemap(data,now).encode(),not production
    return None
