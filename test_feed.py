import unittest
from unittest.mock import Mock, patch

import server


class FreshnessTests(unittest.TestCase):
    now = 1800000000

    def role(self, age=0, expiry=0):
        return server.job('AI Engineer', 'Example', 'https://example.org/job', 'Lagos',
                          self.now-age, expires=expiry)

    def test_window_and_deadlines(self):
        self.assertTrue(server.current(self.role(server.MAX_AGE-1), self.now))
        for job in (self.role(server.MAX_AGE), self.role(-1), self.role(self.now),
                    self.role(expiry=self.now), self.role(server.MAX_AGE+1, self.now+86400)):
            self.assertFalse(server.current(job, self.now))

    def test_reposted_and_closed_roles(self):
        end = server.deadline({'closingDate': '2022-04-30'})
        for text in ('Deadline: 30 April 2022', 'Deadline to apply: April 30th, 2022',
                     'Closing date: 2022-04-30', 'Deadline:30th April,2022'):
            self.assertEqual(server.listing_expiry(self.now, text), end)
            self.assertEqual(server.listing_expiry(end-100, text), end-100)
        self.assertEqual(server.listing_expiry(0, 'This job has expired.'), 1)

    def test_refresh_and_cached_results(self):
        feeds = {'Test': lambda: [self.role(server.MAX_AGE-20), self.role(server.MAX_AGE+1)]}
        with patch.object(server, 'feeds', feeds), patch.object(server.time, 'time', return_value=self.now) as clock:
            data = server.build_feed({'jobs': [], 'sources': {}})
            self.assertEqual(len(data['jobs']), 1)
            feeds['Test'] = lambda: []
            self.assertFalse(server.build_feed(data)['jobs'])
            feeds['Test'] = Mock(side_effect=OSError('offline'))
            clock.return_value += 21
            self.assertFalse(server.build_feed(data)['jobs'])
            server.prune(data, clock.return_value)
            self.assertFalse(data['jobs'])
            self.assertEqual(data['sources']['Test']['count'], 0)


class IndependentSourceTests(unittest.TestCase):
    now = 1800000000

    def test_board_location_and_freshness(self):
        def item(title, age, text):
            stamp = server.datetime.datetime.fromtimestamp(
                self.now-age, server.datetime.timezone.utc).strftime('%a, %d %b %Y %H:%M:%S GMT')
            return f"""<item><title>{title} at Example</title><job:company>Example</job:company>
            <job:location>Remote</job:location><pubDate>{stamp}</pubDate>
            <link>https://example.org/job</link><description>{text}</description></item>"""

        rss = ('<rss xmlns:job="urn:job"><channel>'
               + item('AI Engineer', 10, 'Work from anywhere in the world')
               + item('ML Engineer', 10, 'Work from anywhere. Must reside in France.')
               + item('AI Researcher', server.MAX_AGE, 'Remote')
               + item('Industrial Automation Engineer', 10, 'Remote')
               + '</channel></rss>')
        with patch.object(server, 'get', return_value=rss), patch.object(server.time, 'time', return_value=self.now):
            jobs = server.collect('MoAIJobs')
        self.assertEqual([(j['title'], j['region']) for j in jobs],
                         [('AI Engineer', 'Worldwide'), ('ML Engineer', '')])

    def test_founder_post_excludes_applicants_and_replies(self):
        story = dict(author='whoishiring', title='Ask HN: Who is hiring? (January)',
                     objectID='100', created_at_i=self.now)
        post = dict(id=101, author='founder', created_at_i=self.now,
                    text='Example | AI Engineer | Remote (US) | Full-time')
        thread = {'children': [dict(post, children=[post]), dict(post, deleted=True),
                               dict(post, text='Seeking work | AI Engineer | Remote')]}
        with patch.object(server, 'get', side_effect=[{'hits':[story]},thread]), patch.object(server.time, 'time', return_value=self.now):
            jobs = list(server.founder_posts())
        self.assertEqual([j['url'] for j in jobs], ['https://news.ycombinator.com/item?id=101'])
        self.assertEqual(jobs[0]['location'], 'Remote (US)')


