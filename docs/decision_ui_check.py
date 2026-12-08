"""Focused proposal/reviewer UI check; real Chromium, controlled providers, SQLite proof."""
from pathlib import Path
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
from backend.decision_check import ledger


def main():
    run=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')+'-'+str(os.getpid())
    out=ROOT/'test-results'/'decision-ui'/run;out.mkdir(parents=True)
    children=[];logs=[]
    result={'run':run,'status':'failed','provider':'controlled offline','market_data':'constructed'}
    try:
        with tempfile.TemporaryDirectory(prefix='decision-ui-') as folder:
            folder=Path(folder);path=folder/'source.sqlite3';seed(path)
            bp,fp=port(),port()
            while fp==bp:fp=port()
            env={**os.environ,'MARKET_SMOKE_TEST':'1','MARKET_FEED_ENABLED':'0',
                 'MARKET_DB_PATH':str(path),'MARKET_SETTINGS_DB_PATH':str(folder/'settings.sqlite3'),
                 'MARKET_BACKTEST_DIR':str(folder/'backtests'),'MARKET_PAPER_ORDER_SIZE':'1',
                 'MARKET_DATA_LABEL':'OFFLINE decision UI · constructed data and controlled provider',
                 'VITE_API_TARGET':f'http://127.0.0.1:{bp}','DECISION_URL':f'http://127.0.0.1:{fp}',
                 'DECISION_OUT':str(out)}
            env.pop('OPENAI_API_KEY',None);env.pop('MARKET_AUTOMATION_TEST',None)
            def start(command,cwd,name):
                log=(out/(name+'.log')).open('w');logs.append(log)
                child=subprocess.Popen(command,cwd=cwd,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
                children.append(child);return child
            back=start([sys.executable,'-m','uvicorn','backend.smoke_fixture:app','--host','127.0.0.1','--port',str(bp),'--ws','websockets-sansio'],ROOT,'backend')
            ready(env['VITE_API_TARGET']+'/api/health',back)
            front=start(['node','node_modules/vite/bin/vite.js','--host','127.0.0.1','--port',str(fp),'--strictPort'],ROOT/'frontend','frontend')
            ready(env['DECISION_URL'],front)
            browser=start(['node','frontend/tests/decision-check.mjs'],ROOT,'browser')
            if browser.wait(timeout=150):raise AssertionError('Browser assertions failed; see browser.log')
            evidence=json.loads((out/'browser.json').read_text())
            db=connect(path)
            assert ledger(db)==evidence['results'][-1]['ledger_after']
            for case in evidence['results']:
                assert case['ledger_before']==case['ledger_after']
                r=case['decision']
                row=db.execute('SELECT * FROM decisions WHERE id=?',(r['decision_id'],)).fetchone()
                assert json.loads(row['result_json'])==r
                assert (row['provider'],row['model'],row['status'])==(r['provider'],r['model'],r['status'])
                snapshot=db.execute('SELECT digest FROM decision_snapshots WHERE id=?',(r['snapshot_id'],)).fetchone()
                assert snapshot['digest']==r['snapshot_sha256']
            target=sqlite3.connect(out/'evidence.sqlite3');db.backup(target);target.close();db.close()
            result.update(status='passed',cases=[{'mode':c['mode'],'status':c['status'],'decision_id':c['decision']['decision_id']} for c in evidence['results']],ledger_unchanged=True,sqlite_matches=True)
    except Exception as error:result['error']=f'{type(error).__name__}: {error}'
    finally:
        for child in reversed(children):stop(child)
        for log in logs:log.close()
        result['owned_processes_stopped']=all(c.poll() is not None for c in children)
        (out/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
    return 0 if result['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
