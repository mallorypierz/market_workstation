from pathlib import Path
import os,sys,subprocess,json,tempfile,shutil,socket,time,urllib.request,signal,hashlib,sqlite3
ROOT=Path('/Users/mallorypierz/Documents/market_workstation');sha=sys.argv[1];out=ROOT/'test-results/part43-publication'/sha;out.mkdir(parents=True,exist_ok=True)
r={'sha':sha,'kind':'clean detached checkout of exact committed SHA','dependencies':'existing Python environment; symlink to installed frontend/node_modules and existing Chromium; no install','commands':[]};children=[]
def stop(p):
 if p.poll() is None:
  os.killpg(p.pid,signal.SIGTERM)
  try:p.wait(timeout=10)
  except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
try:
 with tempfile.TemporaryDirectory(prefix='part43-committed-') as tmp:
  base=Path(tmp);tree=base/'project'
  subprocess.run(['git','clone','--quiet','--no-hardlinks','--shared',str(ROOT),str(tree)],check=True)
  subprocess.run(['git','checkout','--quiet','--detach',sha],cwd=tree,check=True)
  assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=tree,text=True).strip()==sha
  status=lambda:subprocess.check_output(['git','status','--porcelain','--untracked-files=all'],cwd=tree,text=True)
  r['status_before']=status();assert not r['status_before']
  (tree/'frontend/node_modules').symlink_to(ROOT/'frontend/node_modules',target_is_directory=True)
  env={**os.environ,'MARKET_DB_PATH':str(base/'app.sqlite3'),'MARKET_SETTINGS_DB_PATH':str(base/'settings.sqlite3'),'MARKET_BACKTEST_DIR':str(base/'backtests'),'MARKET_FEED_ENABLED':'0','CI':'true'};env.pop('OPENAI_API_KEY',None)
  def run(cmd,name,timeout=360):
   with (out/(name+'.log')).open('w') as f:p=subprocess.run(cmd,cwd=tree,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=timeout)
   r['commands'].append({'command':cmd,'exit_code':p.returncode,'log':name+'.log'})
   if p.returncode:raise RuntimeError(name+' failed')
  run([sys.executable,'-m','backend.recorder','init'],'init')
  sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1];sock.close()
  with (out/'startup.log').open('w') as log:
   p=subprocess.Popen([sys.executable,'-m','uvicorn','backend.main:app','--host','127.0.0.1','--port',str(port),'--ws','websockets-sansio'],cwd=tree,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True);children.append(p)
   for attempt in range(100):
    try:
     with urllib.request.urlopen(f'http://127.0.0.1:{port}/api/health',timeout=1) as response:r['health']=json.load(response)
     break
    except (OSError,ValueError):
     if p.poll() is not None:raise RuntimeError('startup exited')
     time.sleep(.2)
   else:raise RuntimeError('startup timed out')
   with urllib.request.urlopen(f'http://127.0.0.1:{port}/api/voice/decisions') as response:assert json.load(response)==[]
   stop(p)
  with sqlite3.connect(base/'app.sqlite3') as db:r['initial_deliveries']=db.execute('select count(*) from deliveries').fetchone()[0];assert r['initial_deliveries']==0
  run([sys.executable,'-m','unittest','discover','-s','backend','-p','test_*.py'],'python')
  run(['node','--test','frontend/src/chartAdapter.test.js','frontend/src/voiceConnection.test.js'],'javascript')
  run(['npm','--prefix','frontend','run','build'],'build')
  run([sys.executable,'docs/activity_ui_check.py'],'activity-ui')
  run([sys.executable,'docs/smoke_test.py'],'smoke')
  smoke=sorted((tree/'test-results/smoke').iterdir())[-1];r['smoke']=json.loads((smoke/'result.json').read_text());assert r['smoke']['status']=='passed'
  shutil.copytree(smoke,out/'smoke-artifacts',dirs_exist_ok=True)
  (tree/'frontend/node_modules').unlink()
  r['status_after']=status();assert not r['status_after'];r['status']='passed'
  r['python']=sys.version;r['python_executable']=sys.executable;r['node']=subprocess.check_output(['node','--version'],text=True).strip();r['npm']=subprocess.check_output(['npm','--version'],text=True).strip()
except Exception as e:r['status']='failed';r['error']=f'{type(e).__name__}: {e}'
finally:
 for p in children:stop(p)
 r['owned_startup_processes_stopped']=all(p.poll() is not None for p in children)
 (out/'checkout.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
raise SystemExit(0 if r['status']=='passed' else 1)
