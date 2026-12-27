import json
import unittest
from datetime import datetime, timezone
from unittest.mock import patch
import data_service as ds

class DataTests(unittest.TestCase):
    def test_chinese_fields_are_searchable_and_missing_growth_is_excluded(self):
        repos=[{'name':'a/b','stars':30,'introduction':'手机开发工具','useCases':'整理照片','growth':{}}, {'name':'c/d','stars':20,'introduction':'数据库','growth':{'daily':{'value':0}}}]
        self.assertEqual(ds.filter_repos(repos,'total',query='照片')[0]['name'],'a/b')
        self.assertEqual([r['name'] for r in ds.filter_repos(repos)],['c/d'])

    def test_new_projects_reject_future_dates(self):
        repos=[{'name':'a/b','stars':3,'createdAt':'2027-01-01T00:00:00Z','growth':{}}]
        self.assertEqual(ds.filter_repos(repos,'total',only_new=True,now=datetime(2026,12,27,tzinfo=timezone.utc)),[])

    def test_bad_remote_snapshot_cannot_replace_good_data(self):
        with self.assertRaises(ValueError): ds.validate({'repos':[]})
        with self.assertRaises(ValueError): ds.validate({'repos':[{'name':'x','stars':'invalid'}]})

    def test_failed_refresh_keeps_current_snapshot(self):
        with ds._lock:
            old=ds._state.copy()
            ds._state.update(data={'repos':[{'name':'a/b','stars':1}],'generatedAt':'2026-12-27T00:00:00Z'},running=True)
        try:
            with patch.object(ds,'_get',side_effect=TimeoutError('test')): ds._refresh()
            self.assertEqual(ds._state['data']['repos'][0]['stars'],1)
            self.assertFalse(ds._state['running'])
            self.assertIn('保留现有数据',ds._state['error'])
        finally:
            with ds._lock: ds._state.update(old)

    def test_every_bundled_project_has_two_explanation_fields(self):
        data=json.loads((ds.ROOT/'data/dashboard.json').read_text(encoding='utf-8'))
        self.assertGreater(len(data['repos']),700)
        self.assertTrue(all(r.get('introduction') and r.get('useCases') and r.get('explanationSource') for r in data['repos']))

if __name__=='__main__': unittest.main()