class SocialSourceTests(unittest.TestCase):
    def test_linkedin_requires_location_and_date(self):
        card = """<li><a href="https://ng.linkedin.com/jobs/view/role-121?tracking=123"></a>
        <h3 class="base-search-card__title">AI Engineer</h3>
        <h4 class="base-search-card__subtitle"><a>Example</a></h4>
        <span class="job-search-card__location">Lagos, Nigeria</span>
        <time datetime="2026-12-22"></time></li>"""
        page = card + card.replace('datetime', 'unknown') + card.replace('Lagos, Nigeria', 'France')
        with patch.object(server, 'get', return_value=page):
            jobs = list(server.linkedin_jobs())
        self.assertEqual([j['url'] for j in jobs], ['https://ng.linkedin.com/jobs/view/role-121'])

    def test_social_hiring_posts(self):
        stamp = '2026-12-22T08:00:00Z'
        post = 'Hiring: Virtual Assistant\nLocation: Ghana'
        self.assertIsNone(server.hiring_post('Virtual assistant for hire', 'https://example.org', stamp, 'Example'))
        self.assertIsNone(server.hiring_post(post, 'https://example.org', None, 'Example'))
        with patch.dict(server.os.environ, X_BEARER_TOKEN='sample', IG_ACCESS_TOKEN='sample',
                        IG_USER_ID='12', IG_JOB_HASHTAG_IDS='34'):
            with patch.object(server, 'social_api', return_value={
                'data': [dict(id='44', text=post, created_at=stamp, author_id='75')],
                'includes': {'users':[dict(id='75', username='example')]}}):
                self.assertEqual(next(server.x_posts())['url'], 'https://x.com/example/status/44')
            with patch.object(server, 'social_api', return_value={'data': [
                    dict(caption=post, timestamp=stamp, permalink='https://www.instagram.com/p/example/')]}):
                job = next(server.instagram_posts())
                self.assertEqual((job['title'], job['location']), ('Virtual Assistant', 'Ghana'))


class RemoteTaskTests(unittest.TestCase):
    def test_specific_categories(self):
        examples = {
            'AI Annotation': ['AI Data Annotator', 'Image Labelling', 'Video Annotation Specialist'],
            'AI Training & Evaluation': ['AI Training Generalist', 'Generalist AI Trainer',
                                         'AI Language Evaluator', 'Search Quality Rater'],
            'AI Voice Training': ['Voice Actor - AI Trainer', 'AI Voice Recording', 'Audio Transcriptionist'],
            'Data Entry': ['Data Entry Clerk', 'Data Capture Operator']}
        for category,titles in examples.items():
            for title in titles:
                self.assertEqual(server.task_category(title, ''), category)
        self.assertIsNone(server.task_category('HR Generalist', 'Human resources'))

    def test_remote_gate(self):
        job = server.job('Voice Recording Specialist', 'RWS', 'https://jobs.lever.co/rws/test',
                         'Morocco', 1800000000, mode='Remote')
        self.assertTrue(server.remote_task(job, 'RWS TrainAI'))
        for text in ['Recording at a client-approved studio', 'Hybrid role', 'On-site orientation',
                     'Please pay a registration fee', 'Message us on Telegram', 'Not fully remote']:
            self.assertFalse(server.remote_task(dict(job, description=text), 'RWS TrainAI'))
        self.assertFalse(server.remote_task(dict(job, mode=''), 'RWS TrainAI'))
        self.assertFalse(server.remote_task(job, 'Instagram'))

    def test_no_fallback_to_generic_ai(self):
        name = 'RWS TrainAI'
        job = server.job('AI Data Annotator', 'RWS', 'https://jobs.lever.co/rws/test',
                         'Remote', int(server.time.time()), description='On-site training required')
        with patch.dict(server.feeds, {name:lambda:[job]}):
            self.assertEqual(server.collect(name), [])


class FeedViewTests(unittest.TestCase):
    def test_home_metadata_and_complete_board(self):
        role = server.job('Data Entry Clerk', 'Example', 'https://example.org/job',
                          'Nigeria', 1800000000, description='Full details', expires=1800000600)
        role.update(source='Example', category='Data Entry', sponsor='Visa sponsorship available.')
        data = dict(updated=1800000000, jobs=[role], sources={'Example':dict(last=1800000000,ok=True,count=1)})
        home = server.json.loads(server.feed_bytes(data, 'view=cards'))
        self.assertEqual(home['sources'],data['sources'])
        self.assertNotIn('description',home['jobs'][0])
        self.assertEqual(home['jobs'][0]['sponsor'],role['sponsor'])
        for key in ('category','source','posted','expires','company','url','title','logo','location'):
            self.assertEqual(home['jobs'][0][key], role[key])
        for view in ('view=board',''):
            self.assertEqual(server.json.loads(server.feed_bytes(data,view)),data)

