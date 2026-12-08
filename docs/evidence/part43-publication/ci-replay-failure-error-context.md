# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: smoke.spec.js >> offline workstation: replay, indicators, chart review, automated paper ledger
- Location: tests/smoke.spec.js:4:1

# Error details

```
Test timeout of 180000ms exceeded.
```

```
Error: locator.selectOption: Test timeout of 180000ms exceeded.
Call log:
  - waiting for getByLabel('Inspect candle (UTC)', { exact: true })
    - locator resolved to <select id="candle" data-v-d94e32cf="">…</select>
  - attempting select option action
    - waiting for element to be visible and enabled
  - element was detached from the DOM, retrying

```

# Page snapshot

```yaml
- main [ref=e3]:
  - heading "Market Workstation" [level=1] [ref=e4]
  - region "Replay · AAPL · 1m candles" [ref=e5]:
    - generic [ref=e6]:
      - generic [ref=e7]:
        - heading "Replay · AAPL · 1m candles" [level=2] [ref=e8]
        - paragraph [ref=e9]: Replay · recorded Yahoo observations · live feed disconnected
      - button "Reload history" [ref=e10] [cursor=pointer]
    - note [ref=e11]:
      - strong [ref=e12]: OFFLINE SMOKETEST · constructed events and controlled provider
    - generic [ref=e13]:
      - generic [ref=e14]: Short SMA
      - spinbutton "Short SMA" [ref=e15]: "2"
      - generic [ref=e16]: Long SMA
      - spinbutton "Long SMA" [ref=e17]: "3"
      - button "Apply SMA windows" [ref=e18] [cursor=pointer]
    - paragraph [ref=e19]: "Blue: short SMA (2). Purple: long SMA (3). Completed candles only; gaps are unavailable. Changing windows restarts replay."
    - generic [ref=e20]:
      - generic [ref=e21]: Mode
      - combobox "Mode" [ref=e22]:
        - option "Live / history"
        - option "Replay" [selected]
      - generic [ref=e23]: Symbol / source
      - combobox "Symbol / source" [ref=e24]:
        - option "AAPL · recorded" [selected]
      - generic [ref=e25]: Timeframe
      - combobox "Timeframe" [ref=e26]:
        - option "1 minute" [selected]
        - option "5 minutes"
        - option "15 minutes"
        - option "Hourly"
        - option "Daily"
    - group "Saved indicators for AAPL · 1m" [ref=e27]:
      - generic [ref=e29]:
        - generic [ref=e30]: Indicator type
        - combobox "Indicator type" [ref=e31]:
          - option "Simple moving average" [selected]
          - option "Rolling price range"
        - generic [ref=e32]: Indicator name
        - textbox "Indicator name" [ref=e33]
        - generic [ref=e34]: Window
        - spinbutton "Window" [ref=e35]: "2"
        - button "Add indicator" [ref=e36] [cursor=pointer]
      - paragraph [ref=e37]: "Uses completed candles: close. Units: price units."
      - paragraph [ref=e38]: Saved automatically in SQLite for this symbol/source/interval. Adding an indicator restarts replay.
      - table "Saved indicator values" [ref=e39]:
        - rowgroup [ref=e40]:
          - row [ref=e41]:
            - columnheader "Name" [ref=e42]
            - columnheader "Type" [ref=e43]
            - columnheader "Window" [ref=e44]
            - columnheader "Value at selected candle" [ref=e45]
            - columnheader "Units" [ref=e46]
        - rowgroup [ref=e47]:
          - row [ref=e48]:
            - cell "Smoke SMA" [ref=e49]
            - cell "sma" [ref=e50]
            - cell [ref=e51]:
              - spinbutton "Window for Smoke SMA" [ref=e52]: "3"
              - button "Save Smoke SMA window" [ref=e53] [cursor=pointer]
              - text: "Saved: 3"
            - cell "Unavailable" [ref=e54]
            - cell "price units" [ref=e55]
    - generic [ref=e56]:
      - generic [ref=e57]: Receipt range start (UTC, inclusive)
      - textbox "Receipt range start (UTC, inclusive)" [ref=e58]:
        - /placeholder: 2026-11-12T14:30:00Z
        - text: 2026-11-09T14:30:10Z
      - generic [ref=e59]: Receipt range end (UTC, exclusive)
      - textbox "Receipt range end (UTC, exclusive)" [ref=e60]:
        - /placeholder: 2026-11-12T14:32:00Z
        - text: 2026-11-09T14:35:10.000001Z
      - generic [ref=e61]:
        - button "Load selection" [ref=e62] [cursor=pointer]
        - button "Play replay" [active] [ref=e63] [cursor=pointer]
        - button "Next observation" [ref=e64] [cursor=pointer]
        - button "Restart replay" [ref=e65] [cursor=pointer]
      - paragraph [ref=e66]: Replay uses original receipt order at accelerated speed. Source timestamps are unchanged. The recorded session is read-only.
    - generic [ref=e67]:
      - generic [ref=e68]:
        - term [ref=e69]: Feed status
        - definition [ref=e70]: Replay
      - generic [ref=e71]:
        - term [ref=e72]: Browser → FastAPI
        - definition [ref=e73]: replay HTTP · no live stream
      - generic [ref=e74]:
        - term [ref=e75]: Yahoo socket
        - definition [ref=e76]: disconnected
      - generic [ref=e77]:
        - term [ref=e78]: Latest source age
        - definition [ref=e79]: Not applicable (Replay)
      - generic [ref=e80]:
        - term [ref=e81]: Session
        - definition [ref=e82]: recorded session
    - paragraph [ref=e83]: Volume is estimated from changes in Yahoo daily cumulative shares. Missing baselines, resets or ambiguous updates remain Unknown; estimates are not exact exchange minute totals.
    - status [ref=e84]: Replay ready · 0 / 6 recorded deliveries
    - generic "Backend candlesticks above aligned trading volume bars" [ref=e85]:
      - table [ref=e87]:
        - row [ref=e88]:
          - cell
          - cell [ref=e89]
          - cell [ref=e93]
        - row [ref=e97]:
          - cell [ref=e98]
        - row [ref=e100]:
          - cell
          - cell [ref=e101]:
            - link "Charting by TradingView" [ref=e105] [cursor=pointer]:
              - /url: https://www.tradingview.com/?utm_medium=lwc-link&utm_campaign=lwc-chart&utm_source=127.0.0.1/&utm_content=lwc-5.3.0
          - cell [ref=e110]
        - row [ref=e114]:
          - cell
          - cell [ref=e115]
          - cell [ref=e119]
    - list "Confirmed SMA crossovers"
    - region "Ask about chart" [ref=e122]:
      - heading "Ask about chart" [level=3] [ref=e123]
      - paragraph [ref=e124]: Choose a completed candle, then freeze the visible range through that cutoff. Review the PNG before sending it. Analysis never places an order. Sending shares this chart PNG and frozen market/account context with OpenAI in separate analyst and reviewer calls.
      - button "Ask about chart" [disabled] [ref=e125] [cursor=pointer]
    - region "Paper automation" [ref=e127]:
      - heading "Paper automation · simulation only" [level=3] [ref=e128]
      - paragraph [ref=e129]: Newly completed candles receive a fresh frozen PNG, analyst proposal and reviewer verdict. Approved orders wait for the next observed price. Manual chart questions never execute.
      - paragraph [ref=e130]: This reviewed bot can decline an SMA signal. The separate Part 4.2 SMA strategy executes its deterministic policy without model calls. Voice discussions are read-only.
      - paragraph [ref=e131]: Keep this dashboard open to schedule chart captures. Socket connectivity does not prove fresh market data. A pending order can still fill on the backend until Stop is acknowledged or the decision expires.
      - paragraph [ref=e132]: "Source: OFFLINE SMOKETEST · constructed events and controlled provider · Feed replay · Source age unavailable seconds. Replay automation is disabled."
      - button "Start paper automation" [disabled] [ref=e133] [cursor=pointer]
      - button "Stop paper automation" [disabled] [ref=e134] [cursor=pointer]
      - status [ref=e135]: Stopped. Stop invalidates pending replies and unfilled automated orders.
    - region "Deterministic SMA strategy" [ref=e137]:
      - heading "SMA strategy · simulated only · no AI" [level=2] [ref=e138]
      - paragraph [ref=e139]: "AAPL: buy one share on a confirmed upward crossover when flat and affordable; close on a downward crossover. No borrowing, shorting or pyramiding. Each new run has its own $1,000 account."
      - paragraph [ref=e140]: Orders wait for a later eligible receipt. Zero fees, spread and slippage; full fills. Stale source quotes may fill. Evaluation advances on receipts, not a timer; unfinished candles wait for another receipt. Closing this page does not stop an enabled run.
      - paragraph [ref=e141]: Chart replay does not drive this strategy. Existing runs continue on forward receipts; switch to Live / history to start a run.
      - generic [ref=e142]:
        - generic [ref=e143]:
          - text: Strategy short window
          - spinbutton "Strategy short window" [ref=e144]: "2"
        - generic [ref=e145]:
          - text: Strategy long window
          - spinbutton "Strategy long window" [ref=e146]: "3"
        - generic [ref=e147]:
          - text: Strategy timeframe
          - combobox "Strategy timeframe" [ref=e148]:
            - option "1m" [selected]
            - option "5m"
            - option "15m"
            - option "1h"
            - option "1d"
        - button "Start new SMA run" [disabled] [ref=e149] [cursor=pointer]
        - button "Retry SMA start" [disabled] [ref=e150] [cursor=pointer]
      - generic [ref=e151]:
        - text: Saved SMA run
        - combobox "Saved SMA run" [ref=e152]:
          - option "Select a run" [selected]
    - region "Local paper account" [ref=e153]:
      - heading "Paper account · simulated only" [level=2] [ref=e154]
      - paragraph [ref=e155]: No real trades. Zero fees. Orders wait for the next eligible observed price after submission; available cash and shares are rechecked at fill.
      - button "Start new replay paper account" [ref=e156] [cursor=pointer]
      - paragraph [ref=e157]: Replay paper accounts are independent. Rewinding requires a new account; existing orders and fills remain recorded.
      - status
    - paragraph [ref=e158]:
      - text: TradingView Lightweight Charts™Copyright (с) 2025 TradingView, Inc.
      - link "TradingView" [ref=e159] [cursor=pointer]:
        - /url: https://www.tradingview.com/
  - region "Historical backtest" [ref=e160]:
    - heading "Historical backtest" [level=2] [ref=e161]
    - paragraph [ref=e162]:
      - strong [ref=e163]: SIMULATION · isolated account · no model or broker
    - paragraph [ref=e164]: One share on confirmed upward crossing when flat and affordable; close on downward crossing. Signals queue orders for a later eligible price. Live account state is separate.
    - generic [ref=e165]:
      - generic [ref=e166]:
        - generic [ref=e167]:
          - text: Dataset
          - combobox "Dataset" [ref=e168]:
            - option "OFFLINE constructed receipt fixture (6 records)" [selected]
        - generic [ref=e169]:
          - text: Symbol
          - combobox "Symbol" [ref=e170]:
            - option "AAPL" [selected]
        - generic [ref=e171]:
          - text: Timeframe
          - combobox "Timeframe" [ref=e172]:
            - option "1m" [selected]
            - option "5m"
            - option "15m"
            - option "1h"
            - option "1d"
        - generic [ref=e173]:
          - text: Warm-up start UTC
          - textbox "Warm-up start UTC" [ref=e174]: 2026-11-09T14:30:10Z
        - generic [ref=e175]:
          - text: Evaluation start UTC
          - textbox "Evaluation start UTC" [ref=e176]: 2026-11-09T14:30:10Z
        - generic [ref=e177]:
          - text: End exclusive UTC
          - textbox "End exclusive UTC" [ref=e178]: 2026-11-09T14:35:10.000001Z
        - generic [ref=e179]:
          - text: Short window
          - textbox "Short window" [ref=e180]: "2"
        - generic [ref=e181]:
          - text: Long window
          - textbox "Long window" [ref=e182]: "3"
        - generic [ref=e183]:
          - text: Starting cash USD
          - textbox "Starting cash USD" [ref=e184]: "1000.00"
      - paragraph [ref=e185]: "Available selection: 2026-11-09T14:30:10Z → 2026-11-09T14:35:10.000001Z. Constructed correctness data; NOT live or historical Yahoo evidence"
      - button "Run new backtest" [ref=e186] [cursor=pointer]
    - status [ref=e187]: "Run status: Idle · ID: none"
    - generic [ref=e188]:
      - text: Saved run
      - combobox "Saved run" [ref=e189]:
        - option "Select a saved run" [selected]
    - button "Load saved result" [disabled] [ref=e190] [cursor=pointer]
    - button "Refresh saved results" [ref=e191] [cursor=pointer]
  - region "Recorded decision text chat" [ref=e192]:
    - heading "Ask about a recorded decision" [level=2] [ref=e193]
    - paragraph [ref=e194]: Read-only text chat about one saved decision, its indicators, linked activity and simulated account. No trading tools, forecasts or access to new prices. Questions, prior replies and the displayed evidence go to OpenAI when you send.
    - text: Chat decision (symbol / timeframe)
    - combobox "Chat decision (symbol / timeframe)" [ref=e195]
    - button "Refresh chat context / new conversation" [ref=e196] [cursor=pointer]
    - button "Clear conversation" [ref=e197] [cursor=pointer]
    - paragraph [ref=e198]: No saved decisions. Analyze a chart first, then refresh chat context.
    - status [ref=e199]: No active conversation
  - region "Decision voice conversation" [ref=e200]:
    - heading "Discuss a recorded decision by voice" [level=2] [ref=e201]
    - paragraph [ref=e202]: AI-generated voice · read-only conversation. Your microphone audio and this decision summary go to OpenAI when you start. Voice cannot place paper orders.
    - text: Selected decision
    - combobox "Selected decision" [ref=e203]
    - button "Refresh saved decisions" [ref=e204] [cursor=pointer]
    - paragraph [ref=e205]: No saved decisions. Analyze a chart first, then refresh.
    - button "Start voice" [disabled] [ref=e206] [cursor=pointer]
    - button "End voice" [disabled] [ref=e207] [cursor=pointer]
    - status [ref=e208]: Idle · Microphone off
    - generic "Voice playback" [ref=e209]
    - paragraph [ref=e210]: Ask “What did the agents decide for this symbol?” Then ask “What happened to the paper account?” Stay in the same session for follow-ups. The summary is frozen at startup. End and restart to refresh later outcomes; reconnect starts a new conversation. Captions retain only the latest 300 entries until restart or navigation.
  - paragraph [ref=e211]: Local connection check
  - button "Check backend" [ref=e212] [cursor=pointer]
  - generic [ref=e213]: Not checked
  - paragraph [ref=e214]:
    - link "Open synthetic one-minute candle history" [ref=e215] [cursor=pointer]:
      - /url: /api/history
  - paragraph [ref=e216]: Live and synthetic sources are explicitly labeled in the chart. Regular-session candles only.
```

