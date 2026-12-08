"""Record a silent controlled Part4.3 draft, explicitly incomplete without live audio."""
from pathlib import Path
import json
import os
import sqlite3
import subprocess
import sys
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from docs.smoke_test import port,ready
from docs.backtest_check import stop
from backend.test_automation_path import fixture,provider
from backend.test_chart_analysis import png
from backend import paper,automation
from backend.decision_check import ledger

def main():
    run=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')+'-'+str(os.getpid())
    out=ROOT/'test-results'/'part43-video'/run;out.mkdir(parents=True)
    result={'run':run,'status':'failed','market':'constructed','provider':'controlled offline'};children=[];logs=[]
    try:
      with fixture() as f:
        buy=f.approved();f.now.return_value='2026-11-09T14:35:10Z';f.quote(20,'14:35:10');paper.process_live(f.db)
        f.quote(7,'14:35:50');f.quote(1,'14:36:50');f.now.return_value='2026-11-09T14:37:01Z';paper.process_live(f.db)
        j=automation.reserve(f.db,f.c['id'],{'generation':f.c['generation'],'candle_timestamp':'2026-11-09T14:36:00Z'})
        skipped=automation.submit(f.db,j['id'],{'image':png(j['snapshot'])},provider('close','reject_unsupported_signal'))
        automation.stop(f.db,f.c['id'])
        f.db.executescript("CREATE TABLE smoke_control(stamp TEXT,provider_mode TEXT); INSERT INTO smoke_control VALUES('2026-11-09T14:37:01Z','success'); CREATE TABLE smoke_calls(id INTEGER PRIMARY KEY,snapshot_id TEXT,role TEXT,sha256 TEXT,symbol TEXT,candle TEXT,width INTEGER,height INTEGER,mode TEXT);")
        bp,fp=port(),port()
        while fp==bp:fp=port()
        env={**os.environ,'MARKET_SMOKE_TEST':'1','MARKET_FEED_ENABLED':'0','MARKET_DATA_LABEL':'OFFLINE chat check · constructed market data',
             'MARKET_BACKTEST_DIR':str(Path(f.folder.name)/'backtests'),'VITE_API_TARGET':f'http://127.0.0.1:{bp}',
             'CHAT_URL':f'http://127.0.0.1:{fp}','CHAT_OUT':str(out),'CHAT_BUY':buy['decision_id'],'CHAT_SKIP':skipped['decision_id'],'VIDEO_CONTROL':f.c['id']}
        env.pop('OPENAI_API_KEY',None)
        def start(cmd,cwd,name):
            log=(out/(name+'.log')).open('w');logs.append(log)
            p=subprocess.Popen(cmd,cwd=cwd,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True);children.append(p);return p
        back=start([sys.executable,'-m','uvicorn','backend.chat_smoke:app','--host','127.0.0.1','--port',str(bp),'--ws','websockets-sansio'],ROOT,'backend')
        ready(env['VITE_API_TARGET']+'/api/health',back)
        front=start(['node','node_modules/vite/bin/vite.js','--host','127.0.0.1','--port',str(fp),'--strictPort'],ROOT/'frontend','frontend');ready(env['CHAT_URL'],front)
        browser=start(['node','frontend/tests/part43-video.mjs'],ROOT,'browser')
        if browser.wait(timeout=150):raise AssertionError('Browser assertions failed; inspect browser.log')
        e=json.loads((out/'browser.json').read_text())
        target=sqlite3.connect(out/'evidence.sqlite3');f.db.backup(target);target.close()
        result.update(status='passed',recording=e)
    except Exception as e:result['error']=f'{type(e).__name__}: {e}'
    finally:
        for p in reversed(children):stop(p)
        for log in logs:log.close()
        result['owned_processes_stopped']=all(p.poll() is not None for p in children)
        (out/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
    return 0 if result['status']=='passed' else 1
if __name__=='__main__':raise SystemExit(main())
