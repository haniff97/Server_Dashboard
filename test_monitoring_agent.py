import json
import os
import tempfile
import time
import unittest
from unittest.mock import patch, Mock
from concurrent.futures import ThreadPoolExecutor
from services import monitoring_agent as agent

class MonitoringTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, MONITOR_CACHE_DIR=self.temp.name, DEEPSEEK_API_KEY='test')
        self.env.start()
        agent._write('snapshot.json', {'timestamp':time.time(),'server':{'cpu_percent':20}})
    def tearDown(self):
        self.env.stop(); self.temp.cleanup()
    @patch.object(agent.requests,'post')
    def test_concurrent_requests_share_one_report(self,post):
        response=Mock();response.json.return_value={'choices':[{'message':{'content':'Healthy'}}]};post.return_value=response
        with ThreadPoolExecutor(max_workers=4) as pool:
            reports=list(pool.map(agent.analyze,['server','network','plugs','telegram']))
        self.assertEqual(reports,['Healthy']*4)
        self.assertEqual(post.call_count,1)
    @patch.object(agent.requests,'post',side_effect=RuntimeError('offline'))
    def test_failure_preserves_last_report_and_backs_off(self,post):
        agent._write('report.json',{'text':'Previous report','attempt_at':0})
        self.assertEqual(agent.analyze(),'Previous report')
        self.assertEqual(agent.analyze(),'Previous report')
        self.assertEqual(post.call_count,1)
    @patch.object(agent.requests,'post')
    def test_stale_snapshot_does_not_call_ai(self,post):
        agent._write('snapshot.json',{'timestamp':0})
        self.assertIn('stale',agent.analyze())
        post.assert_not_called()
    def test_thresholds(self):
        self.assertEqual(agent.anomalies({'server':{'cpu_percent':20}}),[])
        self.assertIn('memory_percent',agent.anomalies({'server':{'memory_percent':95}}))

if __name__=='__main__': unittest.main()
