"""Activity SDK browser check: real browser captures and SDK loop, controlled model, SQLite proof."""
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
    out=ROOT/'test-results'/'activity-ui'/run;out.mkdir(parents=True)
    children=[];logs=[]
    result={'run':run,'status':'failed','provider':'controlled offline','market_data':'constructed'}
    try:
        with tempfile.TemporaryDirectory(prefix='activity-ui-') as folder:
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
            back=start([sys.executable,'-m','uvicorn','backend.activity_fixture:app','--host','127.0.0.1','--port',str(bp),'--ws','websockets-sansio'],ROOT,'backend')
            ready(env['VITE_API_TARGET']+'/api/health',back)
            front=start(['node','node_modules/vite/bin/vite.js','--host','127.0.0.1','--port',str(fp),'--strictPort'],ROOT/'frontend','frontend')
            ready(env['DECISION_URL'],front)
            browser=start(['node','frontend/tests/activity-check.mjs'],ROOT,'browser')
            if browser.wait(timeout=240):raise AssertionError('Browser assertions failed; see browser.log')
            evidence=json.loads((out/'browser.json').read_text())
            db=connect(path)
            assert ledger(db)==evidence['before']['ledger']==evidence['after']['ledger']
            for reply in evidence['replies']:
                a=reply.get('assessment')
                if not a:continue
                stored=json.loads(db.execute('SELECT result_json FROM decisions WHERE id=?',(a['decision_id'],)).fetchone()[0])
                assert stored['selected_probability']==a['probability']
                assert stored['order_created'] is False and stored['order_eligible'] is False
                image=db.execute('SELECT * FROM agent_captures WHERE id=?',(a['capture_id'],)).fetchone()
                assert image['digest']==a['png_sha256']
                assert any(c['sha256']==a['png_sha256'] for c in evidence['after']['calls'])
                saved_image=db.execute('SELECT png FROM decision_images WHERE decision_id=?',(a['decision_id'],)).fetchone()
                assert bytes(saved_image[0])==bytes(image['png'])
            db.close()
            result.update(status='passed',ledger_unchanged=True,sqlite_matches=True,chat_replies=len(evidence['replies']),scan_cases=len(evidence['results']))
    except Exception as error:result['error']=f'{type(error).__name__}: {error}'
    finally:
        for child in reversed(children):stop(child)
        for log in logs:log.close()
        result['owned_processes_stopped']=all(c.poll() is not None for c in children)
        (out/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
    return 0 if result['status']=='passed' else 1

if __name__=='__main__':raise SystemExit(main())
