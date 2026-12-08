"""Real Chromium reviewed-automation checks with disposable SQLite and controlled providers."""
from pathlib import Path
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from docs.smoke_test import port, ready, seed
from docs.backtest_check import stop
from backend.recorder import connect


def verify(path, evidence):
    db=connect(path)
    try:
        state=evidence['state'];account=state['account']
        assert db.execute('SELECT cash_cents FROM paper_accounts WHERE id=?',(account['id'],)).fetchone()[0]==account['cash_cents']
        assert db.execute("SELECT cash_cents FROM paper_accounts WHERE id='live'").fetchone()[0]==100000
        assert db.execute("SELECT count(*) FROM paper_orders WHERE account_id='live'").fetchone()[0]==0
        assert db.execute('SELECT count(*) FROM paper_fills').fetchone()[0]==len(account['fills'])
        for j in state['jobs']:
            row=dict(db.execute('SELECT * FROM automation_jobs WHERE id=?',(j['id'],)).fetchone())
            assert all(j[k]==v for k,v in row.items())
            if j['decision']:
                r=db.execute('SELECT * FROM decisions WHERE id=?',(j['decision_id'],)).fetchone()
                assert json.loads(r['result_json'])==j['decision']
                s=db.execute('SELECT digest FROM decision_snapshots WHERE id=?',(j['snapshot_id'],)).fetchone()
                assert s[0]==j['snapshot']['sha256']==j['decision']['snapshot_sha256']
                image=db.execute('SELECT * FROM decision_images WHERE decision_id=?',(j['decision_id'],)).fetchone()
                assert hashlib.sha256(bytes(image['png'])).hexdigest()==image['sha256']==j['decision']['image']['sha256']
                calls=db.execute('SELECT * FROM smoke_calls WHERE snapshot_id=?',(j['snapshot_id'],)).fetchall()
                assert len(calls)==2 and all(c['sha256']==image['sha256'] for c in calls)
            for table,key in [('paper_orders','order'),('paper_fills','fill')]:
                if j[key]:assert dict(db.execute('SELECT * FROM '+table+' WHERE id=?',(j[key]['id'],)).fetchone())==j[key]
            if j['fill']:
                assert j['fill']['receipt_id']>j['order']['after_receipt']
                assert j['fill']['decision_id']==j['decision_id']==j['order']['decision_id']
                assert db.execute('SELECT count(*) FROM paper_pnl WHERE fill_id=? AND decision_id=?',(j['fill_id'],j['decision_id'])).fetchone()[0]==1
        return {'sqlite_matches':True,'live_account_unchanged':True,'fills':len(account['fills']),
                'cash_cents':account['cash_cents'],'valuation':state['valuation'],'control_id':state['control']['id']}
    finally:db.close()


def main():
    run=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')+'-'+str(os.getpid())
    out=ROOT/'test-results'/'automation-ui'/run;out.mkdir(parents=True)
    children=[];logs=[];result={'run':run,'status':'failed','provider':'controlled offline','market_data':'constructed','phases':{}}
    try:
      with tempfile.TemporaryDirectory(prefix='automation-ui-') as folder:
        folder=Path(folder)
        for phase in ['roundtrip','restart','stop_pending','stop_model','scope_change']:
            case=out/phase;case.mkdir();path=folder/('roundtrip.sqlite3' if phase=='restart' else phase+'.sqlite3')
            if phase!='restart':seed(path)
            bp,fp=port(),port()
            while fp==bp:fp=port()
            env={**os.environ,'MARKET_SMOKE_TEST':'1','MARKET_AUTOMATION_TEST':'1','MARKET_FEED_ENABLED':'0',
                 'MARKET_DB_PATH':str(path),'MARKET_SETTINGS_DB_PATH':str(folder/(phase+'-settings.sqlite3')),
                 'MARKET_BACKTEST_DIR':str(folder/'backtests'),'MARKET_PAPER_ORDER_SIZE':'1',
                 'MARKET_DATA_LABEL':'OFFLINE automation check · constructed data and controlled provider',
                 'VITE_API_TARGET':f'http://127.0.0.1:{bp}','AUTOMATION_URL':f'http://127.0.0.1:{fp}',
                 'AUTOMATION_OUT':str(case),'AUTOMATION_PHASE':phase}
            env.pop('OPENAI_API_KEY',None)
            if phase=='restart':env['AUTOMATION_CONTROL']=result['phases']['roundtrip']['control_id']
            owned=[]
            def start(command,cwd,name):
                log=(case/(name+'.log')).open('w');logs.append(log)
                child=subprocess.Popen(command,cwd=cwd,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
                children.append(child);owned.append(child);return child
            try:
                back=start([sys.executable,'-m','uvicorn','backend.smoke_fixture:app','--host','127.0.0.1','--port',str(bp),'--ws','websockets-sansio'],ROOT,'backend')
                ready(env['VITE_API_TARGET']+'/api/health',back)
                front=start(['node','node_modules/vite/bin/vite.js','--host','127.0.0.1','--port',str(fp),'--strictPort'],ROOT/'frontend','frontend')
                ready(env['AUTOMATION_URL'],front)
                browser=start(['node','frontend/tests/automation-check.mjs'],ROOT,'browser')
                if browser.wait(timeout=180):raise AssertionError(phase+': browser assertions failed; see browser.log')
                evidence=json.loads((case/'browser.json').read_text())
                result['phases'][phase]=verify(path,evidence)
                db=sqlite3.connect(path);target=sqlite3.connect(case/'evidence.sqlite3');db.backup(target);target.close();db.close()
            finally:
                for child in reversed(owned):stop(child)
        result['status']='passed'
    except Exception as error:result['error']=f'{type(error).__name__}: {error}'
    finally:
        for child in reversed(children):stop(child)
        for log in logs:log.close()
        result['owned_processes_stopped']=all(c.poll() is not None for c in children)
        (out/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
    return 0 if result['status']=='passed' else 1

if __name__=='__main__':raise SystemExit(main())
