import tempfile
import unittest
from pathlib import Path
from test_newsletter import feed,example_job,NOW
from prepare_daily_digests import prepare,validate_report


def report(*rows,quota=300):
    return {"observed_at":NOW-10,"remaining_daily_quota":quota,"segments":list(rows)}

def row(count=5,category="Workflow Automation",market="Africa"):
    return {"confirmed_count":count,"category":category,"market":market}

class DigestReviewQueueTests(unittest.TestCase):
    def test_prepares_exact_matching_segments_once_and_no_send(self):
        with tempfile.TemporaryDirectory() as directory:
            args=(feed(example_job()),report(row(),row(1,market="Europe"),row(7,category="All categories",market="All regions")), "https://rolesahead.web.app",Path(directory))
            first,reused=prepare(*args,now=NOW);self.assertFalse(reused)
            self.assertEqual(first['planned_recipients'],12)
            self.assertEqual(len(first['digests']),2)
            self.assertEqual(first['state'],'review_only_no_send')
            second,reused=prepare(*args,now=NOW);self.assertTrue(reused);self.assertEqual(first,second)
            for digest in first['digests']:
                text=(Path(directory)/first['day']/digest['file']).read_text()
                self.assertIn("{{ unsubscribe }}",text)
                self.assertIn("{{ update_profile }}",text)
                self.assertIn("https://rolesahead.web.app/jobs.html",text)

    def test_cap_current_provider_remaining_and_confirmation_reserve(self):
        with tempfile.TemporaryDirectory() as directory:
            for r in (report(row(201)),report(row(11),quota=60)):
                with self.assertRaises(ValueError):prepare(feed(example_job()),r,"https://rolesahead.web.app",Path(directory),now=NOW)
                self.assertEqual(list(Path(directory).iterdir()),[])

    def test_reject_stale_duplicate_invalid_and_personal_data(self):
        for r in (report(row(),row()),report({"email":"test@example.invalid",**row()}),report(row(-1)),
                  {**report(row()),"observed_at":NOW-1800},report(row(),quota=301)):
            with self.assertRaises(ValueError):validate_report(r,NOW)

    def test_skips_no_jobs_no_recipients_and_failed_source(self):
        with tempfile.TemporaryDirectory() as directory:
            m,_=prepare(feed(example_job(source="Unreliable")),report(row(),row(0,market="Europe")),"https://rolesahead.web.app",Path(directory),now=NOW)
            self.assertEqual(m['planned_recipients'],0)
            self.assertEqual(m['digests'],[])

    def test_tampered_review_file_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            args=(feed(example_job()),report(row()),"https://rolesahead.web.app",Path(directory))
            m,_=prepare(*args,now=NOW)
            (Path(directory)/m['day']/m['digests'][0]['file']).write_text('changed')
            with self.assertRaises(ValueError):prepare(*args,now=NOW)
