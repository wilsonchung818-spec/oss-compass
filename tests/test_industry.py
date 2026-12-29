import unittest
from industry import industry_for,scenario_for,validate_config
class IndustryTests(unittest.TestCase):
    def test_specific_industry_beats_ai_keyword(self):
        self.assertEqual(industry_for({'name':'a/b','description':'AI trading backtesting'}),'金融与量化')
    def test_manual_override_wins(self):
        self.assertEqual(industry_for({'name':'a/b','description':'LLM'},{'a/b':'其他'}),'其他')
    def test_config_round_trip_preserves_assigned_custom_category(self):
        config=validate_config({'categories':['AI 与数据智能'],'assignments':{'a/b':'我的行业'}})
        self.assertIn('我的行业',config['categories'])
        with self.assertRaises(ValueError):validate_config({'categories':[]})
    def test_scenario_requires_matching_evidence(self):
        self.assertEqual(scenario_for({'name':'a/b','description':'vector knowledge base'}),'知识库与 RAG')
