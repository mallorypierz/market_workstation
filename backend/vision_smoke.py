"""Guarded offline vision boundary; real browser PNGs, controlled categorical answers."""
import hashlib
from backend.smoke_fixture import app,provider as original
from backend import chart_analysis,decisions
mode='success'
calls=[]
def provider(body):
    parts=body['input'][0]['content'];review=body['questions'][0]['name']=='review_verdict'
    raw,w,h,metadata=chart_analysis.decode_png(next(p['image_url'] for p in parts if p['type']=='input_image'))
    calls.append({'role':'reviewer' if review else 'analyst','mode':mode,'png_sha256':hashlib.sha256(raw).hexdigest(),
                  'width':w,'height':h,'metadata':metadata,'json':parts[0]['data'],'questions':body['questions'],'model':body['model']})
    if mode=='outage':raise decisions.ProviderFailure('provider_error')
    if mode=='refusal':return {'answers':[{'name':q['name'],'type':'refusal'} for q in body['questions']]}
    if mode=='malformed':return {'answers':[{'name':'wrong','type':'choice','choice':'buy'}]}
    response=original(body)
    if not review:
        for a in response['answers']:
            if mode=='contradictory' and a['name']=='crossover':a['choice']='down'
            if mode=='unreadable' and a['name']=='evidence':a['choice']='unreadable'
            if mode=='insufficient' and a['name']=='evidence':a['choice']='insufficient'
    return response
app.state.decision_provider=provider
@app.post('/api/visionfixture/mode')
def set_mode(request:dict):
    global mode
    assert request['mode'] in ('success','outage','refusal','malformed','contradictory','unreadable','insufficient')
    mode=request['mode'];return {'mode':mode}
@app.get('/api/visionfixture/calls')
def get_calls():return calls
