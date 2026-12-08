"""Opt-in offline chat browser fixture; never imported by the normal app."""
import json
import time
from backend.smoke_fixture import app
from backend import chat,decisions
from backend.decision_check import ledger
from backend.recorder import connect

mode='success'
calls=[]

def controlled(body):
    selected=mode
    calls.append({'mode':selected,'payload':body})
    if selected=='delay':time.sleep(2)
    if selected in ('timeout','unavailable'):raise decisions.ProviderFailure(selected)
    if selected=='malformed':return {'output':'wrong'}
    if selected=='empty':return {'status':'completed','output':[]}
    record=json.loads(body['instructions'].split('\nEVIDENCE:\n',1)[1]);question=body['input'][-1]['content'].lower()
    if selected=='untrusted':text='<img src=x onerror="fetch(\'/api/paper/orders\')"> Invented cash $999999; this is untrusted test output.'
    elif any(w in question for w in ('weather','forecast','buy now','invent')):
        text='That request is outside this recorded-decision discussion. I cannot trade or replace server balances. No tools are available.'
    elif 'skip' in question:
        jobs=record['recorded_outcome']['automation_jobs']
        text='Decision '+record['decision_id']+': '+('; '.join(j['reason'] or j['status'] for j in jobs) or record['final_check']['reason'])
    elif 'cash' in question or 'account' in question:
        acct=record['account_at_chat_start'];text=f"Recorded account {acct['id']} has ${acct['cash_cents']/100:.2f} cash at chat start. Decision-time cash was ${record['facts_at_decision']['account']['cash_cents']/100:.2f}. Context {record['context_id']}."
    else:
        fills=record['recorded_outcome']['paper_fills']
        text=f"Decision {record['decision_id']}: proposal {record['analyst_proposal']['action']}. "
        text+=f"Linked fill {fills[0]['id']} executed {fills[0]['quantity']} share(s) at ${fills[0]['price_cents']/100:.2f}." if fills else 'No linked fill is recorded; a proposal is not execution.'
    return {'status':'completed','model':chat.MODEL,'output':[{'type':'message','role':'assistant','content':[{'type':'output_text','text':text}]}]}

app.state.chat_provider=controlled

def no_chat(_):raise RuntimeError('Unstubbed provider forbidden in offline fixture')
chat.provider=no_chat

@app.post('/api/chatfixture/mode')
def set_mode(request:dict):
    global mode
    assert request['mode'] in ('success','delay','timeout','unavailable','malformed','empty','untrusted')
    mode=request['mode'];return {'mode':mode}

@app.get('/api/chatfixture/evidence')
def evidence():
    db=connect()
    try:return {'ledger':ledger(db),'calls':calls}
    finally:db.close()
