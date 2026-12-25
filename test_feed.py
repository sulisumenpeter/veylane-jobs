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
