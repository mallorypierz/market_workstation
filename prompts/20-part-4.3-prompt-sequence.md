# Part 4.3 — AI-assisted automated trading and interaction

Prepared December 1, 2026 from the student's supplied assignment text. The linked [Assignment 4 overview, Section 6](https://psu.instructure.com/courses/2484533/pages/assignment-4-overview-live-market-workstation) could not be retrieved during preparation; its contents were not independently verified. No deadline or additional rubric is inferred.

Use the prompts **one at a time, in order**. Ask: “Execute Prompt 20, step 1.” Each fenced block is a copyable request; the shared rules apply to every step. Writing this sequence authorizes no implementation, provider calls, installations, publication or Canvas submission. Execute a step only when requested. Part 4.2 publication permission does not authorize Part 4.3 publication.

## Existing work to reuse

- [10 — Decision API](10-add-decision-api.md), [decision snapshots](../docs/decisions.md): frozen observations, SMAs and simulated account context.
- [10a — Chart questions](10a-ask-about-chart.md), [chart analysis](../docs/chart-analysis.md): actual frozen PNG input and named answers.
- [11 — Analyst/reviewer](11-add-agent-review.md), [Python final gate](../docs/decision-review.md): separate model roles and deterministic checks.
- [12 — Reviewed automation](12-apply-reviewed-paper-decision.md), [execution documentation](../docs/paper-automation.md): Start/Stop, pending orders, later eligible fills and idempotency.
- [13 — Live speech](13-add-live-speech.md), [voice documentation](../docs/decision-voice.md): read-only discussion of a selected decision through WebRTC.
- [14 — SmokeTest](14-automate-workstation-smoke-test.md), [Part 4.2 sequence](19-part-4.2-prompt-sequence.md): retain offline browser checks, accounting, strategy and backtest regressions.

Code and documentation exist for these paths; that is not proof of current live-provider or audible speech success. Initial inspection found no dedicated text-chat integration in backend/main.py or frontend/src/App.vue; confirm repository-wide before implementing it. The existing gate requires an upward crossover for buy and downward crossover for sell/close; AI cannot override Python checks. Preserve the independent Part 4.2 strategy and backtests.

## Rules shared by every prompt

Read AGENTS.md and handoffs/current.md. Work inside /Users/mallorypierz/Documents/market_workstation. Inspect Git status and preserve concurrent work, starter collection/archive and prior submissions. Follow the required resume SmokeTest, CHECK → TAKE ACTION → VERIFY, and AutoLoop (at most five correction cycles; stop at success or a permission boundary). Inspect runtime versions and manifests; reuse installed environments. Obtain approval before necessary installations or manifest/lockfile changes with purpose, compatible version, command, target and changed files. Do not install future-step dependencies.

Python owns calculations, context construction, validation and execution; FastAPI transports; Vue presents; SQLite records provenance and outcomes. All orders remain simulated, long-only, with no brokerage, borrowing or shorting. Chat and voice are read-only and cannot submit orders. Keep keys server-side and out of source, logs, screenshots and recordings. Do not weaken test-data or execution gates to obtain a demonstration. Verify current provider contracts and model availability against official documentation before changing or using an integration; old model names in project docs are not proof of availability.

For each executed step, update docs/verification.md and handoffs/current.md with exact commands, expected/observed results, failures/corrections, evidence paths, environment and remaining limitations. Update relevant design/README/disclosure documentation. Show changed files and a concise diff summary. Keep provider provenance (controlled/live) separate from market provenance (constructed/replay/historical/current live). A successful response, connected socket, transcript or screenshot alone does not prove a fill, fresh market data or audible speech. Never fabricate evidence or label a plan complete. Stop owned services and release microphone/browser resources.

No commit/push or Canvas submission is authorized by steps 1–8. Step 9 requires its explicit invocation and reviewed changes. Ask for missing credentials or human microphone participation when required, without requesting secrets in chat; finish independent checks while blocked.

## 1. Audit readiness and create a requirement-to-evidence map