# Test source

```ts
  1   | import {test,expect} from '@playwright/test'
  2   | import fs from 'node:fs'
  3   | 
  4   | test('offline workstation: replay, indicators, chart review, automated paper ledger',async({page,context})=>{
  5   |   await context.route('**/*',route=>new URL(route.request().url()).hostname==='127.0.0.1'?route.continue():route.abort())
  6   |   const errors=[];page.on('pageerror',e=>errors.push(e.message))
  7   |   const api=async(path,body)=>{const r=await page.request[body===undefined?'get':'post'](path,body===undefined?{}:{data:body});expect(r.ok(),await r.text()).toBeTruthy();return r.json()}
  8   |   const control=body=>api('/api/smoke/control',body),evidence=()=>api('/api/smoke/evidence')
  9   |   const auto=page.getByRole('region',{name:'Paper automation'}) // section aria-label maps to region
  10  |   const ask=page.getByRole('region',{name:'Ask about chart'})
  11  |   await page.goto('/')
  12  |   await expect(page.getByText('OFFLINE SMOKETEST · constructed events and controlled provider',{exact:true}).first()).toBeVisible()
  13  |   await page.getByLabel('Mode',{exact:true}).selectOption('replay')
  14  |   await page.getByLabel('Indicator name',{exact:true}).fill('Smoke SMA')
  15  |   await page.getByLabel('Window',{exact:true}).fill('2')
  16  |   await page.getByRole('button',{name:'Add indicator',exact:true}).click()
> 17  |   async function play(){await page.getByRole('button',{name:'Play replay',exact:true}).click();await expect(page.getByText('Replay complete · 6 / 6 recorded deliveries',{exact:true})).toBeVisible();await page.getByLabel('Inspect candle (UTC)',{exact:true}).selectOption({label:'2026-11-09 14:34 UTC'})}
      |                                                                                                                                                                                                                                                                  ^ Error: locator.selectOption: Test timeout of 180000ms exceeded.
  18  |   await play()
  19  |   const row=page.getByRole('table',{name:'Saved indicator values'}).getByRole('row').filter({hasText:'Smoke SMA'})
  20  |   await expect(row.locator('td').nth(3)).toHaveText('16') // (13+19)/2
  21  |   await page.getByLabel('Window for Smoke SMA',{exact:true}).fill('3')
  22  |   await page.getByRole('button',{name:'Save Smoke SMA window',exact:true}).click()
  23  |   await play();await expect(row.locator('td').nth(3)).toHaveText('13') // (7+13+19)/3
  24  |   await page.getByLabel('Mode',{exact:true}).selectOption('live')
  25  |   await page.getByLabel('Inspect candle (UTC)',{exact:true}).selectOption({label:'2026-11-09 14:34 UTC'})
  26  |   await ask.getByRole('button',{name:'Ask about chart',exact:true}).click()
  27  |   await expect(ask.getByRole('img',{name:'Frozen chart sent for analysis'})).toBeVisible()
  28  |   await ask.getByRole('button',{name:'Analyze frozen chart',exact:true}).click()
  29  |   await expect(ask.getByText('Status: valid',{exact:false})).toBeVisible()
  30  |   await expect(ask.getByRole('row').filter({hasText:'action'}).getByRole('cell').nth(1)).toHaveText('buy')
  31  |   await expect(ask.getByRole('row').filter({hasText:'crossover'}).getByRole('cell').nth(1)).toHaveText('up')
  32  |   await expect(ask.getByRole('row').filter({hasText:'evidence'}).getByRole('cell').nth(1)).toHaveText('sufficient')
  33  |   let saved=await evidence();expect(saved.fills).toHaveLength(0);expect(saved.calls).toHaveLength(2)
  34  |   expect(saved.calls.every(c=>c.width>=320&&c.height>=200&&c.symbol==='AAPL'&&c.candle==='2026-11-09T14:34:00Z')).toBeTruthy()
  35  |   expect(saved.calls[0].sha256).toBe(saved.calls[1].sha256)
  36  |   await control({provider_mode:'failure'})
  37  |   await ask.getByRole('button',{name:'Ask about chart',exact:true}).click()
  38  |   await ask.getByRole('button',{name:'Analyze frozen chart',exact:true}).click()
  39  |   await expect(ask.getByText('Status: provider_error',{exact:false})).toBeVisible()
  40  |   expect((await evidence()).fills).toHaveLength(0)
  41  |   await control({provider_mode:'success',order_size:4})
  42  |   await auto.getByRole('button',{name:'Start paper automation',exact:true}).click()
  43  |   await expect(auto).toContainText('Cash $1000.00 · Shares 0 · Fills 0')
  44  |   async function candle(minute,price,status='no_order'){
  45  |     await control({minute,price,complete:true})
  46  |     const stamp=`2026-11-09T14:${minute}:00Z`
  47  |     await expect.poll(async()=>{const e=await evidence();return e.jobs.find(j=>j.candle===stamp)?.status}).toBe(status)
  48  |     return (await evidence()).jobs.find(j=>j.candle===stamp)
  49  |   }
  50  |   await candle(35,7);await candle(36,1);await candle(37,13)
  51  |   const buy=await candle(38,19,'pending')
  52  |   await control({minute:39,price:100,second:10})
  53  |   await expect(auto).toContainText('Cash $600.00 · Shares 4 · Fills 1')
  54  |   await api(`/api/automation/jobs/${buy.id}/apply`,{})
  55  |   await control({duplicate:true});expect((await evidence()).fills).toHaveLength(1)
  56  |   await candle(39,100);await candle(40,1)
  57  |   await control({order_size:1})
  58  |   await candle(41,1,'pending')
  59  |   await control({minute:42,price:110,second:10})
  60  |   await expect(auto).toContainText('Cash $710.00 · Shares 3 · Fills 2')
  61  |   await candle(42,110,'skipped') // reviewer veto on real upward crossover
  62  |   expect((await evidence()).fills).toHaveLength(2)
  63  |   await expect(auto).toContainText('Reviewer: reject_unsupported_signal')
  64  |   await candle(43,1)
  65  |   await candle(44,1,'pending')
  66  |   await control({minute:45,price:105,second:10})
  67  |   await expect(auto).toContainText('Cash $1025.00 · Shares 0 · Fills 3')
  68  |   await expect(auto).toContainText('Realized P&L 25 · Unrealized 0')
  69  |   saved=await evidence();expect(saved.account.cash_cents).toBe(102500);expect(saved.account.positions[0].quantity).toBe(0)
  70  |   expect(saved.account.pnl_current.realized).toBe(25);expect(saved.account.pnl_current.unrealized).toBe(0)
  71  |   expect(saved.fills.map(f=>[f.quantity,f.price_cents])).toEqual([[4,10000],[1,11000],[3,10500]])
  72  |   const counts=[saved.orders.length,saved.fills.length,saved.jobs.length]
  73  |   await auto.getByRole('button',{name:'Stop paper automation',exact:true}).click()
  74  |   await expect(auto).toContainText('Stopped.')
  75  |   await control({minute:45,price:105,complete:true})
  76  |   // Observe the actual WebSocket view reaching the new completed candle before negative assertion.
  77  |   await page.getByLabel('Inspect candle (UTC)',{exact:true}).selectOption({label:'2026-11-09 14:45 UTC'})
  78  |   await expect(page.getByText('Ended',{exact:true})).toBeVisible()
  79  |   await page.waitForTimeout(2500) // exceeds scheduler poll period to test absence of a new job
  80  |   saved=await evidence();expect([saved.orders.length,saved.fills.length,saved.jobs.length]).toEqual(counts)
  81  |   expect(errors).toEqual([])
  82  |   await auto.screenshot({path:process.env.SMOKE_ARTIFACTS+'/account.png'})
  83  |   fs.writeFileSync(process.env.SMOKE_ARTIFACTS+'/browser-evidence.json',JSON.stringify({sma:{window2:16,window3:13},manual_fills:0,after_stop:counts,...saved},null,2))
  84  | })
  85  | 
  86  | // Same single-worker runner, separate SQLite source/accounts; no historical files or providers.
  87  | test('Part 4.2: completed crossover, later fill, causal saved backtest and SQLite evidence',async({page,context})=>{
  88  |  await context.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort())
  89  |  const errors=[];page.on('pageerror',e=>errors.push(e.message))
  90  |  const api=async(path,body)=>{const r=await page.request[body===undefined?'get':'post'](path,body===undefined?{}:{data:body});expect(r.ok(),await r.text()).toBeTruthy();return r.json()}
  91  |  const feed=body=>api('/api/smoke/part42',body)
  92  |  await feed({activate:true});await page.goto('/')
  93  |  const strategy=page.getByRole('region',{name:'Deterministic SMA strategy'}),bt=page.getByRole('region',{name:'Historical backtest'})
  94  |  await strategy.getByRole('button',{name:'Start new SMA run',exact:true}).click()
  95  |  await expect(strategy).toContainText('Cash $1000.00 · Shares 0 · Fills 0')
  96  |  const id=await strategy.getByLabel('Saved SMA run').inputValue(),state=()=>api('/api/strategy/'+id)
  97  |  for(const [minute,price] of [[0,13],[1,10],[2,7],[3,13]])await feed({minute,price})
  98  |  await feed({minute:4,price:19,complete:false})
  99  |  const unfinished=await state();expect(unfinished.events).toHaveLength(4);expect(unfinished.account.orders).toEqual([])
  100 |  await expect(strategy).toContainText('Cash $1000.00 · Shares 0 · Fills 0')
  101 |  await feed({minute:4,price:19})
  102 |  await expect(strategy).toContainText('Upward crossover: buy one share')
  103 |  const pending=await state();expect(pending.account.orders).toHaveLength(1);expect(pending.account.orders[0].status).toBe('pending');expect(pending.account.fills).toEqual([])
  104 |  expect(pending.events.at(-1).short_value).toBe(16);expect(pending.events.at(-1).long_value).toBe(13)
  105 |  async function runBacktest(end){
  106 |   await bt.getByRole('button',{name:'Refresh saved results',exact:true}).click()
  107 |   await bt.getByLabel('Warm-up start UTC').fill('2026-11-09T14:30:00Z')
  108 |   await bt.getByLabel('Evaluation start UTC').fill('2026-11-09T14:30:00Z')
  109 |   await bt.getByLabel('End exclusive UTC').fill(end)
  110 |   // Wait for this submission, not a previous run's completed status or an option list still loading.
  111 |   const responsePromise=page.waitForResponse(r=>r.url().endsWith('/api/backtests')&&r.request().method()==='POST')
  112 |   await bt.getByRole('button',{name:'Run new backtest',exact:true}).click()
  113 |   const response=await responsePromise;expect(response.status()).toBe(201)
  114 |   const created=await response.json()
  115 |   await expect(bt.getByRole('status')).toContainText('completed')
  116 |   await expect(bt.getByLabel('Saved run',{exact:true})).toHaveValue(created.run_id)
  117 |   return api('/api/backtests/'+created.run_id)
```