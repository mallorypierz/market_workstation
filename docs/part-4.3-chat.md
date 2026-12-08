# Part 4.3 grounded text chat — December 3, 2026

Prompt20 step4 confirmed no reusable typed-chat endpoint or interface. The existing voice summary was reusable. [chat.py](../backend/chat.py) now builds on [voice.database/summary](../backend/voice.py); [main.py](../backend/main.py) transports requests and [DecisionChat.vue](../frontend/src/DecisionChat.vue) presents questions, same-conversation follow-ups and server evidence. This is implemented and offline verified. **Live chatbot verification is pending step7.** Root report remains the published Part4.2 report.

## Supported scope and context

The user chooses one saved decision, labeled with its symbol/timeframe, from up to100 recent records. Chat does not follow the chart's current selection silently: its own decision selector visibly defines the scope. Analyze a chart first if there are no saved decisions. Refresh chat context starts a new conversation and reloads later records. Switching decisions or clearing removes the old transcript and discards late replies.

Python opens SQLite with `mode=ro`, `PRAGMA query_only=ON` and a consistent read transaction. It does not initialize accounts, advance replay, process pending orders or call execution. The context contains:

- Saved decision/snapshot IDs, snapshot digest, context UUID/digest and `record_as_of` wall time.
- Frozen decision-time symbol/timeframe/candle/close/completion, SMA settings/values/crossover, saved named-indicator settings and selected-candle values, source provenance, snapshot reasons, receipt cutoff, configured order size and account-at-decision.
- Analyst proposal/named answers, reviewer verdict/status, Python checks and factual explanation, provider/model/provenance.
- Only linked order/fill/P&L/job rows for this decision, including skipped reasons. No fill is inferred from a valid proposal; unrelated fills are not attributed to it.
- Separately labeled recorded account at chat start: cash, positions, pending orders and latest persisted P&L mark. Equity uses cash when flat, or a matching recorded mark when held; missing/mismatched marks are unavailable. No fresh valuation writes occur.
- Latest recorded receipt/source timestamp for the selected symbol, and source age at context creation. This is not socket status or proof of a currently available feed. Constructed/replay provenance remains explicit even if a legacy mark names the Yahoo adapter.

All follow-ups use the exact same context. The frozen decision-time account can differ from later account facts; neither silently updates during a conversation. Current account rows may include activity outside the selected decision, whereas linked outcomes include only its own activity. Source age also remains frozen. The UI shows identity/as-of boundaries, SMAs, proposal/reviewer, account/P&L/positions and expandable full evidence. Questions may ask why a decision skipped, whether it filled or what changed in the account. Forecasts, general web information, other unsupplied records and new trade requests are outside scope.

## Application API and retention

| Route | Input / result |
| --- | --- |
| GET `/api/chat/decisions` | Recent saved decision IDs/status/scope; no client facts |
| POST `/api/chat/conversations` | Only `decision_id`; creates server-owned frozen context and empty history;201 |
| GET `/api/chat/conversations/{id}` | Current bounded transcript/context, without refreshing facts |
| POST `/api/chat/conversations/{id}/messages` | Only `message` and expected `turn`; returns status/context/history and provider provenance |
| DELETE `/api/chat/conversations/{id}` | Clears server conversation; no database write |

Unknown fields, including balances, history, model, instructions or context, are rejected by strict request schemas. Questions are1–2000 characters; expected turn must be an integer. History is server-owned, at most8 successful question/reply pairs; each accepted reply is1–4000 characters. Context facts are limited to64KiB before their digest; accounts with over100 positions or pending orders are rejected. Excess record context is rejected explicitly rather than silently dropping evidence. No full chart PNG or full observation history is sent.

There are at most32 conversations per process, each valid30minutes from creation. Expired sessions are removed lazily on the next store access. Transcripts are in memory only: no SQLite chat table, browser storage or application transcript log. Reload creates a new conversation; old abandoned sessions expire. Clear/selection change requests deletion; if unreachable, expiration is the fallback. Backend restart loses all chats. This local single-process design is not a multiworker/shared-session service.

Only one turn may run per conversation; stale/duplicate turn numbers return409 and require context refresh. Missing/expired/deleted sessions return410. Invalid input/context/turn limits return422, missing records404, and unavailable evidence/capacity503. A client network timeout can hide a successfully saved answer; GET can recover it, or the UI's refresh starts anew. There is no automatic paid retry.

## Provider contract and untrusted text

Normal mode makes one HTTPS POST to `https://api.openai.com/v1/responses`, fixed model `gpt-6.2-sol`, server-side `OPENAI_API_KEY`, existing TLS trust bundle and Python urllib; no SDK/dependency change. Request includes fixed read-only instructions + serialized EVIDENCE, bounded server-held user/assistant history and current question, `store:false`, `tools:[]`, and `max_output_tokens:1200`. No provider conversation or previous-response ID is used. Provider retention policies still apply; `store:false` is not a promise of zero provider retention.

