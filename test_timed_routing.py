import json
import unittest
from pathlib import Path
from timed_routing import simulate,compare
from traffic_distribution import run


class TimedRoutingTests(unittest.TestCase):
    def test_capacity_health_and_conservation(self):
        data=json.loads((Path(__file__).parent/'examples/timed.json').read_text())
        for result in run(data)['timed_routing'].values():
            self.assertEqual(result['requests'],6)
            self.assertEqual(result['drop_reasons'],{'saturated':1,'unavailable':1})
            self.assertEqual(result['completed'],4)
            self.assertTrue(result['conservation'])
            self.assertEqual(result['makespan'],8)
            self.assertTrue(all(s['peak_active']<=s['capacity'] for s in result['services'].values()))

    def test_completion_precedes_same_timestamp_arrival(self):
        events=[{'time':0,'type':'request','id':'a','duration':3},{'time':3,'type':'request','id':'b','duration':2}]
        result=simulate({'s':1},{'s':1},events,'least_connections')
        self.assertEqual([e['type'] for e in result['trace']],['assigned','completed','assigned','completed'])
        self.assertEqual(result['services']['s']['utilization'],1)

    def test_weighted_distribution_and_validation(self):
        events=[{'time':0,'type':'request','id':str(i),'duration':1} for i in range(6)]
        result=simulate({'a':2,'b':1},{'a':6,'b':6},events,'smooth_weighted')
        self.assertEqual(result['services']['a']['assigned'],4)
        self.assertEqual(result['services']['b']['assigned'],2)
        with self.assertRaises(ValueError):simulate({'a':1},{'a':2},events+[events[0]],'least_connections')
        with self.assertRaises(ValueError):simulate({'a':0},{'a':1},[],'least_connections')


if __name__=='__main__':unittest.main()
