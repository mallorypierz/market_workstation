# Activities 4 and 5 — gap audit and implementation plan

December 7, 2026 (Eastern). User requested edits needed to support the two supplied in-class activities. This is new work after published Part 4.3; no new commit/push or submission revision requested. Existing reports and archives remain unchanged.

## Findings

| Activity requirement | Existing reuse | Remaining work |
| --- | --- | --- |
| Agents SDK and function tools | backend/chat.py currently calls Responses directly with no tools | Install approved SDK; introduce bounded Agent/Runner tool loop |
| Rule lookup without chart assessment | backend/chart_analysis.py QUESTIONS; backend/decisions.py gate | Shared rule reader tool; clarification for ambiguous requests; visible tool trace |
| Assess selected image from chat | CandleChart.vue capture, chart_analysis.py, immutable decision snapshots/images | Bind selected capture to server-side tool; no arbitrary tool-supplied ticker/time/image; display same result in chat and chart |
| Same-conversation comparison | Bounded RAM conversations in chat.py explain one saved decision | Retain actual assessment results and compare same ticker/data mode at two cutoffs; New chat isolates history |
| Choice and probability | Named buy/sell/hold/wait/close answers validated by Python | Preserve existing semantics; display provider-returned probability only when validated/available, including zero; never fabricate it |
| Four/five ticker replay watchlist | Recorded AAPL and browser capture infrastructure | Repeatable five-row evidence set, actual saved PNGs and two completed bars; explicit synthetic/stale/missing labels |
| Scanner then Decision Agent | Existing analyst/reviewer is a different workflow | Two SDK agents, read_watchlist tool, checked structured shortlist, candidate-bound assessment tools |
| Monitor controls and limits | Existing automation Stop/generation patterns | Separate read-only Run once/Start/Stop coordinator, one cycle at a time, model + nested decision/review call budget, duplicate and late-result records |
| Evidence and failure tests | Existing isolated correctness/browser harnesses | Rule, ambiguous, comparison/new chat; empty/WAIT scans; wrong ticker/capture, duplicates, missing/stale data, timeout, Stop, limits, advancing cutoff, ledger invariance |

## Implementation decisions

Preserve existing read-only recorded-decision chat and all Part 4.2/4.3 accounting, automation and voice. New chart assistant and watchlist never expose order tools. The lesson's optional SHORT-position extension is excluded: this workstation remains long-only; do not silently redefine sell as opening a short. Reuse the workstation's SMA rules, not the illustrative red/green-candle rule. Explain these differences in the interface/docs.

Suggested initial scanner defaults: strictly positive change between the two completed closes (adjustable dollar threshold), rank by descending dollar increase then ticker, at most three candidates; missing/stale/unreadable captures skipped. Decision Agent reads shared rules before assess_chart. Suggested monitor defaults: five-second cycle interval, three cycles and twenty total model requests (including nested analyst/reviewer requests); no overlapping cycles; Stop fences late publication and new calls. Tests use controlled providers separately from live SDK observations.

Use server-owned immutable snapshots/PNG identities and existing validation. Retain bounded RAM history; restart loses conversations; selection change must not attach a delayed reply to a different chart. Do not use constructed data in normal trading accounts. Saved offline charts must work when markets are closed; their provenance must remain visible. Reuse current private environment-variable key setup; no credentials copied into project files by the agent.

## Dependency CHECK (nothing installed)

Python /Library/Frameworks/Python.framework/Versions/3.12/bin/python3, 3.12.5; Node 24.20.0; npm 11.19.0. Neither openai nor openai-agents installed. `python3 -m pip check`: No broken requirements found. Existing backend/requirements.txt pins websockets==17.4.

Official release metadata: https://pypi.org/pypi/openai-agents/0.24.0/json and https://pypi.org/pypi/openai/3.52.0/json. Both accept Python 3.12. SDK requires websockets>=15,<17, conflicting with project pin17.4. Existing yfinance1.8.0 and Uvicorn0.54.0 require websockets>=13.0, so proposed16.1.1 satisfies their declared constraints; runtime compatibility remains untested.

Ran `python3 -m pip install --dry-run --report /private/tmp/market-agents-dependency-plan.json 'openai-agents==0.24.0' 'openai==3.52.0'`. It resolved but proposed downgrading websockets. Repeated full-project resolution against /private/tmp/market-agents-proposed-requirements.txt with only the websocket pin changed plus the two SDK pins: PASS. No environment or tracked manifest changed. Downloaded package metadata/wheels during dry-run; no installation.

Proposed exact install after approval:

```sh
/Library/Frameworks/Python.framework/Versions/3.12/bin/python3 -m pip install --user 'openai-agents==0.24.0' 'openai==3.52.0' 'websockets==16.1.1'
```

Target: existing Python3.12 user site, /Users/mallorypierz/Library/Python/3.12/lib/python/site-packages. Manifest change: backend/requirements.txt adds both SDK pins and changes websockets17.4 to16.1.1. No new virtual environment or frontend dependency change. Transitive resolution:

openai-agents==0.24.0, openai==3.52.0, griffelib==2.4.1, httpx2==2.18.1, httpcore2==2.18.1, jiter==0.19.0, mcp==2.3.0, mcp-types==2.3.0, PyJWT==2.15.1, python-multipart==0.0.34, websockets==16.1.1, sniffio==1.3.1, jsonschema==4.26.0, sse-starlette==3.7.1, truststore==0.10.5, attrs==26.1.0, cryptography==51.0.1, jsonschema-specifications==2025.9.1, referencing==0.37.0, rpds-py==2026.9.1

Approval is required by AGENTS.md CHECK → TAKE ACTION → VERIFY: “Obtain student approval before installing software or creating/changing a dependency manifest or lockfile.” After approval, install, verify AsyncOpenAI/Agent/Runner/function_tool imports and versions, pip check, SDK schemas and focused offline tests, then full SmokeTest and actual browser states. Backend restart required. Live calls depend on key-bearing student backend; key acceptance alone does not prove all model integrations.


## Follow-up implementation

The student approved the exact dependency changes and reported running the command. Installed versions/imports/pip check were verified; implementation and verification are now documented in [activities-4-5.md](activities-4-5.md). The initial audit above is retained as history, not current setup status.
