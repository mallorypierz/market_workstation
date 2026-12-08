# Part 4.3 frozen image verification — December 4, 2026

Prompt20 step5 reuses [prompt10a](../prompts/10a-ask-about-chart.md), [captureChart](../frontend/src/chartCapture.js), [chart analysis](../backend/chart_analysis.py), [analyst/reviewer](../backend/decision_review.py) and [AskChart](../frontend/src/AskChart.vue). This is **implemented and controlled/offline verified**. Historical live-image evidence is preserved; no new live provider request occurred. Current live two-role vision verification remains step7.

## Visible image and record identity

The browser freezes the selected completed candle/range first, then renders only the saved candles, volume and SMA/indicator values in a separate Lightweight Charts instance. It exports that chart canvas, adds a header identifying symbol/timeframe, candle open/close, Python SMA settings/values, closing price, snapshot ID, browser capture time and provenance, and binds snapshot ID/digest/range/capture time in PNG metadata. It never takes a screenshot of the whole page or sends other application windows.

The image preview stays unchanged when the live-chart selection changes. After analysis the displayed image comes from the immutable saved-PNG endpoint. Desktop layout places it beside the three answers and review/gate; narrow screens stack them. Result UI links decision and snapshot IDs, snapshot SHA-256, browser-reported capture time, server wall-clock receipt time, PNG SHA-256/dimensions and requested/returned role model names. Missing legacy capture time is explicitly unavailable; historical images are not rewritten. The current capture timestamp is not a new market-observation time.

The three named questions are:

- **action:** propose buy/sell/hold/wait/close against frozen account and strategy rules.
- **crossover:** assess up/down/none/unreadable at the marked cutoff from the chart.
- **evidence:** assess sufficient/insufficient/unreadable visual context.

These compare a visual interpretation with the proposed action and exact Python facts. A reviewer separately accepts or rejects the proposal using the same image/snapshot. Python owns exact averages, signal/account/evidence validation, freshness and final eligibility. Answers are categories, not a model-authored rationale; displayed prose is labeled Python factual explanation.

## What the provider actually receives

The unchanged Decisions request includes one user message containing `input_json.data` (server-loaded frozen snapshot) and `input_image.image_url` (base64 data URL encoding the actual PNG bytes), plus named questions. It is not a filename or OHLC-only request. The analyst and reviewer receive byte-identical PNGs; the reviewer also receives the analyst's categorical proposal and Python observed values. Provider remains OpenAI `/v1/decisions`, configured `gpt-6-luna`; the official [Decisions reference](https://developers.openai.com/api/reference/resources/decisions/methods/create) was rechecked December4 and still documents base64 image input alongside JSON. Further contract details are in [decision documentation](part-4.3-decisions.md). No SDK/model migration or new dependency.

The user sees the image before sending. Sending discloses the chart pixels and frozen market/indicator/simulated-account context to OpenAI in separate bounded role calls. No microphone or other page content is included. Credentials stay server-side. Snapshot data can include receipt/revision details and account activity, not just visible candles. Provider policies govern provider-side retention; local PNGs/decisions remain in SQLite until separately managed by the user.

## Checks and limits

Existing decoder validates bounded PNG encoding, dimensions, RGB/RGBA format, chunks/checksums, decompression size, filters and basic nonblank pixels. Request identity/range must match the stored snapshot and PNG metadata. Optional browser capture time must parse as a timestamp; it is recorded, not trusted as execution authority. Old PNG metadata without this optional time remains compatible. Successful images are stored in `decision_images`; no schema migration is needed because capture/receipt times live in decision result JSON and capture time is in PNG bytes.

Named answers are validated by name/type/choice; malformed/missing/refused answers fail. Unreadable/insufficient visual evidence or a crossover contradicting Python cannot pass the final gate, even if the controlled reviewer accepts. An old market snapshot can still be inspected and receive a policy-valid analysis, but response-time freshness denies execution eligibility. A freshly captured picture of old data does not refresh the data. Ordinary chart requests never place orders, including successful analyses. Existing automation additionally checks image bytes/identity, age/current account and run generation before execution; its code is unchanged in this step.

A metadata match is **not proof that arbitrary pixels depict the snapshot**. The decoder catches blank/corrupt files, not every misleading or unreadable chart. A caller can forge metadata and upload a nonblank unrelated picture; exact pixel-to-market equivalence is not cryptographically established. Verification here checks the trusted browser renderer's actual capture against saved/provider facts and visual inspection. Supplying the snapshot and exact numeric labels may influence a model's answer: agreement alone cannot prove it relied on image pixels. Controlled answers are not vision understanding. Live interpretation still requires step7 observation and candid treatment of legitimate unreadable/skip responses.

## Controlled acceptance checks

