"""Controlled Part 4.3 orchestration and current-ledger checks, using the existing simulator."""
from contextlib import contextmanager
from datetime import datetime
import json
import os
import unittest
from unittest.mock import patch
from backend import automation as a, paper, decisions, test_automation as fixtures
from backend.recorder import connect, record
from backend.test_chart_analysis import png


@contextmanager
def fixture():
    f=fixtures.AutomationTests()
    with patch.dict(os.environ,{'MARKET_PAPER_ORDER_SIZE':'1'}):
        f.setUp()
        try:yield f
        finally:f.tearDown()


def provider(action='buy', verdict='accept'):
    def reply(p):
        if p['questions'][0]['name']=='review_verdict':
            return {'answers':[{'name':'review_verdict','type':'choice','choice':verdict}]}
        s=p['input'][0]['content'][0]['data']
        return {'answers':[{'name':n,'type':'choice','choice':v} for n,v in
            [('action',action),('crossover',s['indicators']['at_candle']['signal'] or 'none'),('evidence','sufficient')]]}
    return reply


class AutomationPathTests(unittest.TestCase):
    def test_buy_close_known_equity_and_no_duplicate_after_restart(self):
        with fixture() as f:
            buy=f.approved();self.assertEqual(f.db.execute('SELECT COUNT(*) FROM paper_fills').fetchone()[0],0)
            f.now.return_value=fixtures.at('14:35:10');f.quote(20,'14:35:10');paper.process_live(f.db)
            self.assertEqual(a.state(f.db,f.c['id'])['valuation']['equity'],1000)
            f.quote(7,'14:35:50');f.quote(1,'14:36:50');f.now.return_value=fixtures.at('14:37:01');paper.process_live(f.db)
            close=a.reserve(f.db,f.c['id'],{'generation':f.c['generation'],'candle_timestamp':fixtures.at('14:36:00')})
            self.assertEqual(close['snapshot']['indicators']['at_candle']['signal'],'down')
            close=a.submit(f.db,close['id'],{'image':png(close['snapshot'])},provider('close'))
            self.assertEqual(close['status'],'pending')
            f.now.return_value=fixtures.at('14:37:10');f.quote(25,'14:37:10');paper.process_live(f.db)
            state=a.state(f.db,f.c['id'])
            self.assertEqual((state['account']['cash_cents'],state['valuation']['equity'],state['valuation']['realized'],state['valuation']['unrealized']),(100500,1005,5,0))
            for job in (buy,close):a.apply(f.db,job['id'])
            a.startup(f.db);paper.process_live(f.db)
            for job in (buy,close):a.apply(f.db,job['id'])
            self.assertEqual(f.db.execute('SELECT COUNT(*) FROM paper_fills').fetchone()[0],2)
            self.assertEqual(paper.account(f.db,'live')['cash_cents'],100000)
            self.assertTrue(all(j['fill']['receipt_id']>j['order']['after_receipt'] for j in a.state(f.db,f.c['id'])['jobs']))

    def test_wait_veto_malformed_and_missing_image(self):
        for mode in ('wait','veto','malformed','missing'):
            with self.subTest(mode=mode),fixture() as f:
                j=f.reserve()
                p=provider('wait') if mode=='wait' else provider(verdict='reject_unsupported_signal') if mode=='veto' else (lambda _: {'answers':[]}) if mode=='malformed' else provider()
                r=a.submit(f.db,j['id'],{'image':None if mode=='missing' else png(j['snapshot'])},p)
                self.assertEqual(r['status'],'no_order' if mode=='wait' else 'skipped')
                self.assertTrue(r['reason']);self.assertEqual(f.db.execute('SELECT COUNT(*) FROM paper_orders').fetchone()[0],0)
                self.assertEqual(paper.account(f.db,'automation-test')['cash_cents'],100000)

    def test_no_signal_wait_and_unfinished_candle(self):
        with fixture() as f:
            f.quote(7,'14:35:50')
            with self.assertRaisesRegex(ValueError,'forming'):
                a.reserve(f.db,f.c['id'],{'generation':f.c['generation'],'candle_timestamp':fixtures.at('14:35:00')})
            f.now.return_value=fixtures.at('14:36:01')
            j=a.reserve(f.db,f.c['id'],{'generation':f.c['generation'],'candle_timestamp':fixtures.at('14:35:00')})
            self.assertIsNone(j['snapshot']['indicators']['at_candle']['signal'])
            r=a.submit(f.db,j['id'],{'image':png(j['snapshot'])},provider('wait'))
            self.assertEqual(r['status'],'no_order')

    def test_pending_order_created_during_review_blocks_submission(self):
        with fixture() as f:
            j=f.reserve()
            def p(payload):
                if payload['questions'][0]['name']=='review_verdict':
                    db=connect(f.path)
                    try:paper.execute(db,request_id='manual-during-review',action='buy',quantity=1,account_id='automation-test')
                    finally:db.close()
                return provider()(payload)
            r=a.submit(f.db,j['id'],{'image':png(j['snapshot'])},p)
            self.assertEqual(r['status'],'skipped');self.assertIn('Another order',r['reason'])
            self.assertEqual(f.db.execute('SELECT COUNT(*) FROM paper_orders').fetchone()[0],1)

    def test_cash_changes_during_review_and_shares_before_fill(self):
        with fixture() as f:
            j=f.reserve()
            def p(payload):
                if payload['questions'][0]['name']=='review_verdict':
                    db=connect(f.path)
                    try:
                        paper.execute(db,request_id='manual-spend',action='buy',quantity=50,account_id='automation-test')
                        stamp=fixtures.at('14:35:10');f.now.return_value=stamp
                        record(db,{'id':'AAPL','price':20,'time':str(int(datetime.fromisoformat(stamp).timestamp()*1000)),'test_data':'concurrent manual fill'},stamp)
                        paper.process_live(db)
                    finally:db.close()
                return provider()(payload)
            r=a.submit(f.db,j['id'],{'image':png(j['snapshot'])},p)
            self.assertEqual(r['status'],'skipped');self.assertEqual(r['reason'],'Insufficient current cash')
        with fixture() as f:
            f.approved();f.now.return_value=fixtures.at('14:35:10');f.quote(20,'14:35:10');paper.process_live(f.db)
            f.quote(7,'14:35:50');f.quote(1,'14:36:50');f.now.return_value=fixtures.at('14:37:01');paper.process_live(f.db)
            j=a.reserve(f.db,f.c['id'],{'generation':f.c['generation'],'candle_timestamp':fixtures.at('14:36:00')})
            r=a.submit(f.db,j['id'],{'image':png(j['snapshot'])},provider('sell'));self.assertEqual(r['status'],'pending')
            # Constructed concurrent-state perturbation verifies the final fill guard.
            f.db.execute("UPDATE paper_positions SET quantity=0 WHERE account_id='automation-test'");f.db.commit()
            f.now.return_value=fixtures.at('14:37:10');f.quote(25,'14:37:10');paper.process_live(f.db)
            self.assertEqual(a.job(f.db,j['id'])['reason'],'Insufficient current shares')
            self.assertEqual(f.db.execute('SELECT COUNT(*) FROM paper_fills').fetchone()[0],1)

    def test_competing_pending_order_before_fill_blocks_automated_order(self):
        with fixture() as f:
            j=f.approved()
            paper.execute(f.db,request_id='other-pending',action='buy',quantity=1,account_id='automation-test')
            f.now.return_value=fixtures.at('14:35:10');f.quote(20,'14:35:10');paper.process_live(f.db)
            self.assertIn('Another order',a.job(f.db,j['id'])['reason'])
            self.assertEqual(f.db.execute('SELECT COUNT(*) FROM paper_fills WHERE decision_id IS NOT NULL').fetchone()[0],0)

    def test_late_model_and_stale_source_quote_are_rejected(self):
        with fixture() as f:
            j=f.reserve()
            def late(p):
                f.now.return_value=fixtures.at('14:37:01');return provider()(p)
            r=a.submit(f.db,j['id'],{'image':png(j['snapshot'])},late)
            self.assertIn('expired',r['reason']);self.assertEqual(f.db.execute('SELECT COUNT(*) FROM paper_orders').fetchone()[0],0)
        with fixture() as f:
            j=f.approved();f.now.return_value=fixtures.at('14:35:10')
            record(f.db,{'id':'AAPL','price':20,'time':'1794234840000','test_data':'late old source'},fixtures.at('14:35:10'))
            paper.process_live(f.db)
            self.assertIn('source time',a.job(f.db,j['id'])['reason']);self.assertEqual(f.db.execute('SELECT COUNT(*) FROM paper_fills').fetchone()[0],0)

    def test_changed_scope_fences_old_pending_and_replay_is_rejected(self):
        with fixture() as f:
            j=f.approved();new=a.start(f.db,{'short':2,'long':4})
            self.assertNotEqual(new['control']['id'],f.c['id']);self.assertFalse(a.control(f.db,f.c['id'])['enabled'])
            self.assertEqual(a.job(f.db,j['id'])['status'],'skipped')
            f.now.return_value=fixtures.at('14:35:10');f.quote(20,'14:35:10');paper.process_live(f.db)
            self.assertEqual(f.db.execute('SELECT COUNT(*) FROM paper_fills').fetchone()[0],0)
            with patch.dict(os.environ,{'MARKET_AUTOMATION_TEST':'0'}):
                paper.start_replay(f.db,account_id='replay-isolated',symbol='AAPL',start=fixtures.at('14:30:00'),end=fixtures.at('14:40:00'),snapshot_cutoff=6)
                with self.assertRaisesRegex(ValueError,'replay'):
                    a.start(f.db,{'account_id':'replay-isolated'})

    def test_test_data_cannot_execute_in_normal_mode_and_corrupt_image_blocks(self):
        with fixture() as f:
            j=f.approved()
            with patch.dict(os.environ,{'MARKET_AUTOMATION_TEST':'0'}):
                f.now.return_value=fixtures.at('14:35:10');f.quote(20,'14:35:10');paper.process_live(f.db)
            self.assertIn('disposable',a.job(f.db,j['id'])['reason'])
            self.assertEqual(f.db.execute('SELECT COUNT(*) FROM paper_fills').fetchone()[0],0)
        with fixture() as f:
            j=f.approved();f.db.execute("UPDATE decision_images SET png=? WHERE decision_id=?",(b'corrupt',j['decision_id']));f.db.commit()
            f.now.return_value=fixtures.at('14:35:10');f.quote(20,'14:35:10');paper.process_live(f.db)
            self.assertEqual(a.job(f.db,j['id'])['reason'],'Saved chart evidence mismatch')
            self.assertEqual(f.db.execute('SELECT COUNT(*) FROM paper_fills').fetchone()[0],0)
