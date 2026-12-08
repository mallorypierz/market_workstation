<script setup>
defineProps({result:Object})
</script>
<template>
  <section v-if="result" aria-label="Decision review" class="review">
    <h4>Proposal and Python checks · no order submitted here</h4>
    <p>Analyst proposal: <strong>{{ result.proposal?.action || 'unavailable' }}</strong><span v-if="result.proposal?.quantity != null"> · Quantity {{ result.proposal.quantity }}</span></p>
    <p>Reviewer verdict: <strong>{{ result.roles?.reviewer?.verdict || result.roles?.reviewer?.status || 'not recorded' }}</strong></p>
    <p>Frozen policy gate: <strong>{{ result.final_check?.passed ? 'PASS' : 'BLOCKED' }}</strong></p>
    <p>Pass / skip reason: {{ result.final_check?.reason || result.validation?.reason || result.status }}</p>
    <p v-if="result.roles?.reviewer?.skip_reason">Reviewer skipped: {{ result.roles.reviewer.skip_reason }}</p>
    <p>Execution eligibility at evaluation: {{ result.order_eligible ? 'preliminary only — rechecks required' : 'not eligible' }}. Order created: no.</p>
    <p v-for="reason in result.execution_assessment?.reasons || []" :key="reason">{{ reason }}</p>
    <p v-if="result.execution_assessment">Checked {{ result.execution_assessment.checked_at }} · Age {{ result.execution_assessment.age_seconds ?? 'unknown' }} seconds / limit {{ result.execution_assessment.max_age_seconds ?? 'unknown' }}. {{ result.execution_assessment.note }}</p>
    <p><strong>Explanation source: Python recorded facts, not model-written rationale.</strong> This provider returns categories; no model rationale is supplied.</p>
    <p>{{ result.explanation }}</p>
    <details><summary>Decision identity and model outputs</summary>
      <p>Decision {{ result.decision_id }} · Snapshot {{ result.snapshot_id }} · SHA-256 {{ result.snapshot_sha256 }}</p>
      <p>{{ result.provider }} / {{ result.model }} · {{ result.model_call }} · {{ result.market_data }}</p>
      <div v-for="(role,name) in result.roles || {}" :key="name">
        <p>{{ name }}: {{ role.status }} · Requested {{ role.model }} · Returned {{ role.returned_model || 'not supplied' }}</p>
        <pre>{{ JSON.stringify(role.output,null,2) }}</pre>
      </div>
    </details>
  </section>
</template>
<style scoped>
.review{border-top:1px solid #cbd8e4;margin-top:16px;padding-top:8px}p{overflow-wrap:anywhere;line-height:1.5}pre{white-space:pre-wrap;overflow-wrap:anywhere}
</style>