Run `python3 docs/vision_ui_check.py` with existing dependencies. It starts isolated services with Yahoo/API credentials disabled and real Chromium. Every positive-case PNG is an actual chart export, not the constructed unit-test PNG helper. The negative blank-image case intentionally uses a blank browser canvas. The guarded `backend/vision_smoke.py` callback decodes image bytes and records hash/dimensions/metadata, exact JSON context, questions and model for each role; normal application launch never imports its test routes.

The browser checks success; missing, invalid, mismatched and blank images; model-declared unreadable/insufficient evidence; contradictory crossover; malformed named answer; refusal; outage; and stale context. Missing/invalid/mismatched/blank images make no provider calls. Other failures retain image/answer evidence as appropriate and remain ineligible. Stale context is retained as an inspectable policy-valid result with freshness failure. All cases leave all six paper ledger tables unchanged, with zero orders/fills.

The runner independently compares saved PNG bytes with browser-exported bytes and retrieved endpoint bytes, both provider hashes, SQLite digest, snapshot chart/SMAs/symbol/timeframe and persisted result JSON. Selection changes leave the frozen preview unchanged. Agent visual inspection of the actual image checks five completed candles at14:30–14:34, prices13/10/7/13/19, SMA2/3 ending16/13 with up crossover, selected14:34 candle closing14:35, AAPL/1m and explicitly constructed provenance. Single-quote OHLC bars appear as horizontal ticks because open=high=low=close; unknown volume remains a gap. These marks match the stored fixture, not a live market capture.

Unit decoder/review tests remain separate from the actual-browser evidence. The new capture-time test shows that a December capture of a stale November decision does not restore eligibility. Existing automation negative tests cover no execution for missing image, failed review, stale result and changed saved bytes. No real-model automated fill or current vision pass is claimed.

## Step7 live check preparation

After separate authorization and securely configured provider access, use the normal UI to freeze an eligible complete chart, inspect its labels/range, and submit one bounded analyst/reviewer request. Retain the actual returned categories/status, role/provider/model identities, saved image bytes/digest, snapshot/capture/receipt times and ledger comparison. A valid skip/unreadable/refusal/outage is evidence, not a reason to force a buy or loop until a preferred result. Keep market provenance separate from model provenance. Do not combine the old November live-image evidence with today's controlled calls into a claimed current live run. Root Part4.2 report and historical PNGs remain preserved.

## Retained evidence and changed files

Final agent-operated Chromium run `20261205T014522-53185` (December4 Eastern/December5 UTC): [12-case result](evidence/part43-vision/result.json), [browser/provider-input/hash/ledger comparisons](evidence/part43-vision/browser.json), [actual exported PNG](evidence/part43-vision/success-capture.png), [image beside answers](evidence/part43-vision/success.png), [contradiction](evidence/part43-vision/contradictory.png), [stale](evidence/part43-vision/stale.png), [outage](evidence/part43-vision/outage.png). All data and responses are explicitly constructed/controlled. SQLite copies remain ignored under test-results/vision-ui.

| Successful controlled record | Value |
| --- | --- |
| Decision | `a7595c3c-283b-4dd8-8a7d-d1040004618a` |
| Snapshot | `efb82f6b-725c-4a4b-9085-e72665c86cf2` |
| Snapshot SHA-256 | `1e8a1c3d987827368868f6e3edddfdade3c85e8aa86d50acbfa1d7db36e94939` |
| PNG SHA-256 | `d60da2fd5ee89f2d1f9aad716fd964e7f0c68ec399daf5ed5ff27209a42a9d27` |
| Browser capture | `2026-12-05T01:45:25.700Z` |
| Server receipt | `2026-12-05T01:45:26.201855+00:00` |
| Requested model / provider | `gpt-6-luna / controlled-test` |
| Answers | `{'action': 'buy', 'crossover': 'up', 'evidence': 'sufficient'}` |

[139 Python tests](evidence/part43-vision/python-tests.txt), nine JS checks and40-module Vue build passed. [Stable-source full SmokeTest](evidence/part43-vision/final-smoke.json) passed both original and Part4.2 scenarios. [Interrupted resume failure](evidence/part43-vision/interrupted-resume-smoke.json) and [Vite hot-reload log](evidence/part43-vision/interrupted-resume-vite.txt) are preserved; editing during that running check invalidated it as a clean baseline. All owned services stopped. [Preservation hashes](evidence/part43-vision/preservation.json) confirm223prior artifacts/manifests unchanged.

Implementation changed: frontend/src/chartCapture.js, AskChart.vue, backend/chart_analysis.py. Compatibility checks updated: backend/chart_check.py and smoke_fixture.py. Added backend/vision_smoke.py, docs/vision_ui_check.py, frontend/tests/vision-check.mjs; extended backend/test_chart_analysis.py. Updated scope/design/schema/README/disclosure/checklist/verification/handoff. No new schema, dependency, model contract, simulator change, live call, commit/push or report replacement.
