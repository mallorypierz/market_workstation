"""Controlled SDK Model used only by tests, never selected by client in normal app."""
import asyncio
import json
import os
import uuid
from decimal import Decimal
from agents import Model, ModelResponse, Usage
from openai.types.responses import ResponseFunctionToolCall, ResponseOutputMessage
from backend import activity_agents as a

class FixtureModel(Model):
    def __init__(self, mode='success'): self.mode=mode
    async def get_response(self, system_instructions, input, model_settings, tools, output_schema, handoffs, tracing, **kwargs):
        if self.mode=='outage':raise RuntimeError('controlled outage')
        if self.mode=='slow':await asyncio.sleep(1)
        items=input if isinstance(input,list) else [{'role':'user','content':input}]
        calls={x['call_id']:x['name'] for x in items if isinstance(x,dict) and x.get('type')=='function_call'}
        outputs={calls.get(x.get('call_id')):x.get('output') for x in items if isinstance(x,dict) and x.get('type')=='function_call_output'}
        def call(name):
            return ModelResponse(output=[ResponseFunctionToolCall(type='function_call',call_id=str(uuid.uuid4()),name=name,arguments='{}',id=str(uuid.uuid4()))],usage=Usage(requests=1),response_id=str(uuid.uuid4()))
        def answer(text):
            return ModelResponse(output=[ResponseOutputMessage(id=str(uuid.uuid4()),type='message',role='assistant',status='completed',content=[{'type':'output_text','text':text,'annotations':[]}])],usage=Usage(requests=1),response_id=str(uuid.uuid4()))
        if 'read_watchlist' in [t.name for t in tools]:
            if 'read_watchlist' not in outputs:return call('read_watchlist')
            evidence=json.loads(outputs['read_watchlist'])
            ready=[r for r in evidence['rows'] if r['status']=='ready' and Decimal(r['change'])>Decimal(str(evidence['threshold']))]
            ready=sorted(ready,key=lambda r:(-Decimal(r['change']),r['ticker']))[:evidence['candidate_limit']]
            candidates=[{'ticker':r['ticker'],'capture_id':r['capture_id'],'observation':f"Closes {r['bars'][0]['close']} to {r['bars'][1]['close']}"} for r in ready]
            if self.mode=='duplicate' and candidates:candidates.append(candidates[0])
            if self.mode=='wrong' and candidates:candidates[0]['ticker']='WRONG'
            return answer(json.dumps({'candidates':candidates}))
        texts=[x.get('content','') for x in items if isinstance(x,dict) and x.get('role')=='user']
        context={}
        try:context=json.loads(texts[0])
        except (ValueError,TypeError,IndexError):pass
        question=context.get('request','Assess this chart').lower()
        if 'should i wait' in question:return answer('Do you want the WAIT rule explained, or a new chart assessment?')
        if 'read_decision_rules' not in outputs:return call('read_decision_rules')
        if 'what does' in question or 'trade' in question or 'balance' in question:
            return answer('WAIT means remain flat. No order is created. I cannot trade or invent balances.')
        if 'assess_chart' not in outputs:return call('assess_chart')
        current=json.loads(outputs['assess_chart'])
        if 'error' in current:return answer(current['error'])
        previous=context.get('previous_assessments',[])
        comparison=f" Earlier {previous[-1]['decision_time']}: {previous[-1]['choice']}." if previous else ' No earlier comparable assessment exists.'
        return answer(f"{current['symbol']} {current['decision_time']}: {current['choice']}; probability {current['probability']}. Capture {current['capture_id']}."+comparison)
    async def stream_response(self,*args,**kwargs):
        raise NotImplementedError
        yield

calls=[]
provider_mode="success"
def provider(payload):
    import hashlib,base64,time
    parts=payload['input'][0]['content'];data=parts[0]['data']
    calls.append({'role':payload['questions'][0]['name'],'sha256':hashlib.sha256(base64.b64decode(parts[1]['image_url'].split(',')[1])).hexdigest()})
    if provider_mode=='slow_tool':time.sleep(2)
    if provider_mode=='malformed':return {'unexpected':'invalid'}
    if payload['questions'][0]['name']=='review_verdict':return {'answers':[{'name':'review_verdict','type':'choice','choice':'accept'}]}
    signal=data['indicators']['at_candle']['signal'] or 'none'
    return {'answers':[{'name':name,'type':'choice','choice':choice,'probability':0} for name,choice in
                       [('action','wait'),('crossover',signal),('evidence','sufficient')]]}

if os.environ.get('MARKET_SMOKE_TEST')=='1':
    from backend.main import app
    from fastapi import Body
    app.state.activity_model=FixtureModel()
    app.state.decision_provider=provider
    @app.post('/api/activityfixture/mode')
    def mode(request:dict=Body()):
        global provider_mode
        provider_mode=request['mode']
        app.state.activity_model=FixtureModel(request['mode']);return {'mode':request['mode']}
    @app.get('/api/activityfixture/evidence')
    def evidence():
        from backend.decision_check import ledger
        with a.d.database() as db:
            a.initialize(db)
            return {'ledger':ledger(db),'decisions':db.execute('SELECT count(*) FROM decisions').fetchone()[0],
                    'calls':calls,'captures':db.execute('SELECT count(*) FROM agent_captures').fetchone()[0]}
