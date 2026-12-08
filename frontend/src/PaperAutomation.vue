<script setup>
import {ref,watch,onMounted,onBeforeUnmount,nextTick} from 'vue'
import {captureChart} from './chartCapture.js'
const props=defineProps({view:Object,mode:String,short:Number,long:Number})
const state=ref(null),error=ref(''),busy=ref(false),host=ref(null),enabled=ref(false),starting=ref(false),stopRequested=ref(false)
let timer,alive=true,requestGeneration=0
async function api(path,body) {
  const r=await fetch(path,body!==undefined?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),keepalive:!body?.image}:{})
  const text=await r.text();let data;try{data=JSON.parse(text)}catch{throw new Error(`Automation HTTP ${r.status}`)}
  if(!r.ok)throw new Error(typeof data.detail==='string'?data.detail:'Automation request failed');return data
}
async function refresh() {
  if(!state.value?.control)return
  const generation=requestGeneration,id=state.value.control.id
  const result=await api('/api/automation/'+id)
  if(generation!==requestGeneration || id!==state.value?.control?.id)return
  state.value=result
  enabled.value=!stopRequested.value&&!!state.value.control.enabled
}
async function start() {
  starting.value=true;stopRequested.value=false;error.value=''
  const generation=++requestGeneration
  try{
    const result=await api('/api/automation/start',{symbol:props.view.symbol,interval:props.view.timeframe,short:props.short,long:props.long,account_id:'live'})
    if(generation!==requestGeneration || !alive){await api('/api/automation/'+result.control.id+'/stop',{});return}
    state.value=result
    enabled.value=!!state.value.control.enabled
    localStorage.setItem('paper-automation-control',state.value.control.id)
  }catch(e){error.value=e.message}finally{starting.value=false}
  pump()
}
async function stop() {
  ++requestGeneration;stopRequested.value=true;enabled.value=false
  if(!state.value?.control)return
  try {state.value=await api('/api/automation/'+state.value.control.id+'/stop',{})}
  catch(e){error.value='Stop could not reach the backend: '+e.message+' Retry Stop before relying on it.'}
}
async function pump() {
  if(!alive||!enabled.value||busy.value||starting.value||props.mode==='replay')return
  const c=state.value.control,view=props.view
  if(!view||view.symbol!==c.symbol||view.timeframe!==c.interval||props.short!==c.short||props.long!==c.long){await stop();return}
  const known=new Set((state.value.jobs||[]).map(j=>j.candle))
  const candidates=view.candles.filter(r=>view.status[r.timestamp]?.complete && r.timestamp>c.after_candle && !known.has(r.timestamp))
  if(!candidates.length)return
  busy.value=true
  try{
    for(const row of candidates){
      if(!enabled.value)break
      const job=await api(`/api/automation/${c.id}/candles`,{generation:c.generation,candle_timestamp:row.timestamp})
      if(job.status!=='awaiting_image')continue
      let image=null
      try{await nextTick();image=await captureChart(host.value,job.snapshot)}catch(e){error.value='Capture unavailable; analysis will be recorded and execution skipped: '+e.message}
      if(!enabled.value)break
      await api(`/api/automation/jobs/${job.id}/analyze`,{image})
      await refresh()
    }
  }catch(e){error.value=e.message}
  finally{busy.value=false;await refresh().catch(e=>error.value=e.message)}
}
watch(()=>[props.mode,props.view?.symbol,props.view?.timeframe,props.short,props.long],(next,previous)=>{
  // Fence immediately even if capture/provider work is currently awaiting a reply.
  if(next.some((value,index)=>value!==previous[index])&&(enabled.value||starting.value))stop()
})
watch(()=>props.view,()=>pump())
onMounted(async()=>{
  const id=localStorage.getItem('paper-automation-control')
  if(id){state.value={control:{id},jobs:[]};try{await refresh()}catch{state.value=null}}
  timer=setInterval(async()=>{try{await refresh();await pump()}catch(e){error.value=e.message}},2000)
})
onBeforeUnmount(()=>{alive=false;clearInterval(timer);if(enabled.value||starting.value)stop()})
const money=cents=>'$'+(cents/100).toFixed(2)
</script>
<template>
<section class="automation" aria-label="Paper automation">
  <h3>Paper automation · simulation only</h3>
  <p>Newly completed candles receive a fresh frozen PNG, analyst proposal and reviewer verdict. Approved orders wait for the next observed price. Manual chart questions never execute.</p>
  <p>This reviewed bot can decline an SMA signal. The separate Part 4.2 SMA strategy executes its deterministic policy without model calls. Voice discussions are read-only.</p>
  <p>Keep this dashboard open to schedule chart captures. Socket connectivity does not prove fresh market data. A pending order can still fill on the backend until Stop is acknowledged or the decision expires.</p>
  <p>Source: {{ view?.data_label || 'recorded Yahoo observations' }} · Feed {{ view?.feed?.status || 'unknown' }} · Source age {{ view?.feed?.source_age_seconds ?? 'unavailable' }} seconds. Replay automation is disabled.</p>
  <button :disabled="enabled || starting || busy || (stopRequested && state?.control?.enabled) || !view?.candles?.length || view?.symbol!=='AAPL' || mode==='replay'" @click="start">Start paper automation</button>
  <button :disabled="!state?.control && !starting" @click="stop">Stop paper automation</button>
  <p role="status">{{ stopRequested && state?.control?.enabled ? 'Stop requested · backend confirmation pending' : enabled?'Enabled':'Stopped' }}{{ busy?' · analysis in progress':'' }}. Stop invalidates pending replies and unfilled automated orders.</p>
  <p v-if="error" role="alert">{{ error }}</p>
  <div ref="host" class="capture-host" aria-hidden="true"></div>
  <div v-if="state?.account">
    <p>Scope {{ state.control.symbol }} / {{ state.control.interval }} · SMA {{ state.control.short }}/{{ state.control.long }} · Run {{ state.control.id }} · Generation {{ state.control.generation }} · Next snapshot size {{ state.configured_order_size }} shares.</p>
    <p><strong>Account {{ state.account.id }}{{ state.test_account?' · DISPOSABLE TEST ACCOUNT':'' }}</strong> · Cash {{ money(state.account.cash_cents) }} · Shares {{ state.account.positions.find(p=>p.symbol==='AAPL')?.quantity || 0 }} · Fills {{ state.account.fills.length }}</p>
    <p>Realized P&amp;L {{ state.account.pnl_current.realized ?? 'unavailable' }} · Unrealized {{ state.account.pnl_current.unrealized ?? 'unavailable' }}</p>
    <p>Equity {{ state.valuation?.equity == null ? 'unavailable' : '$'+state.valuation.equity.toFixed(2) }} · Mark {{ state.valuation?.mark_time || 'none (flat account or unavailable)' }} · {{ state.valuation?.mark_source || 'No mark' }}. This is a recorded valuation, not a live liquidation quote.</p>
    <article v-for="job in state.jobs" :key="job.id">
      <h4>{{ job.candle }} · {{ job.symbol }} {{ job.interval }} · {{ job.status }}</h4>
      <p>Python crossover: {{ job.snapshot?.indicators?.at_candle?.signal || 'none / unavailable' }} · Analyst: {{ job.decision?.proposal?.action || 'unavailable' }} · Reviewer: {{ job.decision?.roles?.reviewer?.verdict || 'not completed' }} · Python final: {{ job.decision?.final_check?.passed?'pass':'not approved' }}</p>
      <p v-if="job.snapshot">{{ job.snapshot.market_data }} · Completed candle close {{ job.snapshot.candle?.close }} · SMA {{ job.snapshot.indicators.at_candle?.short ?? 'unavailable' }}/{{ job.snapshot.indicators.at_candle?.long ?? 'unavailable' }} · Receipt cutoff {{ job.snapshot.knowledge?.receipt_cutoff }} · Frozen size {{ job.snapshot.order_size }} · Expires {{ job.expires_at }}</p>
      <p v-if="job.decision">Python gate reason: {{ job.decision.final_check?.reason || job.decision.status }}</p>
      <details v-if="job.decision"><summary>Analysis-stage explanation and evidence</summary>
        <p>Python recorded facts, not model-written rationale. This analysis preceded the execution outcome below.</p>
        <p>{{ job.decision.explanation }}</p>
        <p>Snapshot {{ job.snapshot_id }} · SHA-256 {{ job.snapshot?.sha256 }} · PNG SHA-256 {{ job.decision.image?.sha256 || 'unavailable' }}</p>
        <p>Receipt IDs {{ job.snapshot?.knowledge?.receipt_ids?.join(', ') }}</p>
      </details>
      <p v-if="job.decision_id">Decision <a :href="'/api/decisions/'+job.decision_id" target="_blank">{{ job.decision_id }}</a> · {{ job.decision?.model_call }} <a v-if="job.decision?.image" :href="job.decision.image.url" target="_blank">Frozen PNG</a></p>
      <p>Order {{ job.order_id || 'none' }} · Fill {{ job.fill_id || 'none' }} · {{ job.reason || 'No skip reason' }}</p>
      <p v-if="job.order">Order status: {{ job.order.status }} · Submitted {{ job.order.submitted_at }} · Fill must follow receipt {{ job.order.after_receipt }} · {{ job.order.rejection_reason || 'No rejection' }}</p>
      <p v-if="job.fill">Fill price {{ money(job.fill.price_cents) }} · Quantity {{ job.fill.quantity }} · Receipt {{ job.fill.receipt_id }} / observation {{ job.fill.observation_id }} · Executed {{ job.fill.executed_at }}</p>
      <p v-if="job.execution">Account after outcome: {{ money(job.execution.cash_cents) }} · {{ job.execution.shares }} shares · Decision {{ job.execution.decision_id }}</p>
      <p v-if="job.execution?.valuation">Equity after outcome {{ job.execution.valuation.equity ?? 'unavailable' }} · Realized {{ job.execution.valuation.realized ?? 'unavailable' }} · Unrealized {{ job.execution.valuation.unrealized ?? 'unavailable' }}</p>
    </article>
  </div>
</section>
</template>
<style scoped>
.automation{margin:20px 0;padding:20px;border:2px solid #607b90;border-radius:10px}button{margin-right:12px;padding:10px}article{border-top:1px solid #ccd5dd;padding-top:8px;margin-top:14px}p{line-height:1.5;overflow-wrap:anywhere}[role=alert]{color:#a52c3c}.capture-host{position:fixed;left:-12000px;top:0;width:1000px;height:560px}
</style>
