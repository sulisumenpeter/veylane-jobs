"""Generate a static Firebase Spark Hosting artifact; does not deploy or send mail."""
from pathlib import Path
import argparse
import json
import shutil
import re

PRODUCTION_API = 'https://veylane-jobs.vercel.app'
PUBLIC_ORIGIN = 'https://rolesahead.web.app'
PREVIEW_RE = r'https://veylane-jobs-[a-z0-9]+-sulisumenpeters-projects\.vercel\.app'

def build(source=Path('public'),out=Path('firebase-dist'),backend=PRODUCTION_API,newsletter_bridge=False,mailjet_review=False):
    if mailjet_review and newsletter_bridge:
        raise ValueError('Select either the Brevo bridge or the Mailjet review, not both.')
    if mailjet_review:
        target = out.resolve()
        if (not target.name.startswith('firebase-dist-mailjet-review')
                or target.is_relative_to(source.resolve())
                or target.is_relative_to(Path('firebase-dist').resolve())):
            raise ValueError('Mailjet is private review only; choose a separate firebase-dist-mailjet-review* directory outside the source and default artifact.')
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
    # Email is disabled by default; a deliberately selected bridge artifact
    # reaches only the verified backend. It remains disabled unless every
    # provider setting and the separate exact-origin switch are configured.
    p=out/'newsletter-signup.js'
    content=p.read_text()
    if newsletter_bridge:
        content=content.replace("fetcher('/api/newsletter',", "fetcher('"+backend+"/api/newsletter',")
    else:
        content=content.replace("fetcher('/api/newsletter',{cache:'no-store',credentials:'omit'})", "fetcher('/newsletter-status.json',{cache:'no-store',credentials:'omit'})")
    p.write_text(content)
    if mailjet_review:
        from mailjet_review import apply_mailjet_review
        apply_mailjet_review(out)
    (out/'newsletter-status.json').write_text(json.dumps({'available':False,'message':'Email alerts are not connected yet. Browse today’s jobs below.'}))
    # A staged frontend is deliberately noindex; old indexed pages are untouched.
    (out/'robots.txt').write_text('User-agent: *\nDisallow: /\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--backend',default=PRODUCTION_API)
    p.add_argument('--out',type=Path,default=Path('firebase-dist'))
    p.add_argument('--newsletter-bridge',action='store_true',help='Use the verified backend for newsletter status and opted-in requests; default remains disabled')
    p.add_argument('--mailjet-review',action='store_true',help='Build a separate private hosted-form review; no email activation or deployment')
    args=p.parse_args()
    if args.mailjet_review and (args.newsletter_bridge or not args.out.resolve().name.startswith('firebase-dist-mailjet-review')):
        p.error('--mailjet-review requires a separate --out named firebase-dist-mailjet-review* and cannot be combined with --newsletter-bridge')
    build(out=args.out, backend=args.backend, newsletter_bridge=args.newsletter_bridge, mailjet_review=args.mailjet_review)
    print('Static noindex Firebase Hosting preview generated:', args.out)
