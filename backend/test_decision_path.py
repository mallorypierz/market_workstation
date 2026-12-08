"""Part 4.3 proposal-only boundaries; controlled providers, no credentials/network."""
import asyncio
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
import urllib.error
from unittest.mock import patch, MagicMock

from backend import decisions as d, decision_review as review, paper
from backend.decision_fixture import build
from backend.recorder import connect
from backend.test_decisions import ledger


def answer(name, value):
    return {'model':'controlled-model', 'answers':[{'name':name,'type':'choice','choice':value}]}


class DecisionPathTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory()
        self.path=Path(self.folder.name)/'decisions.sqlite3'
        self.db=connect(self.path); self.snapshot=build(self.db)
    def tearDown(self):
        self.db.close(); self.folder.cleanup()
    def run_case(self, snapshot=None, action='buy', verdict='accept', analyst=None, reviewer=None, request=None):
        snapshot=snapshot or self.snapshot
        before=ledger(self.db); frozen=d.get_snapshot(self.db,snapshot['snapshot_id']);calls=[]
        def provider(payload):
            calls.append(copy.deepcopy(payload))
            response=(reviewer if reviewer is not None else answer('review_verdict',verdict)) if payload['questions'][0]['name']=='review_verdict' else (analyst if analyst is not None else answer('paper_action',action))
            if isinstance(response, Exception): raise response
            # A provider can alter its local input; this must not mutate server-owned facts.
            if isinstance(payload['input'],list):payload['input'][0]['content'][0]['data']['snapshot']['account']['cash_cents']=999999
            return response
        with patch('backend.paper.execute',side_effect=AssertionError('Proposal route executed an order')):
            result=review.run(self.db,request or {'snapshot_id':snapshot['snapshot_id']},provider)
        self.assertEqual(ledger(self.db),before)
        self.assertEqual(d.get_snapshot(self.db,snapshot['snapshot_id']),frozen)
        self.assertEqual(d.get_decision(self.db,result['decision_id']),result)
        self.assertEqual(result['snapshot_sha256'],frozen['sha256'])
        self.assertEqual(result['model'],d.MODEL);self.assertEqual(result['provider'],'controlled-test')
        self.assertFalse(result['order_created'])
        return result,calls
    def variant(self, *, cash=100000, shares=0, signal='up', application=False, **fields):
        s=copy.deepcopy(self.snapshot);s.update(fields)
        s['account'].update(cash_cents=cash,cash=cash/100,shares=shares)
        s['indicators']['at_candle']['signal']=signal
        if application:s.update(kind='application',order_eligible=True)
        return d.save_snapshot(self.db,s)

    def test_policy_matrix_and_precise_reasons(self):
        for action,shares,signal,cash,valid in [
            ('buy',0,'up',100000,True),('buy',0,None,100000,False),('buy',0,'down',100000,False),
            ('buy',0,'up',1,False),('sell',0,'down',100000,False),('sell',2,'down',100000,True),
            ('close',2,'down',100000,True),('close',0,'down',100000,False),
            ('hold',2,None,100000,True),('hold',2,'down',100000,False),
            ('wait',0,'up',100000,True),('wait',2,None,100000,False)]:
            with self.subTest(action=action,shares=shares,signal=signal,cash=cash):
                r,_=self.run_case(self.variant(cash=cash,shares=shares,signal=signal),action=action)
                self.assertEqual(r['final_check']['passed'],valid)
                self.assertFalse(r['order_eligible']) # Constructed provenance never promoted.
                if not valid:self.assertNotEqual(r['final_check']['reason'],'Python account, strategy or evidence rules failed')
        r,_=self.run_case(verdict='reject_unsupported_signal')
        self.assertIn('reject_unsupported_signal',r['final_check']['reason'])

    def test_bad_outputs_refusals_timeout_unavailable(self):
        for response,status in [([], 'malformed_answer'),({},'malformed_answer'),
            ({'answers':[]},'malformed_answer'),(answer('wrong','buy'),'malformed_answer'),
            (answer('paper_action','borrow'),'malformed_answer'),(answer('paper_action',{}),'malformed_answer'),
            ({'answers':[{'name':'paper_action','type':'refusal'}]},'refused'),
            (TimeoutError('private detail'),'timeout'),(RuntimeError('private detail'),'provider_error')]:
            with self.subTest(status=status,response=str(response)):
                r,calls=self.run_case(analyst=response)
                self.assertEqual(r['status'],status);self.assertEqual(len(calls),1)
                self.assertIn(status,r['final_check']['reason']);self.assertFalse(r['order_eligible'])
                self.assertNotIn('private detail',json.dumps(r))
        for value,status in [(answer('wrong','accept'),'review_malformed_answer'),
            (TimeoutError(),'review_timeout'),(RuntimeError(),'review_provider_error'),
            ({'answers':[{'name':'review_verdict','type':'refusal'}]},'review_refused')]:
            r,_=self.run_case(reviewer=value);self.assertEqual(r['status'],status);self.assertFalse(r['order_eligible'])

    def test_wire_invalid_json_and_transport_errors(self):
        before=ledger(self.db)
        for raw in [b'{',b'NaN',b'{"answers":[],"answers":[]}',b'x'*2_000_001]:
            reply=MagicMock();reply.__enter__.return_value.read.return_value=raw
            with patch.dict(os.environ,{'OPENAI_API_KEY':'controlled-only'}),patch('urllib.request.urlopen',return_value=reply):
                result=review.run(self.db,{'snapshot_id':self.snapshot['snapshot_id']})
            self.assertEqual(result['status'],'malformed_answer')
            self.assertEqual(d.get_decision(self.db,result['decision_id']),result)
            self.assertEqual(ledger(self.db),before);self.assertFalse(result['order_eligible'])
        for error in [urllib.error.URLError('offline'),urllib.error.HTTPError('https://api.openai.com',503,'offline',{},None)]:
            with patch.dict(os.environ,{'OPENAI_API_KEY':'controlled-only'}),patch('urllib.request.urlopen',side_effect=error):
                with self.assertRaises(d.ProviderFailure) as caught:d.openai_request(d.provider_request(self.snapshot))
            self.assertEqual(caught.exception.status,'provider_error')

    def test_freshness_at_response_and_historical_policy(self):
        s=self.variant(application=True)
        for stamp,fresh in [('2026-11-09T14:34:59Z',False),('2026-11-09T14:35:01Z',True),('2026-11-09T14:37:00Z',True),('2026-11-09T14:37:00.000001Z',False)]:
            with patch('backend.paper.now',return_value=stamp):r,_=self.run_case(s)
            self.assertTrue(r['final_check']['passed']) # Historical policy is separate from current eligibility.
            self.assertEqual(r['order_eligible'],fresh);self.assertEqual(r['execution_assessment']['fresh'],fresh)
        with patch('backend.paper.now',return_value='2026-11-09T14:35:01Z'),patch.dict(os.environ,{'MARKET_DECISION_MAX_AGE_SECONDS':'bad'}):
            r,_=self.run_case(s)
        self.assertFalse(r['order_eligible'])

    def test_incomplete_warmup_future_no_calls_and_payload_bounds(self):
        for stamp in ['2026-11-09T14:30:00Z','2026-11-09T14:40:00Z']:
            with patch('backend.paper.now',return_value='2026-11-09T14:35:01Z'):
                s=d.create_snapshot(self.db,{'candle_timestamp':stamp})
            r,calls=self.run_case(s);self.assertEqual(r['status'],'missing_input');self.assertEqual(calls,[])
            self.assertTrue(any(reason in r['final_check']['reason'] for reason in s['reasons']))
        s=self.variant(extra_context='x'*262145)
        r,calls=self.run_case(s);self.assertEqual(r['status'],'input_too_large');self.assertEqual(calls,[])
        self.assertEqual(r['roles']['analyst']['call_count'],0)
        nested={}
        for _ in range(33): nested={'next':nested}
        for data in [nested,{'values':[0]*10001}]:
            with self.assertRaises(d.ProviderFailure) as error:
                d.validate_provider_payload({'input':[{'content':[{'type':'input_json','data':data}]}]})
            self.assertEqual(error.exception.status,'input_too_large')

    def test_response_becomes_stale_while_reviewer_runs(self):
        s=self.variant(application=True);before=ledger(self.db)
        with patch('backend.paper.now',return_value='2026-11-09T14:35:01Z') as clock:
            def provider(payload):
                if payload['questions'][0]['name']=='review_verdict':
                    clock.return_value='2026-11-09T14:37:01Z'
                    return answer('review_verdict','accept')
                return answer('paper_action','buy')
            r=review.run(self.db,{'snapshot_id':s['snapshot_id']},provider)
        self.assertTrue(r['final_check']['passed']);self.assertFalse(r['order_eligible'])
        self.assertIn('Decision context is stale',r['execution_assessment']['reasons'])
        self.assertEqual(ledger(self.db),before)

    def test_client_and_provider_facts_cannot_replace_snapshot(self):
        malicious={**answer('paper_action','buy'),'snapshot':{'cash_cents':999999},'execute':'buy','rationale':'<script>placeOrder()</script>'}
        r,calls=self.run_case(analyst=malicious,request={'snapshot_id':self.snapshot['snapshot_id'],'account':{'cash_cents':999999},'order_size':1000,'instructions':'execute now'})
        self.assertEqual(json.loads(calls[0]['input']),self.snapshot)
        self.assertEqual(calls[1]['input'][0]['content'][0]['data']['snapshot'],self.snapshot)
        self.assertEqual(r['proposal']['quantity'],1);self.assertNotIn('placeOrder',json.dumps(r))
        self.assertEqual(r['roles']['analyst']['returned_model'],'controlled-model')

    def test_pending_activity_is_causal_and_conservative(self):
        # Replay establishes a submission receipt boundary within the selected history.
        paper.start_replay(self.db,account_id='replay-pending',symbol='AAPL',start='2026-11-09T14:30:00Z',end='2026-11-09T14:40:00Z',snapshot_cutoff=7,step=5)
        order=paper.execute(self.db,request_id='pending-at-close',action='buy',quantity=1,account_id='replay-pending')
        paper.advance_replay(self.db,'replay-pending',6) # actual fill is after selected close
        request={'account_id':'replay-pending','candle_timestamp':'2026-11-09T14:34:00Z'}
        before=ledger(self.db);s=d.create_snapshot(self.db,request)
        pending=s['account']['pending_activity']['accepted_without_visible_fill']
        self.assertEqual([o['id'] for o in pending],[order['id']]);self.assertEqual(s['account']['shares'],0)
        self.assertEqual(s['account']['cash_cents'],100000);self.assertEqual(ledger(self.db),before)
        # Future mutable status is never projected into the earlier snapshot.
        self.db.execute("UPDATE paper_orders SET status='rejected',rejection_reason='later cancellation' WHERE id=?",(order['id'],));self.db.commit()
        again=d.create_snapshot(self.db,request)
        self.assertEqual(again['account'],s['account'])

    def test_http_malformed_requests_and_persisted_proposal_only(self):
        from backend.main import app
        async def request(raw):
            sent=[]
            async def receive():return {'type':'http.request','body':raw,'more_body':False}
            async def send(message):sent.append(message)
            await app({'type':'http','asgi':{'version':'3.0'},'http_version':'1.1','method':'POST','path':'/api/decisions','raw_path':b'/api/decisions','query_string':b'','root_path':'','scheme':'http','headers':[(b'content-type',b'application/json')],'server':('127.0.0.1',8000),'client':('127.0.0.1',1)},receive,send)
            return sent[0]['status'],json.loads(b''.join(x.get('body',b'') for x in sent[1:]))
        before=ledger(self.db)
        with patch.dict(os.environ,{'MARKET_DB_PATH':str(self.path)}),patch('backend.decisions.openai_request',side_effect=AssertionError('No network')):
            for raw in [b'{',b'"wrong"',b'42']:
                status,_=asyncio.run(request(raw));self.assertEqual(status,422)
            status,r=asyncio.run(request(b'{}'));self.assertEqual(status,200);self.assertEqual(r['status'],'missing_input')
        self.assertEqual(ledger(self.db),before)
