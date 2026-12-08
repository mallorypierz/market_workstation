<script setup>
import {ref,onMounted,onBeforeUnmount} from 'vue'
const choices=ref([]),selected=ref(''),session=ref(null),question=ref(''),error=ref(''),busy=ref(false),loading=ref(false),provenance=ref('')
let generation=0,alive=true
async function api(path,method='GET',body){
 const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),45000)
 try{
  const r=await fetch(path,{method,signal:controller.signal,headers:{'Content-Type':'application/json'},...(body===undefined?{}:{body:JSON.stringify(body)})})
  const b=await r.json();if(!r.ok)throw new Error(typeof b.detail==='string'?b.detail:'Chat request is invalid or unavailable');return b
 }catch(e){throw new Error(e.name==='AbortError'?'Chat request timed out. Refresh the context before retrying.':e.message)}finally{clearTimeout(timer)}
}
function clear(){
 ++generation;const id=session.value?.id;session.value=null;question.value='';error.value='';busy.value=false;loading.value=false;provenance.value=''
 if(id)fetch('/api/chat/conversations/'+id,{method:'DELETE',keepalive:true}).catch(()=>{})
}
async function inspect(){
 clear();if(!selected.value)return
 const token=generation;loading.value=true
 try{
  const value=await api('/api/chat/conversations','POST',{decision_id:selected.value})
  if(!alive||token!==generation){fetch('/api/chat/conversations/'+value.id,{method:'DELETE',keepalive:true}).catch(()=>{});return}
  session.value=value
 }catch(e){if(token===generation)error.value=e.message}finally{if(token===generation)loading.value=false}
}
async function load(){
 clear();const token=generation;loading.value=true
 try{
  const rows=await api('/api/chat/decisions');if(!alive||token!==generation)return
  choices.value=rows;if(!rows.some(d=>d.id===selected.value))selected.value=rows[0]?.id||''
  await inspect()
 }catch(e){if(token===generation)error.value=e.message}finally{if(token===generation)loading.value=false}
}
async function send(){
 if(!session.value||busy.value||!question.value.trim())return
 const token=generation;busy.value=true;error.value=''
 try{
  const value=await api('/api/chat/conversations/'+session.value.id+'/messages','POST',{message:question.value,turn:session.value.turn})
  if(!alive||token!==generation)return
  session.value=value;provenance.value=value.provider
  if(value.status==='answered')question.value=''
  else error.value=value.error
 }catch(e){if(token===generation)error.value=e.message}finally{if(token===generation)busy.value=false}
}
onMounted(load)
onBeforeUnmount(()=>{alive=false;clear()})
</script>
<template>
<section class="chat" aria-label="Recorded decision text chat">
 <h2>Ask about a recorded decision</h2>
 <p>Read-only text chat about one saved decision, its indicators, linked activity and simulated account. No trading tools, forecasts or access to new prices. Questions, prior replies and the displayed evidence go to OpenAI when you send.</p>
 <label for="chat-decision">Chat decision (symbol / timeframe)</label>
 <select id="chat-decision" v-model="selected" @change="inspect"><option v-for="d in choices" :key="d.id" :value="d.id">{{ d.symbol }} / {{ d.interval }} · {{ d.status }} · {{ d.id }}</option></select>
 <button @click="load">Refresh chat context / new conversation</button>
 <button @click="clear">Clear conversation</button>
 <p v-if="!choices.length&&!loading">No saved decisions. Analyze a chart first, then refresh chat context.</p>
 <p role="status">{{ loading?'Loading recorded context…':busy?'Waiting for AI reply…':session?'Ready for a question or follow-up':'No active conversation' }}</p>
 <p v-if="error" role="alert">{{ error }}</p>
 <div v-if="session">
  <p><strong>{{ session.context.facts_at_decision.symbol }} / {{ session.context.facts_at_decision.interval }}</strong> · {{ session.context.facts_at_decision.market_data }}</p>
  <p>Decision {{ session.context.decision_id }} · Snapshot {{ session.context.snapshot_id }}<br>Context {{ session.context.context_id }} · SHA-256 {{ session.context.sha256 }}</p>
  <p>Frozen decision-time facts: {{ session.context.facts_at_decision.decision_time }} · SMA {{ session.context.facts_at_decision.indicators?.short_window }}/{{ session.context.facts_at_decision.indicators?.long_window }} · Values {{ session.context.facts_at_decision.indicators?.at_candle?.short ?? 'unavailable' }}/{{ session.context.facts_at_decision.indicators?.at_candle?.long ?? 'unavailable' }} · Signal {{ session.context.facts_at_decision.indicators?.at_candle?.signal || 'none / unavailable' }}</p>
  <p>Proposal {{ session.context.analyst_proposal?.action || 'unavailable' }} · Reviewer {{ session.context.roles?.reviewer?.verdict || 'unavailable' }} · {{ session.context.outcome_note }}</p>
  <p>Later recorded outcomes and account as of {{ session.context.record_as_of }}. This context stays frozen during follow-ups; refresh to see newer records.</p>
  <p>Python account facts: Cash {{ session.context.account_at_chat_start?.cash_cents == null?'unavailable':'$'+(session.context.account_at_chat_start.cash_cents/100).toFixed(2) }} · Equity {{ session.context.account_at_chat_start?.equity ?? 'unavailable' }} · Realized P&amp;L {{ session.context.account_at_chat_start?.pnl?.realized ?? 'unavailable' }} · Unrealized {{ session.context.account_at_chat_start?.pnl?.unrealized ?? 'unavailable' }}</p>
  <p>Recorded positions: {{ session.context.account_at_chat_start?.positions?.map(p=>p.symbol+': '+p.quantity+' shares').join(', ') || 'none recorded' }} · Pending orders: {{ session.context.account_at_chat_start?.pending_orders?.length ?? 'unavailable' }}</p>
  <p>Recorded source age at context creation: {{ session.context.freshness_at_chat_start.source_age_seconds ?? 'unavailable' }} seconds. This does not establish live freshness.</p>
  <details><summary>Server evidence supplied to chat</summary><pre>{{ JSON.stringify(session.context,null,2) }}</pre></details>
  <p>Conversation {{ session.id }} · {{ session.turn }}/8 questions · {{ session.model }}<span v-if="provenance"> · {{ provenance }}</span>. Cleared on selection change; expires after 30 minutes or backend restart. No transcript saved to disk.</p>
  <div aria-label="Chat transcript" aria-live="polite"><p v-for="(m,i) in session.history" :key="i"><strong>{{ m.role==='user'?'You':'AI explanation (check against Python facts)' }}:</strong> {{ m.content }}</p></div>
  <form @submit.prevent="send">
   <label for="chat-question">Question or follow-up</label>
   <textarea id="chat-question" v-model="question" maxlength="2000" rows="3" :disabled="busy" placeholder="Why was this decision skipped? Did the proposed trade fill?" />
   <button :disabled="busy||!question.trim()||session.turn>=8">Send question</button>
  </form>
  <p>AI prose may be wrong; it cannot update the server facts or account. Unsupported information is unavailable in this conversation.</p>
 </div>
</section>
</template>
<style scoped>
.chat{padding:20px;margin:24px 0;border:1px solid #9aafc0;border-radius:10px;background:white}select,textarea{display:block;width:100%;box-sizing:border-box;padding:8px;font:inherit}button{margin:8px 8px 8px 0}p{overflow-wrap:anywhere;white-space:pre-wrap}pre{max-height:300px;overflow:auto;font-size:14px}[role=alert]{color:#a22b38}
</style>
