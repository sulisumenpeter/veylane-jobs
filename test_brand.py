"""Guard the public rebrand without switching host or persistent identifiers."""
import unittest
from pathlib import Path
from job_detail import page, BASE
from newsletter_service import digest_html
import json
import inspect
import re

class BrandTests(unittest.TestCase):
    def test_public_pages_have_new_brand(self):
        for filename in ('index.html','jobs.html','match.html','newsletter.html','talent.html'):
            data=(Path('public')/filename).read_text()
            self.assertIn('RolesAhead', re.search(r'<title>(.*?)</title>',data)[1])
            self.assertNotRegex(data,r'\bVeylane(?:\b|%20)')
            self.assertIn('Powered by',data)
            self.assertIn('v=rolesahead',data)
    def test_shared_header_and_draft_copy(self):
        for filename in ('header.js','app.js','career-services.js','talent.js'):
            data=(Path('public')/filename).read_text()
            self.assertIn('RolesAhead',data)
            self.assertNotRegex(data,r'\bVeylane\b')
    def test_brand_images(self):
        for filename in ('apple-touch-icon.png','favicon.ico','favicon.svg'):
            self.assertGreater(len((Path('public')/filename).read_bytes()),100)
        self.assertIn('M4 4h13',Path('public/favicon.svg').read_text())
    def test_existing_origin_and_routes(self):
        self.assertEqual(BASE,'https://veylane-jobs.vercel.app')
        self.assertIn(BASE+'/jobs-sitemap.xml',Path('public/robots.txt').read_text())
        self.assertIn('canonical" href="'+BASE+'/"',Path('public/index.html').read_text())
        rewrites=json.loads(Path('vercel.json').read_text())['rewrites']
        self.assertEqual({r['source'] for r in rewrites},{'/job/:id','/jobs-sitemap.xml'})
        self.assertIn('veylane-v2',Path('public/feed.js').read_text())
        self.assertIn('VEYLANE_NEWSLETTER_ORIGIN',Path('newsletter_service.py').read_text())
    def test_closed_page_brand(self):
        status,body,_=page(None,{},1800000000)
        self.assertEqual(status,404)
        self.assertIn('RolesAhead',body)
        self.assertIn('noindex',body)
    def test_newsletter_brand_without_send(self):
        self.assertIn('RolesAhead daily jobs', inspect.getsource(digest_html))
        self.assertIn('You opted in to RolesAhead daily job alerts', inspect.getsource(digest_html))