```text
Execute the Part 4.3 readiness audit using the shared rules in
prompts/20-part-4.3-prompt-sequence.md. This step is documentation and checks,
not new feature implementation. Inspect existing code, prompts 10–14, tests,
provider configuration, evidence and current handoff. Run the resume SmokeTest.

Create docs/part-4.3-checklist.md mapping every assignment requirement to
implementation files, existing evidence with dates/provenance, remaining gaps,
acceptance checks and planned step. Cover decision input/output/checks; SMA +
AI automation; action/skipped reason/account; grounded text chatbot; chart
image interpretation; two-way live speech; invalid/unavailable/audio failure;
complete trace; live integrations; clean checkout; report/process account;
repository/submitted SHA; accessible 30–60 second combined video.

Confirm whether text chat exists and whether prior voice evidence actually
includes audible input/output and same-session follow-up. Distinguish implemented,
offline verified, live verified and pending. Inspect old provider contracts
against official docs; record uncertainties without installing or migrating.
Document current scope and the smallest remaining plan. Preserve Part 4.1/4.2
report/evidence; root report.md remains the published Part 4.2 report for now.
```

## 2. Verify and finish the decision API and deterministic gate

```text
Follow Prompt 20 shared rules and reuse prompts 10/11 and their implementation.
Fix only gaps identified for the Part 4.3 decision path. Document the actual
endpoint and provider/model contract, server-owned frozen payload, response
schema, status handling and checks. Include symbol/timeframe, completed candle,
source/receipt cutoff, SMAs/crossover, cash, shares, pending activity and size.
Keep proposal-only endpoints unable to execute orders.

Explain the actual policy: an up crossover permits an affordable buy; a down
crossover permits a supported sell/close; model/reviewer can decline; no signal
or rejected/invalid/stale response must not bypass the gate. Preserve hold/wait
semantics. Distinguish model-written rationale from Python factual explanation;
never present a constructed explanation as the model's own reasoning. Show the
proposal, reviewer verdict, final gate and precise pass/skip reason in the UI.

Test malformed JSON/schema, missing/wrong named answers, unsupported actions,
refusal, insufficient cash/shares, incomplete/warm-up/future/stale context,
reviewer rejection, timeouts and unavailable service. Verify untrusted response
text cannot call execution or replace frozen facts. Check persisted snapshot ID,
digest, provider/model, outcomes and unchanged ledger for all proposal-only calls.
Inspect successful and failed states in a running browser. Record controlled
checks honestly; live calls are handled in step 7.
```

## 3. Complete the SMA → AI → simulated-account automation path

```text
Follow Prompt 20 shared rules. Reuse prompt 12 and existing reviewed automation,
accounting and execution rather than building a second simulator. Ensure the
visible workflow traces completed observations -> SMAs/crossover -> immutable
snapshot/fresh chart -> model proposal and review -> Python gate -> order or
skip -> later eligible fill -> cash/shares/equity/P&L. Keep ordinary decision
requests, text chat and voice unable to execute trades.

Show Start/Stop, scope/settings, data provenance, decision/explanation, pending,
filled/rejected/skipped status and resulting account. Explain how this differs
from the provider-independent Part 4.2 strategy. Recheck current cash/shares,
pending orders, snapshot age, run generation and evidence identity before action.
Preserve later-receipt fills, persistent deduplication and atomic account updates.

Test up/buy, down/sell or close, no signal, AI wait/veto, reviewer veto, malformed
response, missing image, price jump/insufficient funds, stale result, duplicate
poll/retry/restart, Stop during a model call and Stop with a pending order.
Compare browser/API records directly with SQLite. A controlled buy then close
must produce known balances exactly once; retain a skipped trace too. Use the
existing narrowly scoped disposable test mode; never enable constructed-data
execution for normal accounts. Preserve replay/live isolation and all Part 4.2
behavior. Explain browser-open scheduling and source-freshness limitations.
```

## 4. Add or complete a grounded text chatbot