Official [Responses reference](https://developers.openai.com/api/reference/resources/responses/methods/create) and [GPT-6.2 Sol model documentation](https://developers.openai.com/api/docs/models/gpt-6.2-sol) were inspected during this work, with model support rechecked December3. The new text integration is separate from the existing Decisions/Live contracts; neither is migrated. An initially considered older GPT-4.1-mini model page was marked deprecated, so it was not selected. Documentation does not establish account entitlement or current provider success.

Transport has a30-second network timeout,35-second application deadline and262,144-byte response cap. At most4 provider workers may be active; a timed-out worker keeps its slot until it ends, and cannot save a late result. Duplicate/nonfinite JSON is rejected. Only completed Responses assistant-message `output_text` is accepted; reasoning items are ignored. Tool-call items, empty/oversized/malformed replies or incomplete responses fail closed as text errors. Refusal, configuration error, timeout, unavailable service and busy statuses leave turn/history unchanged and permit explicit retry. Raw provider exceptions/bodies/credentials are not displayed.

The response is **model-written explanatory prose**, unlike the deterministic Python decision explanation. It is labeled separately from authoritative Python facts. Instructions ask it to cite record IDs, explain unavailable information and decline unsupported actions. These instructions do not guarantee factual accuracy or prompt-injection resistance: a plausible incorrect answer can still be displayed. Vue renders both user/provider content through escaped interpolation, with no HTML/Markdown execution. Provider text cannot replace the frozen context, update balances or call any tool. The chat module exposes no path to `paper.execute`; even a model claiming to have traded changes no ledger state. The ordinary decision, voice and automation policies are preserved.

## Verification and remaining limits

[Backend tests](../backend/test_chat.py) cover frozen follow-ups/later refresh, proposal versus filled evidence, skip context, malicious user/provider strings, strict client schemas, history/context limits, malformed/empty/refusal/tool outputs, timeout/outage/late replies, session expiry/deletion/database changes/capacity, concurrent turns, clear during a call, exact transport payload and malformed wire JSON. Tests compare full SQLite dumps or all six accounting tables. They use controlled responses and disposable constructed data.

Run `python3 docs/chat_ui_check.py` for an actual Chromium check with isolated FastAPI/Vue. [Browser checks](../frontend/tests/chat-check.mjs) exercise question/follow-up, filled and skipped selection, unsupported/trade prompts, empty/malformed/timeout/unavailable responses, explicit retry, loading, late reply after selection change, escaped HTML and invalid client facts/history/oversized requests. Python independently compares snapshot digest, linked fills and cash with SQLite. All six ledger tables remain unchanged throughout chat interactions. The fixture uses a real existing-simulator buy at$20, leaving$980/1share; a later$1 accounting mark means$981 equity and-$19 unrealized. A down close proposal is reviewer-vetoed, with no second fill. These are prior seeded activities, not trades performed by chat.

The test-only [chat_smoke.py](../backend/chat_smoke.py) imports the guarded offline fixture, supplies templated controlled answers and disables actual provider calls. Those answers establish wiring/context/UX behavior, not live model comprehension. Normal launch never imports fixture routes. Human microphone participation is not part of this text step. Live response/follow-up quality, citations and entitlement remain pending step7; no new live-model pass is claimed. Final evidence and exact runs are linked below and in [verification.md](verification.md).

## Retained evidence and review summary

Final controlled Chromium run `20261203T205200-51415`: [result](evidence/part43-chat/result.json), [actual contexts/transcripts/provider payloads and before/after ledger](evidence/part43-chat/browser.json). Thirteen controlled callback invocations include twelve checked responses and one intentionally delayed reply discarded after selection change. API request-validation cases do not reach the callback. Agent inspected [follow-up](evidence/part43-chat/followup.png), [unavailable/retry state](evidence/part43-chat/unavailable.png) and [escaped adversarial text](evidence/part43-chat/escaped.png); [loading](evidence/part43-chat/loading.png) and [skip explanation](evidence/part43-chat/skipped.png) are also retained. Constructed unit PNGs seed prior decision records here; this chat check is not new vision-model evidence.

[138 Python tests](evidence/part43-chat/python-tests.txt), nine existing client tests,40-module Vue build and [full browser regression](evidence/part43-chat/final-smoke.json) passed. Both original automation and Part4.2 strategy/backtest remain green. All owned services stopped. [Preservation hashes](evidence/part43-chat/preservation.json) verify207 previous artifacts/manifests unchanged.

Changed implementation files: new backend/chat.py and frontend/src/DecisionChat.vue; route registration in backend/main.py and component import in frontend/src/App.vue. New checks: backend/test_chat.py, fixture-only backend/chat_smoke.py, docs/chat_ui_check.py, frontend/tests/chat-check.mjs. Scope/design/checklist/README/disclosure/verification/handoff updated. Existing simulator, accounting, decision, voice and dependency files were not changed by this step. No commit/push or Part4.3 publication has occurred.
