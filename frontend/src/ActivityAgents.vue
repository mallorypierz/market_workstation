<script setup>
import {ref, computed, onBeforeUnmount, watch} from 'vue'
import {captureChart} from './chartCapture.js'
const props=defineProps({freezeRequest:Function,selectionKey:String})
const demo=ref(null),minute=ref(0),ticker=ref('AAPL'),scope=ref('selected'),host=ref(null)
const preparing=ref(false),sending=ref(false),error=ref(''),messages=ref([]),conversation=ref(null)
const assessRequested=ref(false)
const question=ref('What does WAIT mean in this app?'),preview=ref(null),assessment=ref(null)
const job=ref(null),threshold=ref(0),limit=ref(3),interval=ref(5),cycles=ref(3),calls=ref(20),starting=ref(false)
let generation=0,pollTimer,disposed=false
const rows=computed(()=>demo.value?.cycles[Number(minute.value)] || [])
const selected=computed(()=>rows.value.find(r=>r.ticker===ticker.value))
const identity=computed(()=>scope.value==='practice'?`${demo.value?.id}:${minute.value}:${ticker.value}`:`main:${props.selectionKey}`)
watch(identity,()=>{generation++;preview.value=null;assessment.value=null})
async function api(path,body) {
  const r=await fetch(path,body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
  let data;try{data=await r.json()}catch{throw new Error('Backend unavailable or invalid response; check Terminal and retry')}
  if(!r.ok)throw new Error(typeof data.detail==='string'?data.detail:`Invalid request (HTTP ${r.status})`)
  return data
}
async function register(snapshot) {
  const image=await captureChart(host.value,snapshot)
  const saved=await api('/api/agents/captures',{snapshot_id:snapshot.snapshot_id,image})
  return {...saved,image}
}
async function prepare() {
  preparing.value=true;error.value=''
  try {
    const data=await api('/api/agents/practice-watchlists',{})
    for(const batch of data.cycles)for(const row of batch) {
      if(disposed)return
      if(row.status!=='missing_capture') row.capture=await register(row.snapshot)
    }
    demo.value=data;scope.value='practice';minute.value=0;ticker.value='AAPL'
    preview.value=selected.value?.capture || null
  }catch(e){error.value=e.message}finally{preparing.value=false}
}
async function newChat() {
  error.value=''
  try {conversation.value=await api('/api/agents/conversations',{});messages.value=[];assessment.value=null}
  catch(e){error.value=e.message}
}
async function send() {
  if(!question.value.trim())return
  sending.value=true;error.value='';const token=generation,selection=identity.value,text=question.value.trim()
  try {
    if(!conversation.value)await newChat()
    if(!conversation.value)return
    let bound=null,captureError=null
    try {
      if(!assessRequested.value) {
        bound=scope.value==='practice'?selected.value?.capture || null:preview.value
      } else if(scope.value==='practice') {
        if(!selected.value?.capture)throw new Error('Selected practice row has no image')
        // Capture again from exactly the selected frozen records at message time.
        bound=await register(selected.value.snapshot)
      } else {
        const request=props.freezeRequest()
        const snapshot=await api('/api/decision-snapshots',request)
        if(!snapshot.complete)throw new Error(snapshot.reasons.join('; '))
        bound=await register(snapshot)
      }
    }catch(e){captureError=e.message}
    if(token!==generation)throw new Error('Selection changed during capture; send again for the selected chart')
    preview.value=bound
    const reply=await api(`/api/agents/conversations/${conversation.value.id}/messages`,
      {message:text,turn:conversation.value.turn,capture_id:bound?.capture_id || null,assess_requested:assessRequested.value})
    if(disposed)return
    conversation.value.turn=reply.turn
    messages.value.push({question:text,...reply,selection,captureError,late:token!==generation})
    if(token===generation && reply.assessment)assessment.value=reply.assessment
    if(reply.error)error.value=reply.error
  }catch(e){error.value=e.message}finally{sending.value=false}
}
async function run(once=false) {
  starting.value=true;error.value=''
  try {
    job.value=await api('/api/agents/monitors',{watchlist_id:demo.value.id,
      settings:{threshold:Number(threshold.value),candidate_limit:Number(limit.value),interval:Number(interval.value),cycles:once?1:Number(cycles.value),call_limit:Number(calls.value)}})
    if(disposed){await api(`/api/agents/monitors/${job.value.id}/stop`,{});return}
    poll()
  }catch(e){error.value=e.message}finally{starting.value=false}
}
async function poll() {
  clearTimeout(pollTimer)
  try{job.value=await api(`/api/agents/monitors/${job.value.id}`)}catch(e){error.value=e.message}
  if(!disposed && job.value?.busy)pollTimer=setTimeout(poll,750)
}
async function stop() {
  try{job.value=await api(`/api/agents/monitors/${job.value.id}/stop`,{});poll()}
  catch(e){error.value=e.message}
}
onBeforeUnmount(()=>{disposed=true;generation++;clearTimeout(pollTimer);if(job.value?.busy)fetch(`/api/agents/monitors/${job.value.id}/stop`,{method:'POST',keepalive:true})})
const probability=p=>p==null?'Not returned':String(p)
</script>
<template>
<section aria-label="SDK chart assistant and watchlist" class="agents">
  <h2>Chart assistant &amp; watchlist agents</h2>
  <p><strong>Read-only · all trading remains simulated.</strong> Ask about rules, assess an image, or compare two chart times. No order tools. Questions, bounded conversation history, chart facts and captured PNGs go to OpenAI; chart analysis also uses analyst/reviewer calls.</p>
  <p>History is held in backend RAM for 30 minutes, at most eight turns. New chat, browser reload or backend restart starts fresh. Changing charts retains the conversation for comparisons but clears the current result. LONG corresponds to buy; SHORT positions are unsupported. Sell/close only reduce existing long positions.</p>
  <button :disabled="preparing || sending || job?.busy || starting" @click="prepare">Prepare offline practice charts</button>
  <p v-if="preparing" role="status">Preparing five tickers and three cutoffs; capturing actual browser PNGs…</p>
  <p v-if="demo">{{ demo.label }}. Works when markets are closed; fresh AI assessments still require API access. AMD is deliberately stale; SPY deliberately lacks a capture.</p>
  <div class="controls">
    <label>Assistant chart <select aria-label="Assistant chart" v-model="scope"><option value="selected">Selected main chart</option><option v-if="demo" value="practice">Practice watchlist chart</option></select></label>
    <template v-if="scope==='practice'">
      <label>Practice cutoff <select aria-label="Practice cutoff" v-model="minute"><option v-for="(batch,i) in demo.cycles" :value="i" :key="i">{{ batch[0].cutoff }}</option></select></label>
      <label>Practice ticker <select aria-label="Practice ticker" v-model="ticker"><option v-for="r in rows" :key="r.ticker">{{ r.ticker }}</option></select></label>
    </template>
  </div>
  <div v-if="scope==='practice' && selected" class="selected">
    <h3>{{ selected.ticker }} · {{ selected.cutoff }} · {{ selected.status }}</h3>
    <img v-if="selected.capture" :src="selected.capture.image" alt="Selected practice chart with frozen cutoff and SMA values" />
    <p>Snapshot {{ selected.snapshot_id }} · {{ selected.snapshot.market_data }}</p>
  </div>
  <button :disabled="sending" @click="newChat">New chart chat</button>
  <form @submit.prevent="send">
    <label for="agent-question">Question for chart assistant</label>
    <textarea id="agent-question" v-model="question" maxlength="2000" rows="3" required></textarea>
    <label><input v-model="assessRequested" type="checkbox" /> Request a new chart assessment (uses API)</label>
    <button :disabled="sending || preparing">{{ sending?'Waiting for agent…':'Send to chart assistant' }}</button>
  </form>
  <p v-if="error" role="alert">{{ error }}</p>
  <p v-if="conversation">Conversation {{ conversation.id }} · completed turns {{ conversation.turn }}/8</p>
  <article v-for="(message,i) in messages" :key="i" class="exchange">
    <p><strong>You:</strong> {{ message.question }}</p>
    <p v-if="message.captureError">Chart unavailable: {{ message.captureError }}. Rule lookup can still work.</p>
    <p class="agent-answer"><strong>Agent:</strong> {{ message.answer || message.error }}</p>
    <p v-if="message.late">Reply belongs to an earlier selection; not attached to the current chart.</p>
    <p>Provider {{ message.provider || 'unavailable' }} · model {{ message.model || 'unavailable' }} · calls {{ message.model_calls }}</p>
    <details><summary>Tools and actual returned results</summary><pre>{{ JSON.stringify(message.tools,null,2) }}</pre></details>
  </article>
  <div v-if="assessment" role="region" aria-label="Agent chart result">
    <h3>Same tool result beside its captured chart</h3>
    <img :src="`/api/agents/captures/${assessment.capture_id}/image`" alt="Chart actually assessed by chart assistant" />
    <p>{{ assessment.symbol }} · {{ assessment.decision_time }} · choice {{ assessment.choice || 'No valid choice' }} · probability {{ probability(assessment.probability) }} · {{ assessment.status }}</p>
    <p>Capture {{ assessment.capture_id }} · decision {{ assessment.decision_id }}</p>
    <p>Python facts: {{ assessment.explanation }}</p>
    <p>No order created. {{ assessment.python_check?.reason }}</p>
  </div>
  <div v-else-if="preview"><img :src="preview.image" alt="Chart frozen when the chat message was sent" /></div>
  <h3>Scanner → Decision Agent</h3>
  <p>Scanner reads two completed closes and immutable capture IDs. Python checks its shortlist, then each Decision Agent reads the shared rules and assesses only its bound image. Threshold uses a strict dollar increase; rank by largest increase, then ticker. One cycle at a time.</p>
  <div class="controls">
    <label>Minimum rise $ <input v-model="threshold" type="number" min="0" max="10000" step="0.01" /></label>
    <label>Candidate limit <input v-model="limit" type="number" min="1" max="5" /></label>
    <label>Cycle delay seconds <input v-model="interval" type="number" min="1" max="60" /></label>
    <label>Maximum cycles <input v-model="cycles" type="number" min="1" max="3" /></label>
    <label>Total model-call limit <input v-model="calls" type="number" min="1" max="40" /></label>
  </div>
  <p>Run once starts at the first practice cutoff. Start advances through up to three saved cutoffs. Limits count SDK model requests plus Decision API analyst/reviewer calls. Stop blocks new calls and publication of late results; already-sent requests may finish. Navigation requests Stop; a lost connection can delay it, so server limits also apply.</p>
  <button :disabled="!demo || preparing || starting || job?.busy" @click="run(true)">Run scan once</button>
  <button :disabled="!demo || preparing || starting || job?.busy" @click="run(false)">Start watchlist</button>
  <button :disabled="!job?.busy" @click="stop">Stop watchlist</button>
  <p v-if="job" role="status">Monitor {{ job.status }} · run {{ job.id }} · {{ job.model_calls }}/{{ job.settings.call_limit }} calls · {{ job.provider }} · {{ job.error }}</p>
  <article v-for="(cycle,i) in job?.cycles || []" :key="i">
    <h4>Cycle {{ i+1 }} · {{ cycle.cutoff }} · {{ cycle.status }}</h4>
    <table><thead><tr><th>Ticker</th><th>Two closes / change</th><th>Evidence</th></tr></thead><tbody><tr v-for="r in cycle.rows" :key="r.ticker"><td>{{ r.ticker }}</td><td>{{ r.bars[0].close }} → {{ r.bars[1].close }} / {{ r.change }}</td><td>{{ r.status }}<br>{{ r.bars[0].timestamp }} → {{ r.bars[1].timestamp }}<br>Capture {{ r.capture_id || 'missing' }}</td></tr></tbody></table>
    <div v-for="a in cycle.assessments" :key="a.capture_id">
      <img :src="`/api/agents/captures/${a.capture_id}/image`" :alt="`Assessed ${a.symbol} chart at ${a.decision_time}`" />
      <p>{{ a.symbol }} · {{ a.decision_time }} · {{ a.choice || 'No valid choice' }} · probability {{ probability(a.probability) }} · {{ a.status }} · decision {{ a.decision_id }}</p>
      <p>{{ a.explanation }}</p>
    </div>
    <details><summary>Scanner evidence, tool results and errors</summary><pre>{{ JSON.stringify(cycle.events,null,2) }}</pre></details>
  </article>
  <div ref="host" class="capture-host" aria-hidden="true"></div>
</section>
</template>
<style scoped>
.agents{margin:24px 0;border:1px solid #bdcfdf;border-radius:12px;padding:20px;background:#f7fafc}p,td,pre{overflow-wrap:anywhere}p{font-size:16px}.controls{display:flex;flex-wrap:wrap;gap:16px;margin:16px 0}label{display:block}input{width:80px}select,input,textarea{font:inherit;padding:8px}textarea{display:block;width:95%;margin:8px 0}button{margin:4px}img{max-width:100%;display:block}table{width:100%;font-size:14px}td,th{padding:8px;text-align:left;border-bottom:1px solid #ccc}.agent-answer{white-space:pre-wrap}.exchange{border-left:3px solid #2563eb;padding:0 14px}pre{font-size:13px;max-height:400px;overflow:auto}[role=alert]{color:#a12737}.capture-host{position:fixed;left:-12000px;top:0;width:1000px;height:560px}
</style>
