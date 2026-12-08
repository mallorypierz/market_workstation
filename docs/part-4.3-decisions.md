# Part 4.3 decision path — December 1, 2026

Prompt 20 step 2 reuses [prompt 10](../prompts/10-add-decision-api.md), [prompt 11](../prompts/11-add-agent-review.md) and their existing implementation. Changes are confined to frozen decision context, provider-boundary validation, preliminary eligibility, review presentation and controlled checks. No chat, voice, strategy, backtest or order-execution feature was added. All trading remains simulated; the endpoints described here never submit orders, process fills or mutate the six paper-ledger tables.

## Application endpoints and ownership

| Endpoint | Request / response | Effect |
| --- | --- | --- |
| POST `/api/decision-snapshots` | JSON object selecting account_id, symbol, interval, candle_timestamp, short/long, optional receipt_cutoff/chart_range. Defaults live/AAPL/1m/2/3. Returns 201 with immutable snapshot and SHA-256, including completeness/reasons. | Freezes server-loaded evidence; no provider call or paper-account initialization/advancement. |
| GET `/api/decision-snapshots/{snapshot_id}` | Stored snapshot; unknown ID 404. | Read only. |
| POST `/api/decisions` | `{ "snapshot_id": "saved-id" }`; chart mode additionally supplies analysis=`chart`, matching snapshot_sha256/chart_range and PNG data URL. Returns decision ID and terminal status with HTTP 200. | Runs existing bounded analyst/reviewer path, persists result; never executes. Client replacement account facts, instructions or quantities are not used. |
| GET `/api/decisions/{decision_id}` | Stored result exactly; unknown ID 404. | No reevaluation or execution. |
| GET `/api/decisions/{decision_id}/image` | Saved PNG bytes, or 404. | Read only. |

Malformed JSON/non-object request bodies fail FastAPI validation with 422 before evaluation. Missing/unknown snapshot in an object produces a saved `missing_input` result. SQLite unavailability is 503. Business/provider failure statuses generally arrive in HTTP 200; the UI must inspect `status`, not just HTTP success. A process interruption can leave `pending` or `review_pending`; neither is executable or retried automatically.

Python loads observations and account facts in one SQLite read transaction. The browser only supplies selection and image bytes. Snapshot UPDATE/DELETE triggers preserve immutability. The digest covers the stored serialized snapshot including its ID/creation time, not a recursively embedded digest. The result's `snapshot_sha256` and both role digests identify that same evidence.

## What the model receives

The frozen object includes:

- AAPL symbol, interval, selected completed candle, exclusive candle-close decision time and chart range; supported intervals remain 1m/5m/15m/1h/1d.
- Candle OHLC/volume and completion metadata, SMA windows/values and crossover. Missing candle coverage or warm-up makes the snapshot incomplete. Unknown volume remains null.
- Source observations and timestamps, receipt timestamps and authoritative receipt IDs, revision links visible at the cutoff, and market-data provenance. Arrival selection stops at the first future receipt; future corrections and later fills cannot rewrite earlier facts.
- Simulated account identity/mode, starting-cash-derived cash, shares and eligible fills as of close, plus server-configured order size. This is not today's account substituted into an old candle.
- New `account.pending_activity`: `as_of`, `funds_reserved: false`, and `accepted_without_visible_fill` entries containing order ID, symbol/action/quantity, original submission time and receipt boundary. Only accepted initial order receipts visible by the selected close and without a visible fill are included.

**Pending-activity limitation:** the ledger has no dated cancellation/rejection transitions. These entries mean *potentially pending at the cutoff*, not a guaranteed historical pending count. We use initial `paper_requests.response_json` and visible fills, not today's mutable order status or close quantity. A later cancellation must not leak into the earlier context. No funds are reserved; execution must still check current pending orders, cash and shares. Legacy snapshots remain byte-for-byte unchanged and may have no pending-activity field.

Both roles receive the same snapshot. The reviewer additionally receives the validated analyst choice/named answers and Python's observed rule values. Chart mode gives each role the identical frozen PNG in an `input_image.image_url` data URL beside `input_json.data`; mismatched snapshot/range/digest or undecodable PNG is rejected.

## Provider contract and response schema