```text
Follow Prompt 20 shared rules. Confirm whether a reusable text-chat path exists;
if missing, implement a small FastAPI/Vue conversational interface. Ground it in
server-loaded workstation evidence: selected symbol/timeframe, data provenance
and freshness, indicator settings/values, selected decision and review, linked
orders/fills/skips and simulated account/P&L. Reuse existing read-only summaries
where appropriate. The user should ask a question and a same-conversation
follow-up. State the supported scope instead of implying unlimited data access.

Make context identity/as-of boundary visible. Separate frozen decision-time
facts from later account outcomes. Use bounded server-validated history and
context; reset or explicitly refresh on selection changes. Never accept client
balances or model assertions as authoritative facts. Explain unavailable data
and cite record IDs in the displayed answer/context where practical. Treat user
and provider text as untrusted; render safely and expose no trading tools.

Test questions about why a decision was skipped, actual fills versus proposals,
account changes, unsupported questions, context switching, invalid/oversized
requests, prompt attempts to trade or invent balances, empty/malformed provider
responses, timeout/outage and follow-up behavior. Assert ledger invariance.
Verify actual browser loading/error/retry/reply states and readable evidence.
Document context sent to the provider, conversation retention and limits. Do not
claim a live chatbot pass until step 7 obtains a real provider response.
```

## 5. Verify chart imagery is actually interpreted by the vision model

```text
Follow Prompt 20 shared rules; reuse prompt 10a, frozen chart capture and current
analyst/reviewer image path. Show the selected immutable PNG beside its answers.
Verify the provider receives the actual image bytes, not just OHLC text or a
filename. Link snapshot ID, capture time, PNG digest, provider/model and answers.
Explain which questions it answers and how this helps interpret the chart;
Python remains authoritative for exact SMA values and execution eligibility.

Check candles/timeframe/SMAs in the image match the frozen snapshot. Test missing,
invalid, mismatched, stale or unreadable images and malformed/contradictory model
answers, refusal and outage. These must not create a trade. Retain actual browser
capture evidence and controlled provider input/hash comparison. Do not substitute
constructed unit-test PNGs for the browser capture. Preserve historical images.
Prepare the live-provider check in step 7; mock image answers do not establish
vision integration. Document image/context disclosure and limitations.
```

## 6. Finish and verify two-way live audio lifecycle

```text
Follow Prompt 20 shared rules. Reuse prompt 13 and the existing voice implementation.
Verify the currently supported official live audio API and configuration before
changing transport/model names. Keep server-owned read-only evidence for the
selected decision and its linked simulated outcome; no order tools. Show the
selected context, connection state, active microphone, captions and End control.
Explain frozen context and restart-to-refresh behavior.

Test microphone denial, unavailable device, malformed session response, missing
configuration, provider outage, startup timeout, disconnect mid-session, End
during startup, navigation/unmount, reconnect and close/finalization timeout.
Verify every failure releases local tracks/connections, tells the user what
happened and leaves the ledger unchanged. Separate fake-media unit tests from
actual browser device tests. Never claim captions prove audible playback.

With student microphone/speaker participation where necessary, conduct a real
live session: ask what was decided, hear the answer, ask what happened to the
paper account in the same session and hear the follow-up. Compare speech with
stored records, especially proposal versus filled trade. End and confirm the
microphone indicator clears. Record who operated/heard it, time, provider/model,
selected records and actual result without storing private speech unnecessarily.
If hardware/credentials are unavailable, mark the live criterion pending and
provide exact remaining steps; do not replace it with generated audio.
```

## 7. Verify integrated failures and live-provider evidence

```text
Follow Prompt 20 shared rules. Extend prompt 14's existing offline tests only
where Part 4.3 gaps remain. Run Python correctness tests, Vue build, voice/client
checks and full real-browser SmokeTest. Keep CI deterministic and credential-free;
add required missing chat/audio failure coverage without removing Part 4.2 tests.
Record invalid model responses, decision/chat/vision outage and audio-session
failure with expected skip/error, zero unintended orders and cleanup assertions.

Create docs/part-4.3-evidence.md with a trace table joining source/receipt/candle,
SMA values, snapshot/digest, chart digest, decision/review/gate, job/order/fill and
account totals. Include at least one allowed simulated fill and one checked skip,
verified across SQLite/API/UI. Label market provenance and model provenance
independently on every scenario. Controlled results establish deterministic
correctness; live-provider observations establish actual integration.

Using securely configured credentials, make bounded real-provider checks for
decision/review, image interpretation and grounded text chat; reuse step 6's
verified real two-way audio evidence or finish it. Capture a real-model automated
simulated outcome when an eligible signal occurs. Do not force buy responses,
bypass gates or call repeatedly until a preferred answer appears. If needed use
an isolated explicitly labeled demonstration harness within existing test guards;
never present synthetic/replayed inputs as current live market data. A live model
may legitimately skip: retain its reason, pair with the controlled fill evidence,
and explicitly identify any live execution criterion still unobserved.

Record dates, provider/model, inputs, sanitized outputs, visible results and
limitations. Provider outages/missing hardware remain pending live evidence,
not passes. Do not overwrite older evidence. Stop automation and all owned
services; verify no lingering microphone or pending automated execution.
```

