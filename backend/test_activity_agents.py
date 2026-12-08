import asyncio
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from backend import activity_agents as a
from backend.activity_fixture import FixtureModel,provider
from backend.test_chart_analysis import png

class ActivityTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.env=patch.dict(os.environ,{'MARKET_DB_PATH':self.temp.name+'/test.sqlite3'});self.env.start()
        a.SESSIONS.clear();a.JOBS.clear()
        self.demo=a.create_demo()
        self.rows=[]
        for batch in self.demo['cycles']:
            for row in batch:
                if row['status']!='missing_capture':
                    s=row['snapshot']
                    meta={'snapshot_id':s['snapshot_id'],'sha256':s['sha256'],'chart_range':s['capture_range']}
                    a.register_capture({'snapshot_id':s['snapshot_id'],'image':png(s)})
        self.cycles=a.demo_rows(self.demo['id']);self.cap=self.cycles[0][0]['capture_id']
    def tearDown(self):self.env.stop();self.temp.cleanup()
    async def test_real_sdk_tools_history_and_zero_probability(self):
        c=a.new_conversation()
        r=await a.chat(c['id'],'What does WAIT mean?',0,self.cap,FixtureModel(),provider,True)
        self.assertNotIn('error',r);self.assertEqual([t['tool'] for t in r['tools']],['read_decision_rules'])
        r=await a.chat(c['id'],'Assess this chart',1,self.cap,FixtureModel(),provider,True)
        self.assertNotIn('error',r);self.assertEqual(r['assessment']['probability'],0)
        r=await a.chat(c['id'],'Assess and compare',2,self.cycles[1][0]['capture_id'],FixtureModel(),provider,True)
        self.assertNotIn('error',r);self.assertEqual(len(r['previous_assessments']),1)
        self.assertIn(self.cycles[0][0]['cutoff'],r['answer'])
        other=a.new_conversation()
        r=await a.chat(other['id'],'Assess and compare',0,self.cap,FixtureModel(),provider,True)
        self.assertEqual(r['previous_assessments'],[])
    async def test_ambiguity_outage_wrong_turn(self):
        c=a.new_conversation()
        r=await a.chat(c['id'],'Should I wait?',0,None,FixtureModel(),provider,True)
        self.assertEqual(r['tools'],[])
        r=await a.chat(c['id'],'Assess',1,self.cap,FixtureModel('outage'),provider)
        self.assertIn('error',r)
        with self.assertRaises(a.ActivityError):await a.chat(c['id'],'Assess',0,self.cap,FixtureModel(),provider,True)
    async def test_scans_and_validation(self):
        settings=a.MonitorSettings(cycles=1)
        job={'budget':a.Budget(20),'settings':settings,'cycles':[]}
        await a.run_cycle(job,self.cycles[0],FixtureModel(),provider)
        self.assertEqual(len(job['cycles'][0]['assessments']),1)
        self.assertEqual(job['cycles'][0]['assessments'][0]['choice'],'wait')
        self.assertEqual(job['budget'].used,6) # scanner 2, decision 2, analyst/reviewer 2
        for mode in ['duplicate','wrong']:
            job={'budget':a.Budget(20),'settings':settings,'cycles':[]}
            with self.assertRaises(a.ActivityError):await a.run_cycle(job,self.cycles[0],FixtureModel(mode),provider)
            self.assertEqual(job['cycles'][0]['assessments'],[])
        job={'budget':a.Budget(20),'settings':a.MonitorSettings(threshold=100),'cycles':[]}
        await a.run_cycle(job,self.cycles[0],FixtureModel(),provider)
        self.assertEqual(job['cycles'][0]['status'],'empty')
        self.assertEqual(job['budget'].used,2)
    async def test_stop_and_limit_no_published_decision(self):
        c=a.start_monitor(self.demo['id'],a.MonitorSettings(cycles=1),FixtureModel('slow'),provider)
        a.stop_monitor(c['id']);await a.JOBS[c['id']]['task']
        self.assertEqual(a.job_view(c['id'])['status'],'stopped')
        c=a.start_monitor(self.demo['id'],a.MonitorSettings(cycles=1,call_limit=1),FixtureModel(),provider)
        await a.JOBS[c['id']]['task']
        self.assertEqual(a.job_view(c['id'])['model_calls'],1)
        self.assertEqual(a.job_view(c['id'])['status'],'error')
        with a.d.database() as db:self.assertEqual(db.execute('SELECT count(*) FROM decisions').fetchone()[0],0)
    async def test_invalid_capture_and_selection(self):
        with self.assertRaises(ValueError):a.register_capture({'snapshot_id':self.demo['cycles'][0][0]['snapshot_id'],'image':'not png'})
        with self.assertRaises(a.ActivityError):a.capture('absent')
        c=a.new_conversation()
        r=await a.chat(c['id'],'Assess',0,None,FixtureModel(),provider,True)
        self.assertIsNone(r['assessment'])
        rows=copy.deepcopy(self.cycles[0]);rows[0]['cutoff']='wrong'
        job={'budget':a.Budget(20),'settings':a.MonitorSettings(),'cycles':[]}
        with self.assertRaises(a.ActivityError):await a.run_cycle(job,rows,FixtureModel(),provider)

    async def test_monitor_advances_and_enforces_nested_budget(self):
        job=a.start_monitor(self.demo['id'],a.MonitorSettings(cycles=3,interval=1),FixtureModel(),provider)
        await a.JOBS[job['id']]['task']
        result=a.job_view(job['id'])
        self.assertEqual(result['status'],'completed')
        self.assertEqual([c['status'] for c in result['cycles']],['completed','empty','empty'])
        self.assertEqual(len(set(c['cutoff'] for c in result['cycles'])),3)
        job=a.start_monitor(self.demo['id'],a.MonitorSettings(cycles=1,call_limit=4),FixtureModel(),provider)
        await a.JOBS[job['id']]['task']
        result=a.job_view(job['id'])
        self.assertEqual(result['status'],'error');self.assertEqual(result['model_calls'],4)
        self.assertEqual(result['cycles'][0]['assessments'],[])

    async def test_rule_only_guard_malformed_provider_and_tool_timeout(self):
        c=a.new_conversation()
        r=await a.chat(c['id'],'Assess this chart',0,self.cap,FixtureModel(),provider,False)
        self.assertIn('not requested',r['error'])
        with a.d.database() as db:self.assertEqual(db.execute('SELECT count(*) FROM decisions').fetchone()[0],0)
        r=await a.chat(c['id'],'Assess this chart',0,self.cap,FixtureModel(),lambda p:{},True)
        self.assertIn('Chart assessment failed',r['error']);self.assertNotIn('assessment',r)
        def timeout(p):raise TimeoutError()
        r=await a.chat(c['id'],'Assess this chart',0,self.cap,FixtureModel(),timeout,True)
        self.assertIn('timeout',r['error'])
        self.assertEqual(a.SESSIONS[c['id']]['assessments'],[])

    async def test_new_ticker_does_not_compare_and_expiry(self):
        c=a.new_conversation()
        await a.chat(c['id'],'Assess',0,self.cap,FixtureModel(),provider,True)
        r=await a.chat(c['id'],'Assess and compare',1,self.cycles[0][1]['capture_id'],FixtureModel(),provider,True)
        self.assertEqual(r['previous_assessments'],[])
        a.SESSIONS[c['id']]['started']-=a.TTL+1
        with self.assertRaises(a.ActivityError):await a.chat(c['id'],'What does WAIT mean?',2,model=FixtureModel())

    async def test_counting_wrapper_preserves_real_provider_labels(self):
        # Controlled boundary substitution, not evidence of an actual provider call.
        with patch.dict(os.environ,{'OPENAI_API_KEY':'controlled-test-placeholder'}), patch.object(a.d,'openai_request',provider):
            tools=a.ChartTools(self.cap,a.Budget(4),[])
            await tools.read_decision_rules()
            await tools.assess_chart()
        with a.d.database() as db:
            result=json.loads(db.execute('SELECT result_json FROM decisions WHERE id=?',(tools.result['decision_id'],)).fetchone()[0])
        self.assertEqual(result['provider'],'openai')
        self.assertTrue(all(r['provider']=='openai' for r in result['roles'].values()))
        self.assertFalse(result['order_eligible']);self.assertFalse(result['execution_assessment']['eligible'])