The configured server destination remains POST `https://api.openai.com/v1/decisions`, model `gpt-6-luna`, with `OPENAI_API_KEY` in the backend process environment. Python urllib uses verified TLS and the existing trust bundle; no SDK or dependency was added. The [official create reference](https://developers.openai.com/api/reference/resources/decisions/methods/create) and [Decisions guide](https://developers.openai.com/api/docs/guides/decisions) were checked December 1. They document this endpoint/model and typed inputs/named categorical answers. This documentation check does not establish current account access; live calls are reserved for step 7.

The text analyst uses a serialized snapshot in `input` and one named choice question `paper_action`, allowing buy/sell/hold/wait/close. Chart analysis uses action/crossover/evidence questions. The reviewer has one `review_verdict` question allowing accept and the existing named rejection categories. Typical accepted provider output shape is:

```json
{"model":"gpt-6-luna","answers":[{"name":"paper_action","type":"choice","choice":"buy"}]}
```

Refusal is a distinct answer type. Wrong/missing names, unexpected categories/types and duplicate named answers are invalid. Provider extra fields cannot replace snapshot facts or order size; free-form rationale/commands are not executed or treated as authoritative. Only bounded visible categorical output and model identity are retained. Vue uses text interpolation, not HTML rendering.

Before either role call, frozen JSON context is conservatively limited to 256 KiB UTF-8, 10,000 visited values and 32 nested containers, including the reviewer wrapper. These match the documented JSON-input limits; the same conservative bound applies to the text-serialized snapshot. Oversized evidence is refused as `input_too_large` (or `review_input_too_large`), never silently truncated. Narrowing only the displayed chart may not reduce all source-history evidence; a future large-history use case would need a separately verified context-reduction design.

Each role gets at most one call and a 30-second deadline; no automatic retries. Late replies cannot overwrite the stored timeout. The HTTP reader rejects responses over 2,000,000 bytes, invalid JSON, duplicate object keys and nonfinite JSON constants. HTTP/TLS/network errors are generic provider_error, without saving raw error bodies or secrets. An unavailable key produces configuration_error with zero calls.

Application result fields:

| Field | Meaning |
| --- | --- |
| decision_id, snapshot_id, snapshot_sha256 | Persisted decision and exact frozen evidence identity. |
| provider, model, model_call, market_data | Separate provider and market provenance; requested model and call/attempt labels. |
| proposal | Validated categorical action and server-calculated quantity, or null. |
| roles.analyst / roles.reviewer | Status, call count, deadline/times, requested/returned model when supplied, categorical output and snapshot/image digests. |
| final_check | Frozen account/strategy/image checks, reviewer acceptance, passed flag and specific reason; provisional/failed states cannot pass. |
| execution_assessment | Response-time checked_at, age_seconds, max_age_seconds, fresh, eligible, reasons and independent-recheck note. |
| validation, explanation, explanation_source | Validation detail and Python factual explanation; not a model-authored rationale. |
| order_eligible, order_created | Preliminary response-time eligibility; order_created always false here. Eligibility is not an order or reusable authorization. |

The same ID/result is stored before network I/O and updated after each role; database locks are not held across provider calls. Full returned cases are retained in [controlled browser evidence](evidence/part43-decisions/browser.json).

## Policy and two separate gates

| Action | Frozen account rule | SMA strategy rule | Order intent |
| --- | --- | --- | --- |
| buy | Configured size affordable at cent-rounded close | Confirmed up crossover | Configured size |
| sell | Configured size does not exceed shares | Confirmed down crossover | Configured size |
| close | Open position | Confirmed down crossover | All frozen shares; actual execution rechecks |
| hold | Open position | No down crossover | No order |
| wait | Flat account | Permitted even on up crossover | No order |

This preserves the existing policy: AI may decline an up signal by waiting; a reviewer may veto any proposal. With a position on a down signal, hold is blocked under the existing rule; a reviewer can still reject execution. No-signal buy/sell/close, insufficient cash/shares, invalid or rejected responses cannot pass. Image answers must also agree with Python and report sufficient readable evidence. Reviewer acceptance does not override deterministic checks.

`final_check.passed` evaluates **frozen historical policy**, so a valid historical analysis can still pass. `execution_assessment.eligible` additionally requires executable provenance and a non-hold/wait action, and a nonnegative age no greater than `MARKET_DECISION_MAX_AGE_SECONDS` (default 120; allowed 1–3600). It is calculated **after** review: a response that becomes stale while the model runs is ineligible. Invalid age configuration or future context is also ineligible. Exactly 120 seconds is allowed at the default; any later instant is stale. This assessment is recorded at response time; a later GET does not renew it.

The UI labels the frozen-policy gate and current-at-evaluation eligibility separately, and says no order was submitted. Existing automation still independently validates expiry at application/fill, identity, generation/Stop, image evidence and balances. Its narrowly guarded constructed-data test account remains distinct. No execution rules or bypasses were added here.

## Failure statuses and presentation

| Status group | Meaning / visible behavior |
| --- | --- |
| valid | Analyst and reviewer accepted by frozen rules; may still be execution-ineligible due to age, provenance or hold/wait. |
| missing_input | Missing/incomplete/warm-up/future candle/account context; provider not called. Specific snapshot reasons preserved. |
| malformed_answer, missing_answers, refused | Invalid named response or refusal; no eligible action. |
| invalid_proposal, blocked_by_rules | Unsupported cash/share/signal/evidence outcome. Public wrapper generally reports blocked_by_rules after review and retains original analyst validation. |
| snapshot_mismatch, unreadable_image, conflicting_signal, insufficient_evidence | Image/context or visual-answer failure; never eligible. Wrapper may report blocked_by_rules after review when a parsed action exists; analyst validation remains inspectable. |
| configuration_error, provider_error, timeout | No key, unavailable/failed provider or deadline. Reviewer skipped if analyst cannot supply a validated choice. |
| review_rejected, review_timeout, review_refused, review_malformed_answer, review_provider_error, review_configuration_error | Reviewer veto/failure; specific verdict/status visible and final gate blocked. |
| input_too_large, review_input_too_large | Evidence exceeds local bounds; affected role makes zero network calls. |

The chart-result UI now explicitly shows analyst proposal/quantity, reviewer verdict/status, policy PASS/BLOCKED, precise pass/skip reason, preliminary execution eligibility and its reasons. Identity/model outputs are expandable. The frozen preview shows receipt cutoff, configured size and potentially-pending activity with its limitation. No category output is represented as private model reasoning or a generated rationale.

## Controlled verification and evidence

Run with existing dependencies:

```sh
python3 -m unittest backend.test_decision_path backend.test_decision_review backend.test_decisions backend.test_chart_analysis backend.test_automation -q
python3 docs/decision_ui_check.py
python3 docs/smoke_test.py
```

The focused browser runner starts isolated FastAPI/Vue and real Chromium, strips the provider key, disables Yahoo, blocks browser non-localhost requests and uses only the existing explicitly opted-in fixture. It covers accepted buy, reviewer veto, malformed answers, refusal, timeout, unavailable service and stale analysis. After each fixture setup/clock change it compares **all six ledger tables across freeze → decision → saved GET**, then independently compares persisted SQLite results/provider/model/status/digest. This excludes unrelated startup schema initialization and market-clock valuation from the proposal-only boundary. All cases create zero orders/fills. Cleanup stops owned services and browser.

[Focused result](evidence/part43-decisions/result.json), [browser/ledger comparisons](evidence/part43-decisions/browser.json), [accepted case](evidence/part43-decisions/success.png), [review veto](evidence/part43-decisions/veto.png), [stale context](evidence/part43-decisions/stale.png), [provider failure](evidence/part43-decisions/failure.png). The agent inspected accepted/veto/stale screenshots for readable actual UI, not mockups. These show a constructed November 9 fixture clock; run dates are December 1 UTC in the result files.

Tests also cover malformed provider JSON through the persisted review path, oversized/duplicate/nonfinite JSON, malformed HTTP bodies, missing/wrong names, unsupported actions, cash/shares/hold/wait policy, future/warm-up context, reviewer failures, delayed responses, restart persistence and immutable snapshot identity. Client/provider attempts to replace facts or issue commands leave snapshots and ledger unchanged. Pending-order tests compare before/after later fills/status changes without leaking them into earlier context.

Failures and corrections are retained in [verification.md](verification.md): the existing eligibility unit fixture needed an explicit fresh clock; the first browser harness compared across unrelated startup/clock writes, then was corrected to assert the precise request boundary without weakening ledger comparisons. [Initial browser failure](evidence/part43-decisions/initial-browser-failure.json) is retained. No production test-data gate or accounting assertion was relaxed. Current live inference, credentials and provider availability were not tested; step 7 owns those observations.
