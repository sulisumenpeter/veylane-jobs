"""Generate a static Firebase Spark Hosting artifact; does not deploy or send mail."""
from pathlib import Path
import argparse
import json
import shutil
import re

PRODUCTION_API = 'https://veylane-jobs.vercel.app'
PUBLIC_ORIGIN = 'https://rolesahead.web.app'
PREVIEW_RE = r'https://veylane-jobs-[a-z0-9]+-sulisumenpeters-projects\.vercel\.app'

def build(source=Path('public'),out=Path('firebase-dist'),backend=PRODUCTION_API):
    if backend != PRODUCTION_API and not re.fullmatch(PREVIEW_RE,backend):
        raise ValueError('Choose the verified Veylane Vercel deployment only.')
    if out.exists():
        raise ValueError('Choose a fresh output directory to preserve existing files.')
    shutil.copytree(source,out)
    # No changes to the existing application, its storage, or its API routes.
    # The Spark static artifact exclusively reads public JSON from Vercel.
    for f in ('feed.js','app.js','match.js','newsletter.js','index.html','jobs.html'):
        p=out/f
        content=p.read_text().replace('/api/jobs?view=',backend+'/api/jobs?view=')
        if f=='app.js':
            content=content.replace('href="/job/\'+j.jobId', 'href="'+backend+'/job/\'+j.jobId')
        # Browser sends no credential to the public JSON endpoint.
        if f=='feed.js':
            content=content.replace('fetch(url,{signal:',"fetch(url,{credentials:'omit',signal:")
        elif f in ('app.js','match.js','newsletter.js'):
            content=content.replace("view=board',{", "view=board',{credentials:'omit',")
        p.write_text(content)
    # Newsletter sending is disabled for Spark staging. The Python newsletter
    # service is not proxyable on Spark, and no provider/CAPTCHA config changes.
    p=out/'newsletter-signup.js'
    content=p.read_text().replace("fetcher('/api/newsletter',{cache:'no-store'})", "fetcher('/newsletter-status.json',{cache:'no-store'})")
    p.write_text(content)
    (out/'newsletter-status.json').write_text(json.dumps({'available':False,'message':'Email alerts are not connected yet. Browse today’s jobs below.'}))
    # A staged frontend is deliberately noindex; old indexed pages are untouched.
    (out/'robots.txt').write_text('User-agent: *\nDisallow: /\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--backend',default=PRODUCTION_API)
    p.add_argument('--out',type=Path,default=Path('firebase-dist'))
    args=p.parse_args()
    build(out=args.out, backend=args.backend)
    print('Static noindex Firebase Hosting preview generated:', args.out)
