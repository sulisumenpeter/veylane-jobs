"""Public contact surfaces are email-only; job source data is untouched."""
import tempfile
import unittest
import re
from pathlib import Path
from prepare_firebase import build

CONTACT_MARKERS=re.compile(r'whats[\s_-]*app|\bwa\.me\b|2347032779814|sessionNumber',re.I)
TEXT_EXTENSIONS={'.html','.js','.css','.svg','.xml'}

class PublicContactsTests(unittest.TestCase):
    def check_public_tree(self,path):
        for filename in path.rglob('*'):
            if filename.is_file() and filename.suffix in TEXT_EXTENSIONS:
                self.assertNotRegex(filename.read_text(),CONTACT_MARKERS,str(filename))

    def test_source_has_no_first_party_whatsapp(self):
        self.check_public_tree(Path('public'))
        self.assertRegex(Path('server.py').read_text(),r'(?i)whatsapp') # keep job-risk filter, not contact

    def test_email_booking_and_career_services_preserved(self):
        header=Path('public/header.js').read_text()
        self.assertIn("const sessionEmailUrl='mailto:'",header)
        self.assertIn('Book a 1:1',header)
        self.assertIn('Book a one-on-one session',header)
        self.assertIn('sessionEmailUrl',header)
        self.assertIn('Email Peter',header)
        self.assertIn("link('Email', 'mailto:' + career.email",Path('public/career-services.js').read_text())
        self.assertIn('send your enquiry by email',Path('public/index.html').read_text())
        self.assertIn('rolesahead-email',Path('public/index.html').read_text())
        self.assertIn('rolesahead-email',Path('public/jobs.html').read_text())

    def test_generated_firebase_artifact_email_only(self):
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)/'artifact'
            build(out=output)
            self.check_public_tree(output)
            self.assertIn('Email Peter',(output/'header.js').read_text())
            self.assertIn('https://veylane-jobs.vercel.app/api/jobs?view=cards',(output/'feed.js').read_text())
            self.assertEqual((output/'jobs.json').read_bytes(),Path('public/jobs.json').read_bytes())