## 8. Prepare the report, clean-checkout evidence and combined video

```text
Follow Prompt 20 shared rules. Preserve the published Part 4.2 report and relevant
disclosure/evidence under docs/archive/part-4.2 with verified copies before changing
root report.md. Preserve Part 4.1 too. Update README, design/SQLite/startup docs,
AI-USE.md, checklist, evidence log and handoff to reflect verified Part 4.3 work.

Draft report.md with: completed requirements; architecture; exact decision input,
response and checks; SMA/AI relationship; automated action or skip and account;
chat/vision/audio context and benefit; invalid/unavailable/audio failure results;
controlled versus live evidence; limitations and pending criteria. Include a
detailed process account of prompts, implementation/reuse, failures, corrections,
human/AI contributions and verification, with supporting links. State all trading
is simulated. Include repository URL and explicit pending submitted-SHA/video/CI
fields until verified. Do not carry forward the Part 4.2 SHA as Part 4.3.

Verify a clean candidate source export using existing dependencies and isolated
storage: documented startup, correctness tests, build and browser checks. Record
exact source identity, environment, dependency reuse and status before/after.
Do not call an uncommitted export a final-SHA checkout; repeat for the actual
committed version in step 9. No installations without approval.

Record ONE actual application video lasting 30–60 seconds, also serving as the
combined demonstration and process screencast. Suggested 58-second storyboard:
0–8s source/provenance and SMAs; 8–23s checked AI decision, explanation, simulated
fill/skip and account; 23–33s grounded text question/reply; 33–42s frozen chart and
vision interpretation; 42–54s actual two-way voice exchange including audible
reply and End; 54–58s tests/process/evidence and simulation label. Adjust timings
to keep everything legible. Show actual recorded results; label cuts/time skips
and pre-recorded live observations honestly. Retain longer source evidence if
needed, but submit only one short combined video link; no separate process video
is required. Do not speed speech beyond intelligibility or fabricate interactions.

Measure final encoded duration, inspect frames and listen to the audio track;
confirm all three interaction modes, required workflow and no exposed secrets.
If capture cannot include actual live audio, identify the gap and request student
recording participation. Prepare accessible hosting after publication authorization.
Show changed paths, diff summary and evidence checklist for review. Do not commit,
push, upload to Canvas or claim public access to unpublished files.
```

## 9. Publish the reviewed submission and verify instructor access

```text
Execute this step only when I explicitly request Prompt 20 step 9 after reviewing
the changes. That request authorizes committing/pushing the reviewed Part 4.3
implementation/evidence and necessary report follow-ups to the existing GitHub
repository. It does not authorize Canvas submission or software installation.

Inspect current Git status and present any changes not covered by prior review.
Check for secrets and unintended generated databases/environments; preserve
student files. Commit and push the reviewed work using the existing repository.
Record the exact implementation/evidence SHA and observe its remote CI result;
never infer remote success from a local pass or another SHA's run.

Verify a clean checkout of that exact SHA using available dependencies, isolated
accounts, documented startup, tests/build and full browser SmokeTest. Record any
reused dependencies and ensure checks leave the checkout clean. Retain failures
and corrections. Fix only in-scope failures and verify any replacement SHA.

Finalize report.md with the repository URL, submitted implementation SHA,
commit-pinned supporting evidence and ONE accessible 30–60 second video link.
Test repository/docs/video access without privileged credentials, play the video
with audio and verify actual duration; do not assume a local file or owner-only
link is accessible to the instructor. If a documentation follow-up commit is
needed, distinguish report revision from tested implementation SHA and verify
its remote checks/access too; avoid self-referential commit-hash claims.

Confirm checklist coverage and any remaining limitations candidly. Update
verification/handoff with exact final links and outcomes. Tell me to upload ONLY
report.md to Canvas for Assignment 4, Part 3: no source files or ZIP archives.
The one short video is also the combined process screencast; detailed process
belongs in the report/evidence log. Do not submit to Canvas on my behalf.
```
