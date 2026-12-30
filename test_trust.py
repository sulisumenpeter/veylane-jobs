import unittest
from trust import employer_origin,evidence,caution_signals,job_id
from job_detail import result,page,sitemap,job_schema
from server import snapshot,prune,feed_bytes
import json

class TrustTests(unittest.TestCase):
    now=1800000000
    def fixture(self,**kw):
        j=dict(title='AI Engineer',company='OpenAI',source='OpenAI',url='https://jobs.ashbyhq.com/openai/123',
            location='Worldwide',posted=self.now-60,expires=0,description='Build APIs.',mode='Remote')
        j.update(kw);return j
    def statuses(self,ok=True,last=None):
        return {'OpenAI':dict(ok=ok,last=self.now-30 if last is None else last,count=1)}
    def test_only_exact_registered_employer_board(self):
        self.assertTrue(employer_origin(self.fixture()))
        for url in ('https://jobs.ashbyhq.com.evil.com/openai/123','https://jobs.ashbyhq.com/notopenai/123',
                    'https://evil@jobs.ashbyhq.com/openai/123','http://jobs.ashbyhq.com/openai/123'):
            self.assertFalse(employer_origin(self.fixture(url=url)))
        self.assertFalse(employer_origin(self.fixture(source='Job board')))
    def test_distinguish_source_and_freshness(self):
        j=self.fixture()
        self.assertEqual(evidence(j,self.statuses(),self.now)['trustTier'],'Employer source')
        self.assertEqual(evidence(j,self.statuses(False),self.now)['sourceStatus'],'Cached / recheck original')
        self.assertEqual(evidence(self.fixture(source='X'),{},self.now)['trustTier'],'Community post')
    def test_possible_scams_not_claims(self):
        self.assertTrue(caution_signals(self.fixture(description='Pay a registration fee before applying.')))
        self.assertFalse(caution_signals(self.fixture(description='Never pay a registration fee.')))
        self.assertTrue(caution_signals(self.fixture(description='Send your one-time password now.')))
    def test_stable_id(self):
        self.assertEqual(job_id(self.fixture()),job_id(self.fixture(title='Renamed role')))
    def test_expired_job_removed_and_stale_filtered(self):
        j=self.fixture(expires=self.now)
        self.assertEqual(page(j,self.statuses(),self.now,True)[0],404)
        j=self.fixture()
        self.assertEqual(page(j,self.statuses(last=self.now-86401),self.now,True)[0],404)
    def test_job_page_escaped_and_stage_noindex(self):
        j=self.fixture(title='<script>bad</script>',description='</script><img src=x>')
        j.update(evidence(j,self.statuses(),self.now))
        status,typ,body,noindex=result({'jobs':[j],'sources':self.statuses()},{'view':['job'],'id':[job_id(j)]},self.now,False)
        self.assertEqual(status,200);self.assertTrue(noindex)
        self.assertIn(b'&lt;script&gt;',body);self.assertNotIn(b'<script>bad</script>',body)
        self.assertNotIn(b'<img src=x>',body)
        self.assertIn(b'noindex',body)
    def test_closed_or_random_id(self):
        status,_,_,noindex=result({'jobs':[],'sources':{}},{'view':['job'],'id':['bad']},self.now,True)
        self.assertEqual(status,404);self.assertTrue(noindex)
    def test_sitemap_only_current_first_party(self):
        j=self.fixture()
        self.assertIn(job_id(j),sitemap({'jobs':[j],'sources':self.statuses()},self.now))
        self.assertNotIn(job_id(j),sitemap({'jobs':[j],'sources':self.statuses(False)},self.now))
        self.assertNotIn(job_id(j),sitemap({'jobs':[dict(j,riskFlags=['Possible fee'])],'sources':self.statuses()},self.now))
    def test_schema_requires_complete_explicit_country(self):
        j=self.fixture()
        self.assertIsNone(job_schema(j))
        j.update(descriptionComplete=True,countries=['Nigeria'])
        self.assertEqual(job_schema(j)['applicantLocationRequirements'],[{'@type':'Country','name':'Nigeria'}])
        self.assertNotIn('baseSalary',job_schema(j))
    def test_wired_seed_no_breaking_shapes(self):
        d=snapshot();self.assertGreater(len(d['jobs']),0)
        self.assertTrue(all(j['jobId'] and j['trustTier'] for j in d['jobs']))
        cards=json.loads(feed_bytes(d,'view=cards'));board=json.loads(feed_bytes(d,'view=board'))
        self.assertEqual({j['url'] for j in cards['jobs']},{j['url'] for j in board['jobs']})
        self.assertNotIn('description',cards['jobs'][0])
