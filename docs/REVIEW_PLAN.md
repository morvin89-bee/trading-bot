> **STATUS (diverifikasi 2026-11-24):** rencana ini ditulis 2026-11-05.
> Ketujuh temuan di bagian **P1** sudah diperbaiki di kode 2026-11-06…18 dan
> punya tes registrasi yang lolos. Rincian: `docs/REVIEW_P1_2026-11-24.md`.
> Jangan mengerjakan ulang P1 tanpa membaca bukti tersebut.
> **P2–P6 juga diverifikasi 2026-11-24:** sebagian besar sudah selesai; satu
> cacat dokumentasi (README menyebut rebalance) sudah diperbaiki. Rincian:
> `docs/REVIEW_P2_P6_2026-11-24.md`. Semua perubahan masih di working tree.

PHASE 0 - Setup
1. Read the unseen files, run the baseline tests, report the result.
2. Create three project-local skills in .opencode/skills/<name>/SKILL.md
   (frontmatter: name, description):
   a) bot-safety-invariants: the hard rules above plus how to verify each one.
      Load it before touching rules/safeguards/engine/main_loop/dca_window.
   b) test-first-fix: reproduce -> failing test -> minimal fix -> full suite ->
      note in report.
   c) dca-calibration-research: how to use the trading-skills MCP (if
      installed) on BTC-USD, ETH-USD, SOL-USD for volatility, drawdown,
      correlation. Caveat: USD proxies, not Indodax IDR prices. Output only to
      docs/research/, never imported by bot code.

PHASE 1 - Findings (priority order)

P1. Monthly DCA is lost too easily
- engine.tick: telegram.confirmation(prop) returning None -> `continue`
  (engine.py ~350). With zero DCA proposals, main_loop._catat_dca calls
  mark_skip (main_loop.py ~390) and the month is closed because of a transient
  Telegram failure. Separate "rejected by gates/spread" (close month, as
  designed) from "confirmation not delivered" (no window opened, no money
  moved -> retry on the next tick).
- engine.tick returns [] when spread_ok is None (engine.py ~204/~244),
  discarding proposals whose confirmation messages were already sent: orphan
  buttons plus mark_skip. Evaluate all actions first and send confirmations
  after, or return the proposals so far with a halted flag and remember them.
- main_loop._USULAN_MENUNGGU is in memory only: after a restart the user's
  Setuju hits "tidak dikenal" and +24h later dca_missed is logged. Persist
  pending proposals (one owner module, reuse existing schema if possible) and
  reload on start. Persist the Telegram offset too.
- engine.on_answer records "setuju" (~578) BEFORE the spread/gate/permission
  checks, so a momentary spread spike burns the proposal (_sudah_dijawab).
  Keep double-answer protection, but allow re-approval after pre-submission
  rejections (gate_blocked / halted before submit_once). Idempotency stays via
  client_order_id.
- main_loop._jawab calls dca_window.mark_confirmed before engine.on_answer and
  ignores its result (~418). Mark confirmed only after on_answer returns
  "sent"; otherwise record a truthful state and tell me on Telegram.
- The 0.5% price-shift gate (proposal.price_still_valid) vs the 24h DCA window:
  most late approvals will be voided. Check proposal.py. Propose re-quoting at
  approval time (recompute qty from the approved IDR amount at the current
  price, within an explicit DCA-only tolerance). DECISION FOR ME.
- Batal on one DCA proposal pops only that id (main_loop.py ~428); the other
  DCA proposals stay approvable while dca_status='batal'. Void all pending
  proposals with rule == RULE_DCA.

P2. Stale prices
- baca_konteks (~324) and _proses_batch (~516) fall back to
  portfolio._PRICE_CACHE up to 24h old, contradicting "harga hilang = berhenti"
  and making the 0.5% gate compare cache vs cache. Use a short TTL (named
  constant, default 120 s, injected now); beyond it treat the price as missing
  (skip/halt). Test it.

P3. Take-profit
- take_profit_actions has no memory: after a 25% sell at +50% it proposes 25%
  of the remainder again every 24h. Track executed thresholds per pair (reset
  when the position closes or the cost-basis cycle changes). State must be
  passed in, not stored inside rules.py.
- SELL amounts are not clipped to safeguards.MAX_ORDER_IDR (275000), so TP
  proposals are rejected by the gate on every tick, and in shadow mode each
  rejection resets shadow_day. Only dca_actions receives max_order. Clip or
  tranche SELLs in engine and surface the remaining quantity.
- rebalance_actions is never called by engine.collect_actions, yet the README
  advertises rebalance. Either remove the dead code and fix the README, or
  implement a real weight-based rebalance. DECISION FOR ME.

P4. Gates and balances
- safeguards.gates: free_idr already includes the reserve (DCA uses
  free - reserve) but reserve_buy uses free + 0.5*reserve, which double counts.
  Correct it to (free - reserve) + RESERVE_MAX_FRACTION * reserve. Dormant now
  because baca_konteks sets reserve_idr=0.0; fix and test anyway with
  free=1_000_000, reserve=400_000 (must give 800_000, not 1_200_000).
- The balance gate is evaluated per action against the same ctx.free_idr.
  Keep a running available balance across actions in one tick, and refresh ctx
  before answering in on_answer.
- permissions_ok: treat None/unknown permission values as halt (tri-state),
  including can_withdraw.
- dca_actions creates BUYs even when free_idr < monthly. Check at proposal time
  and send ONE clear Telegram message.
- engine.tick sends telegram.line(reason) on every tick for the same persistent
  rejection (~319). Dedupe per (pair, kind, reason, local day).
- MAX_ORDER_IDR equals 55% of MONTHLY_IDR by coincidence. Derive it or add a
  test asserting the relationship.
- dca_split: validate that target weights sum to 1.0 (a sum of 1.2 currently
  yields a negative IDR allocation).

P5. Shadow-mode validity
- 7 "clean" days probably contain zero DCA/TP decisions (DCA runs monthly,
  reserve buys never fire with reserve=0), so go-live proves little. Build a
  scenario/replay test suite with an injectable clock: month-start DCA
  approve/ignore/expire/batal, TP trigger, spread flicker, Telegram outage,
  restart mid-window, stale price. Add a coverage requirement to the go-live
  checklist in docs (do not auto-enable anything).
- Check what shadow_log.rejected_count counts (does spread_rejected reset the
  counter?). Report; do not change the semantics without asking.

P6. Minor
- dca_window: explicit timezone (zoneinfo Asia/Jakarta, add tzdata to
  requirements if needed); sqlite3.Row instead of column indexes; avoid
  commit() inside read paths (ensure_bot_state) or document the transaction
  expectation.
