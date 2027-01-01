import unittest
from render import desk_navigation


class Navigation(unittest.TestCase):
    def test_routes(self):
        for slug in 'fitness coach plan journal skills 6pack training fuel learn relax habits'.split():
            key = 'coach-tool' if slug == 'coach' else slug
            nav = desk_navigation('Vital-OS/' + slug + '-dev')
            self.assertIn('?product=' + key + '#delivery', nav)
            self.assertIn('#pm-product/' + key, nav)
            self.assertEqual('Produktdashboard' in nav, slug in ('fitness', 'coach'))

    def test_other_repositories(self):
        for name in ('Vital-OS/dashboards', 'example/plan-dev', 'Vital-OS/../foo-dev'):
            self.assertEqual(desk_navigation(name), '')