class CustomerSuccessMarketTests(unittest.TestCase):
    now=1800000000
    def candidate(self,title,place,mode='Remote',body=''):
        return server.job(title,'Example','https://jobs.ashbyhq.com/example/role',place,self.now,mode=mode,description=body)
    def test_roles_and_regions_are_additive(self):
        fixtures=[('Customer Success Engineer','Berlin','Europe'),('Customer Success Engineer - AI Agents','Nairobi','Africa'),('Technical Customer Success Engineer','Davao','Asia'),('Customer Success Engineer (Contract)','Brasília','Latin America'),('Senior Customer Success Engineer','Toronto','North America'),('Customer Success Engineering','Sydney','Oceania'),('AI Engineer','Lagos','Africa'),('Virtual Assistant','Nigeria','Africa')]
        for title,place,region in fixtures:
            with patch.dict(server.feeds,{'Example':lambda: [self.candidate(title,place)]}),patch.object(server.time,'time',return_value=self.now):
                result=server.collect('Example')
            self.assertEqual(len(result),1)
            self.assertIn(region,result[0]['markets'])
            if server.customer_success(title):self.assertEqual(result[0]['category'],'Customer Success Engineer')
            else:self.assertNotEqual(result[0]['category'],'Customer Success Engineer')
        for title in ('Customer Success Manager','Customer Support Representative','Sales Engineer'):
            self.assertFalse(server.customer_success(title))
    def test_worldwide_is_not_assumed_for_remote(self):
        for location,desc,expected in [('Worldwide','Open worldwide',list(server.market_order)),('Remote','Our headquarters is in Berlin',[]),('Worldwide','Must reside in France',[]),('Africa-wide','Remote', ['Africa']),('EMEA','', ['Africa','Europe','Asia']),('Brazil / Argentina / Philippines','',['Asia','Latin America']),('Papua New Guinea','',['Oceania'])]:
            job=self.candidate('Customer Success Engineer',location,body=desc)
            job.update(source='Example')
            server.eligibility(job)
            self.assertEqual(job['markets'],expected,(location,desc))
    def test_ashby_secondary_locations_and_role_isolation(self):
        rows=[dict(title='Customer Success Engineer',location='Brazil',secondaryLocations=[{'location':'Philippines'},{'location':'Germany'}],publishedAt='2026-12-10T00:00:00Z',employmentType='FullTime',workplaceType='Remote',jobUrl='https://jobs.ashbyhq.com/example/cse',descriptionPlain='Technical support'),dict(title='Software Engineer',location='United States',publishedAt='2026-12-10T00:00:00Z',employmentType='FullTime',workplaceType='Remote',jobUrl='https://jobs.ashbyhq.com/example/swe')]
        with patch.object(server,'get',return_value={'jobs':rows}):
            result=list(server.ashby('example','Example',only_cse=True))
        self.assertEqual(len(result),1)
        self.assertEqual(server.hiring_markets(result[0]),['Europe','Asia','Latin America'])
    def test_card_payload_preserves_markets(self):
        j=self.candidate('Customer Success Engineer','Africa')
        j.update(source='Example',category='Customer Success Engineer',markets=['Africa'],directEmployer=True)
        data={'jobs':[j],'sources':{},'updated':self.now}
        result=server.json.loads(server.feed_bytes(data,'view=cards'))['jobs'][0]
        self.assertEqual(result['markets'],['Africa'])
        self.assertTrue(result['directEmployer'])
    def test_deduplication_prefers_direct_employer(self):
        a=self.candidate('Customer Success Engineer, MEA','Saudi Arabia')
        a.update(category='Customer Success Engineer',source='Himalayas Regional CSE',directEmployer=False)
        b=dict(a,location='Remote, KSA',source='Example',directEmployer=True,url='https://job-boards.greenhouse.io/example/jobs/123')
        jobs=[];seen={}
        server.add_unique(a,jobs,seen);server.add_unique(b,jobs,seen)
        self.assertEqual(jobs,[b])
        separate=dict(b,location='Japan',url='https://job-boards.greenhouse.io/example/jobs/124')
        server.add_unique(separate,jobs,seen)
        self.assertEqual(len(jobs),2)
