import json
import tempfile
import unittest
from pathlib import Path
from prepare_firebase import build, PRODUCTION_API
from api.jobs import frontend_origin

class FirebasePreviewTests(unittest.TestCase):
    def test_cors_exact_host_only(self):
        # Unset env defaults to the owner-approved exact live origin.
        self.assertEqual(frontend_origin({}),'https://rolesahead.web.app')
        for origin in ('*','https://evil.com','https://rolesahead.web.app.evil.com',
                       'https://rolesahead.web.app/','http://rolesahead.web.app','https://other.web.app'):
            self.assertIsNone(frontend_origin({'ROLESAHEAD_WEB_ORIGIN':origin}))
        self.assertEqual(frontend_origin({'ROLESAHEAD_WEB_ORIGIN':'https://rolesahead.web.app'}),'https://rolesahead.web.app')
        self.assertEqual(frontend_origin({'ROLESAHEAD_WEB_ORIGIN':'https://rolesahead--review-abcd.web.app'}),'https://rolesahead--review-abcd.web.app')

    def test_artifact_only_public_static_and_readonly(self):
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory)/'artifact'
            build(out=out)
            for name in ('feed.js','app.js','match.js','index.html','jobs.html'):
                content=(out/name).read_text()
                self.assertIn(PRODUCTION_API+'/api/jobs?view=',content)
            for name in ('feed.js','app.js','match.js'):
                self.assertIn("credentials:'omit'",(out/name).read_text())
            self.assertIn(PRODUCTION_API+'/job/',(out/'app.js').read_text())
            self.assertFalse(json.loads((out/'newsletter-status.json').read_text())['available'])
            self.assertIn("fetcher('/newsletter-status.json'",(out/'newsletter-signup.js').read_text())
            self.assertEqual((out/'robots.txt').read_text(),'User-agent: *\nDisallow: /\n')
            self.assertFalse((out/'server.py').exists());self.assertFalse((out/'api').exists())
            self.assertIn("'/api/jobs?view=cards'",Path('public/feed.js').read_text())
            with self.assertRaises(ValueError):build(out=out)

    def test_reject_untrusted_upstream(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                build(out=Path(directory)/'artifact',backend='https://evil.com')

    def test_firebase_static_no_functions(self):
        config=json.loads(Path('firebase.json').read_text())
        self.assertEqual(set(config),{'hosting'})
        self.assertNotIn('rewrites',config['hosting'])
        for redirect in config['hosting']['redirects']:
            self.assertTrue(redirect['destination'].startswith(PRODUCTION_API+'/'))
            self.assertEqual(redirect['type'],302)
