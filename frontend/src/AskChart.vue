<script setup>
import {ref,nextTick} from 'vue'
import {captureChart} from './chartCapture.js'
import DecisionReview from './DecisionReview.vue'
const props=defineProps({freezeRequest:Function,available:Boolean})
const snapshot=ref(null),image=ref(''),questions=ref([]),result=ref(null),error=ref(''),busy=ref(false),host=ref(null)
async function api(path,body) {
  const r=await fetch(path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})
  const text=await r.text();let data
  try {data=JSON.parse(text)} catch {throw new Error(`Backend returned HTTP ${r.status}; check the service and retry the frozen capture.`)}
  if(!r.ok)throw new Error(typeof data.detail==='string'?data.detail:'Request failed');return data
}
async function freeze() {
  error.value='';busy.value=true;result.value=null;image.value='';snapshot.value=null
  try {
    const request=props.freezeRequest() // synchronous selection/range freeze before any await
    questions.value=await api('/api/chart-questions')
    const saved=await api('/api/decision-snapshots',request)
    if(!saved.complete)throw new Error('Cannot capture this cutoff: '+saved.reasons.join('; '))
    snapshot.value=saved;await nextTick()
    image.value=await captureChart(host.value,saved)
  }catch(e){error.value=e.message}finally{busy.value=false}
}
async function analyze() {
  busy.value=true;error.value=''
  try {
    result.value=await api('/api/decisions',{analysis:'chart',snapshot_id:snapshot.value.snapshot_id,
      snapshot_sha256:snapshot.value.sha256,chart_range:snapshot.value.capture_range,image:image.value})
  }catch(e){error.value=e.message}finally{busy.value=false}
}
</script>
<template>
  <section aria-label="Ask about chart" class="analysis">
    <h3>Ask about chart</h3>
    <p>Choose a completed candle, then freeze the visible range through that cutoff. Review the PNG before sending it. Analysis never places an order. Sending shares this chart PNG and frozen market/account context with OpenAI in separate analyst and reviewer calls.</p>
    <button :disabled="busy || !available" @click="freeze">Ask about chart</button>
    <p v-if="busy" role="status">Preparing capture or waiting for analysis…</p>
    <p v-if="error" role="alert">{{ error }} Recapture after correcting the selection.</p>
    <div ref="host" class="capture-host" aria-hidden="true"></div>
    <div class="evidence-layout">
    <div v-if="image && snapshot" class="frozen">
      <h4>Frozen chart preview</h4>
      <p><strong>{{ snapshot.symbol }} · {{ snapshot.interval }} · cutoff {{ snapshot.decision_time }}</strong></p>
      <p>Range {{ snapshot.capture_range.from }} → {{ snapshot.capture_range.to }} · UTC<br>{{ snapshot.market_data }}</p>
      <p>Blue: SMA {{ snapshot.indicators.short_window }} · Purple: SMA {{ snapshot.indicators.long_window }}. Unknown volume is a gap. Selected cutoff marks the last candle.</p>
      <img :src="result?.image?.url || image" alt="Frozen chart sent for analysis" />
      <details open><summary>What the model is asked</summary><ol><li v-for="q in questions" :key="q.name"><strong>{{ q.name }}</strong>: {{ q.instructions }}<br>Allowed: {{ q.choices.map(c=>c.value).join(', ') }}</li></ol></details>
      <p>Frozen account: ${{ snapshot.account.cash.toFixed(2) }} cash · {{ snapshot.account.shares }} shares. Python crossover: {{ snapshot.indicators.at_candle.signal || 'none' }}. Snapshot {{ snapshot.snapshot_id }}.</p>
      <p>Receipt cutoff {{ snapshot.knowledge.receipt_cutoff }} · Configured size {{ snapshot.order_size }} shares. Potentially pending orders at cutoff: {{ snapshot.account.pending_activity?.accepted_without_visible_fill?.length ?? 'not recorded in legacy snapshot' }}.</p>
      <p v-if="snapshot.account.pending_activity">{{ snapshot.account.pending_activity.limitation }} Funds are not reserved.</p>
      <button :disabled="busy || !!result" @click="analyze">Analyze frozen chart</button>
      <p>Live updates and selection changes do not alter this preview. Click Ask about chart again to recapture.</p>
    </div>
    <div v-if="result" aria-label="Chart analysis result" role="status">
      <h4>Model answers · {{ result.model_call }}</h4>
      <p>{{ result.market_data }} · Status: {{ result.status }}</p>
      <table aria-label="Chart analysis answers"><thead><tr><th>Question</th><th>Model answer</th></tr></thead><tbody>
        <tr v-for="q in questions" :key="q.name"><td>{{ q.name }}</td><td>{{ result.answers?.[q.name] || 'Missing' }}</td></tr>
      </tbody></table>
      <p>Python crossover: {{ result.python_crossover || 'unavailable' }} · Visual agreement: {{ result.validation?.visual_matches_python === true ? 'matches' : 'not confirmed' }}</p>
      <DecisionReview :result="result" />
      <p v-if="result.validation?.recapture_required">Recapture the chart with a readable cutoff and enough SMA history before asking again.</p>
      <p>Automated execution eligible: {{ result.order_eligible ? 'yes (proposal only)' : 'no' }} · Order created: no.</p>
      <p>Provider {{ result.provider }} · Requested model {{ result.model }}. Analyst model {{ result.roles?.analyst?.returned_model || result.roles?.analyst?.model }} · Reviewer model {{ result.roles?.reviewer?.returned_model || result.roles?.reviewer?.model }}.</p>
      <p>Snapshot {{ result.snapshot_id }} · Snapshot SHA-256 {{ result.snapshot_sha256 }}</p>
      <p v-if="result.image">Browser-reported capture {{ result.image.captured_at || 'not recorded (legacy image)' }} · Server received {{ result.image.received_at || 'not recorded' }}<br>PNG SHA-256 {{ result.image.sha256 }} · {{ result.image.width }} × {{ result.image.height }}</p>
      <p>The image questions help compare the visible crossover and readability with the proposal. Python owns exact SMA values and execution checks. Controlled answers do not prove live vision interpretation; a metadata match alone cannot verify image content.</p>
      <p>Decision {{ result.decision_id }} <a v-if="result.image" :href="result.image.url" target="_blank">Open saved PNG</a></p>
    </div>
    </div>
  </section>
</template>
<style scoped>
.analysis{margin:24px 0;padding:20px;border:1px solid #cbd8e4;border-radius:10px;background:#f7fafc}
.evidence-layout{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:24px}.frozen:only-child{grid-column:1/-1}@media(max-width:900px){.evidence-layout{grid-template-columns:1fr}}
.capture-host{position:fixed;left:-12000px;top:0;width:1000px;height:560px}
img{display:block;width:100%;max-width:1000px;border:1px solid #dce4e9}
p,li{line-height:1.5;overflow-wrap:anywhere}li{margin-bottom:12px}button{padding:10px 16px}th,td{padding:8px 24px;text-align:left}
[role=alert]{color:#aa2638}a{margin-left:12px}
</style>
